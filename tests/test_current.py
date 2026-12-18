"""Simulated transport only. Never loads an environment API key."""

import copy
from itertools import permutations
from threading import Event

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select, update

from lab.api.app import create_app
from lab.api.storage import fixtures, metadata, snapshots
from lab.current.api import board, coverage
from lab.current.predict import INSUFFICIENT, generate
from lab.current.provider import Settings, day, stamp, utc
from lab.current.sync import Sync, plan

T = stamp("2025-12-01T16:00:00+00:00")
KEY = "only-for-mocked-transport"


def fixture(i=1, kick=T + 2 * 86400, state="NS", score=(None, None), teams=(1, 2)):
    return {
        "fixture": {
            "id": i,
            "timestamp": kick,
            "date": utc(kick).isoformat(),
            "status": {"short": state, "elapsed": None},
        },
        "league": {
            "id": 123456,
            "season": 2025,
            "country": "England",
            "name": "Premier League",
        },
        "teams": {
            side: {"id": team, "name": f"Club {team}"}
            for side, team in zip(["home", "away"], teams, strict=True)
        },
        "goals": dict(zip(["home", "away"], score, strict=True)),
    }


def league():
    return {
        "league": {"id": 123456, "name": "Premier League", "type": "League"},
        "country": {"name": "England"},
        "seasons": [
            {
                "year": 2025,
                "current": True,
                "start": "2025-08-01",
                "end": "2026-05-31",
                "coverage": {
                    "fixtures": {"statistics_fixtures": True, "lineups": False},
                    "standings": True,
                },
            }
        ],
    }


def reply(rows, page=1, total=1, headers=None):
    return httpx.Response(
        200,
        json={
            "errors": [],
            "results": len(rows),
            "response": rows,
            "paging": {"current": page, "total": total},
        },
        headers=headers,
    )


class Harness:
    def __init__(self, db, **options):
        self.now = T
        self.queue = []
        self.calls = []
        self.s = Sync(
            db,
            Settings(key=KEY, automatic=False, **options),
            httpx.MockTransport(self.http),
            lambda: self.now,
        )

    def http(self, req):
        assert req.url.host == "v3.football.api-sports.io"
        assert req.headers["x-apisports-key"] == KEY and KEY not in str(req.url)
        self.calls.append(req)
        event = self.queue.pop(0)
        if isinstance(event, Exception):
            raise event
        return event

    def run(self, scope, *responses, result="ok"):
        self.queue.extend(responses)
        assert self.s.run(scope, manual=True) == result
        assert not self.queue

    def read(self, view="upcoming"):
        return board(self.s, view, 7)

    def match(self, view="upcoming"):
        return self.read(view)["matches"][0]


@pytest.fixture
def db(tmp_path):
    engine = create_engine("sqlite:///" + str(tmp_path / "local.sqlite"))
    metadata.create_all(engine)
    yield engine
    engine.dispose()


@pytest.fixture
def feed(db):
    return Harness(db, minute=50)


SCOPE = str(day(T + 172800))
TODAY = str(day(T))


def test_disabled_and_bounds(db):
    s = Sync(db, Settings())
    with TestClient(create_app(db, s)) as client:
        assert client.post("/v1/current/sync?view=all").json() == {
            "provider": "missing_key"
        }
        data = client.get("/v1/current/fixtures").json()
        assert (
            data["meta"]["state"] == "blocked" and data["meta"]["last_success"] is None
        )
        assert data["matches"] == [] and not data["meta"]["worker"]
        assert client.get("/v1/current/fixtures?days=31").status_code == 422
        assert client.get("/v1/current/fixtures?view=history").status_code == 422
        assert client.get("/v1/current/log").json() == []
        assert client.post("/v1/current/predict/invalid").status_code == 422
        assert client.get("/v1/current/catalog").json()["seasons"] == []


def test_wib_and_range(feed):
    assert str(day(T + 3600)) == "2025-12-02"
    assert len(list(plan("upcoming", T, 7))) == 8
    feed.queue = [reply([]), reply([fixture(kick=T + 3600)])]
    assert set(feed.s.refresh("upcoming", 1)) == {"2025-12-01", "2025-12-02"}
    assert feed.calls[1].url.params["timezone"] == "Asia/Jakarta"
    assert board(feed.s, "upcoming", 1)["meta"]["state"] == "fresh"
    assert feed.match()["upcoming"]


def test_pagination_identity_and_reschedule(feed):
    f = fixture()
    feed.run(SCOPE, reply([f], 1, 2), reply([f], 2, 2))
    assert feed.calls[1].url.params["page"] == "2"
    m = feed.match()
    assert len(feed.read()["matches"]) == 1 and m["provider"] == "api-football"
    feed.now += 62
    f["teams"]["home"]["name"] = "Club One"
    f["fixture"]["status"]["short"] = "PST"
    feed.run(SCOPE, reply([f]))
    assert not feed.match()["upcoming"] and feed.match()["home"] == "Club One"
    feed.run("2025-12-04", reply([fixture(kick=T + 3 * 86400)]))
    new = feed.match()
    assert (
        new["id"] == m["id"] and new["original"] == m["kickoff"] and new["home_id"] == 1
    )
    assert new["kickoff"] != m["kickoff"] and new["upcoming"]
    feed.now += 65
    feed.run("2025-12-04", reply([]))
    assert not feed.match()["upcoming"] and not feed.match()["fresh"]


@pytest.mark.parametrize("state", ["ABD", "CANC", "TBD", "WO", "AWD"])
def test_not_upcoming(feed, state):
    feed.run(SCOPE, reply([fixture(state=state)]))
    assert not feed.match()["upcoming"]


def test_live_final_revisions_and_timeouts(feed):
    kick = T - 5400
    f = fixture(kick=kick, state="1H", score=(0, 0))
    feed.run("live", reply([f]))
    assert feed.match("live")["as_live"]
    assert feed.calls[0].url.params["live"] == "all"
    feed.now += 61
    f["fixture"]["status"] = {"short": "2H", "elapsed": 87}
    f["goals"]["home"] = 1
    feed.run("live", reply([f]))
    assert feed.match("live")["home_score"] == 1
    feed.now += 121
    assert not feed.match("live")["as_live"]
    feed.run("live", reply([]))
    assert not feed.match("live")["confirmed"]
    f["fixture"].update(
        status={"short": "FT"},
        completed=utc(T + 90).isoformat(),
        updated=utc(T + 95).isoformat(),
    )
    feed.run(TODAY, reply([f]))
    m = feed.match("finished")
    assert m["completed"] == T + 90 and m["updated"] == T + 95 and m["missing"] == []
    assert not feed.read("live")["matches"]
    feed.now += 61
    del f["fixture"]["completed"]
    feed.run(TODAY, reply([f]))
    assert feed.match("finished")["completed"] == T + 90
    feed.now += 61
    feed.run(TODAY, reply([fixture(kick=kick)]), result="regressive_update")
    assert (
        not feed.match("finished")["fresh"]
        and feed.match("finished")["home_score"] == 1
    )


def test_failed_live_refresh_immediate_withdrawal(feed):
    feed.run("live", reply([fixture(kick=T - 450, state="HT")]))
    feed.now += 61
    feed.run("live", httpx.Response(502), result="provider_error")
    current = feed.read("live")
    assert current["meta"]["state"] == "stale" and current["meta"]["last_success"] == T
    assert current["matches"][0]["missing"] == ["score", "source_update"]
    assert not current["matches"][0]["as_live"]


@pytest.mark.parametrize(
    ("response", "error"),
    [
        (httpx.Response(401), "authentication"),
        (httpx.Response(403), "authentication"),
        (httpx.Response(429, headers={"retry-after": "500"}), "rate_limit"),
        (httpx.Response(503), "provider_error"),
        (httpx.ConnectTimeout(KEY), "network_error"),
        (httpx.Response(200, text="<html>"), "invalid_response"),
        (httpx.Response(200, json={"errors": {"token": KEY}}), "authentication"),
        (httpx.Response(200, json={"errors": {"rateLimit": "stop"}}), "rate_limit"),
        (
            httpx.Response(200, json={"errors": {"plan": "season"}}),
            "access_or_parameters",
        ),
        (reply([{}]), "invalid_response"),
        (reply([], 1, 11), "invalid_response"),
        (reply([fixture(), fixture(state="ABD")]), "invalid_response"),
        (reply([fixture(teams=(2, 2))]), "invalid_response"),
    ],
)
def test_sanitized_failures(feed, response, error, caplog):
    feed.run(SCOPE, response, result=error)
    assert feed.s.run(SCOPE, True) == "backoff"
    with TestClient(create_app(feed.s.db, feed.s)) as client:
        log = client.get("/v1/current/log")
        assert log.json()[0]["result"] == error
        assert KEY not in log.text + repr(feed.s.cfg) + caplog.text + str(feed.read())
    if error == "rate_limit":
        assert feed.s.run("catalog") == "cooldown"
        assert feed.read()["meta"]["blocked_until"] >= T + 300


def test_paging_rolls_back(feed):
    feed.run(
        SCOPE, reply([fixture()], 1, 2), reply([], 1, 2), result="invalid_response"
    )
    assert not feed.read()["matches"]
    feed.now += 62
    feed.run(SCOPE, reply([fixture()]))
    assert feed.s.run(SCOPE, True) == "cached"
    assert len(feed.calls) == 3


def test_quota_reservations_and_worker(db):
    h = Harness(db, daily=1)
    h.run("live", reply([]))
    h.run(TODAY, result="daily_limit")
    assert len(h.calls) == 1
    stop = Event()
    stop.set()
    h.s.loop(stop)
    assert not h.s.worker


def test_rolling_minute_and_remote_limit(db):
    h = Harness(db, minute=1)
    h.run("live", reply([]))
    h.run(TODAY, result="minute_limit")
    h.now += 65
    h.run(TODAY, reply([], headers={"X-RateLimit-Requests-Remaining": "0"}))
    assert h.s.run(SCOPE) == "cooldown"


def test_catalog_and_statistics(feed):
    item = league()
    item["country"]["name"] = "Indonesia"
    item["league"]["name"] = "Test league"
    feed.run("catalog", reply([item]))
    f = fixture(kick=T - 12000, state="FT", score=(1, 0))
    f["league"].update(country="Indonesia", name="Test league")
    feed.run(TODAY, reply([f]))
    m = feed.match("finished")
    assert m["completed"] is None and m["first_final"] == T and m["stats_available"]
    listing = coverage(feed.s, "Indonesia", True)["seasons"][0]
    flags = listing["capabilities"]
    assert listing["verified"] and flags["historical_results"] and flags["fixtures"]
    assert (
        flags["odds"] is None
        and flags["expected_goals"] is None
        and flags["lineups"] is False
    )
    assert not coverage(feed.s, "England", True)["seasons"]
    feed.run(
        "statistics:" + m["id"],
        reply([{"team": {"id": 1}, "statistics": [{"type": "Shots", "value": 5}]}]),
    )
    assert feed.match("finished")["statistics"] == {"1": {"Shots": 5}}
    flags = coverage(feed.s, "Indonesia", True)["seasons"][0]["capabilities"]
    assert flags["team_statistics"] and flags["expected_goals"] is None
    feed.now += 100
    feed.run("catalog", reply([]), result="empty_catalog")
    assert not coverage(feed.s, "Indonesia", True)["seasons"][0]["verified"]


def history():
    return [
        fixture(i + 10, T - (4 + i // 2) * 86400, "FT", (i % 4, i % 3), teams)
        for i, teams in enumerate(permutations(range(1, 13), 2))
        if teams != (1, 2)
    ]


def ready(feed, rows):
    feed.run("catalog", reply([league()]))
    feed.run(SCOPE, reply([fixture()]))
    feed.run("history:123456:2025", reply(rows))
    assert feed.calls[-1].url.params["status"] == "FT"
    feed.now += 1
    return feed.match()["id"]


def test_prediction_provenance_freeze_no_leakage(feed):
    rows = history()
    rows[0]["fixture"].update(date=utc(T - 300).isoformat(), timestamp=T - 300)
    rows[1]["goals"]["home"] = None
    key = ready(feed, rows)
    first = generate(feed.s, key)
    assert first["prediction"]["prior"] == len(rows) - 2
    assert first["created"] == feed.now and first["cutoff"] == feed.now
    assert sum(first["prediction"]["p"]) == pytest.approx(1)
    assert "xg" not in first["prediction"]
    with feed.s.db.begin() as c:
        snapshot = c.execute(select(snapshots)).mappings().one()
        assert all(r[-1] < first["cutoff"] for r in snapshot["evidence"])
        c.execute(
            update(fixtures).where(fixtures.c.status == "FT").values(home_score=9)
        )
    feed.now += 3600
    assert generate(feed.s, key) == first
    feed.now = T + 172800 + 8000
    feed.run(SCOPE, reply([fixture(state="FT", score=(2, 1))]))
    assert feed.match("finished")["snapshot"]["evaluation"]["outcome"] == "Home"


@pytest.mark.parametrize(
    "issue",
    [
        "few",
        "identity",
        "league",
        "incomplete",
        "late",
        "postponed",
        "zero",
        "stale",
        "observed_late",
    ],
)
def test_reject_unsafe_prediction(feed, issue):
    rows = history()
    if issue == "few":
        rows = rows[:10]
    if issue == "zero":
        for r in rows:
            r["goals"]["away"] = 0
    key = ready(feed, rows)
    with feed.s.db.begin() as c:
        target = update(fixtures).where(fixtures.c.id == key)
        if issue == "identity":
            c.execute(target.values(home_id=90))
        if issue == "league":
            c.execute(target.values(country="Indonesia"))
        if issue == "incomplete":
            c.execute(
                update(fixtures)
                .where(fixtures.c.status == "FT")
                .values(home_score=None)
            )
        if issue == "late":
            feed.now = T + 86401
        if issue == "postponed":
            c.execute(target.values(status="PST"))
        if issue == "stale":
            c.execute(target.values(confirmed=False))
        if issue == "observed_late":
            feed.now = T
    reason = generate(feed.s, key)["reason"]
    assert reason in (INSUFFICIENT, "outside_forecast_window", "stale_or_unverified")
    with feed.s.db.connect() as c:
        assert not c.scalar(select(snapshots.c.fixture))


def test_history_validation_and_team_mapping(feed):
    feed.run("history:123456:2025", result="unknown_season")
    original = fixture()
    bad = copy.deepcopy(original)
    bad["fixture"]["timestamp"] += 10
    feed.run(SCOPE, reply([bad]), result="invalid_response")
    assert not feed.read()["matches"]


def test_manual_long_window_continues_after_limit(db):
    h = Harness(db, minute=3)
    for _ in range(5):
        h.queue.extend([reply([]) for _ in range(3)])
        h.s.refresh("upcoming", 14, manual=True)
        h.now += 70
    assert len({r.url.params["date"] for r in h.calls}) == 15
    assert board(h.s, "upcoming", 14)["meta"]["state"] == "fresh"


def test_worker_first_sweep_and_midnight(feed):
    feed.queue = [reply([league()]), *[reply([]) for _ in range(11)]]

    class OneSweep:
        done = False

        def is_set(self):
            return self.done

        def wait(self, _):
            self.done = True

    feed.s.loop(OneSweep())
    meta = feed.read()["meta"]
    assert meta["heartbeat"] == T and meta["state"] == "fresh" and not meta["worker"]
    assert len(feed.calls) == 12
    feed.now += 3601
    feed.queue = [reply([])]
    assert feed.s.run("2025-12-02") == "ok"


def test_overlap_and_shared_backoff(feed):
    assert feed.s.acquire("live", False, "first")[0] is None
    assert feed.s.run("catalog") == "busy" and not feed.calls
    feed.now += 190
    feed.run("live", reply([]))
    assert not feed.s.cfg.blocker


def test_catalog_missing_history_and_status_api(feed):
    feed.queue = [reply([league()]), reply([]), reply([]), reply([fixture()])]
    with TestClient(create_app(feed.s.db, feed.s)) as c:
        assert c.post("/v1/current/sync?view=catalog").json() == {"catalog": "ok"}
        assert c.get("/v1/current/catalog?country=England").json()["seasons"][0][
            "verified"
        ]
        assert c.post("/v1/current/sync?view=upcoming&days=2").json()[SCOPE] == "ok"
        m = c.get("/v1/current/fixtures?view=upcoming&days=2").json()["matches"][0]
        assert m["availability"] == INSUFFICIENT
        assert c.post("/v1/current/predict/" + m["id"]).json()["reason"] == INSUFFICIENT
        assert (
            c.post("/v1/current/statistics/" + m["id"]).json()["result"]
            == "not_eligible"
        )


def test_postponed_prediction_never_reassigned(feed):
    key = ready(feed, history())
    first = generate(feed.s, key)
    assert first["created"] == feed.now
    feed.run("2025-12-04", reply([fixture(kick=T + 259200)]))
    assert not feed.match()["snapshot"]
    assert generate(feed.s, key)["reason"] == "schedule_or_identity_changed"


def test_migrated_database_preserves_shortlist_and_blocks_rewrites(
    tmp_path, monkeypatch
):
    from alembic import command
    from alembic.config import Config
    from sqlalchemy.exc import IntegrityError

    from lab.api.storage import Shortlist

    url = "sqlite:///" + str(tmp_path / "upgrade.sqlite")
    monkeypatch.setenv("DATABASE_URL", url)
    cfg = Config("alembic.ini")
    command.upgrade(cfg, "0001")
    db = create_engine(url)
    saved = Shortlist(db)
    saved.put("16796996a48a21a3", "retained")
    command.upgrade(cfg, "head")
    assert saved.list()[0]["note"] == "retained"
    h = Harness(db)
    key = ready(h, history())
    generate(h.s, key)
    for stmt in (snapshots.update().values(created=1), snapshots.delete()):
        with pytest.raises(IntegrityError), db.begin() as c:
            c.execute(stmt)
    db.dispose()
