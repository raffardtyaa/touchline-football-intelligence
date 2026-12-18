"""In-memory provider responses for integration and temporal safety checks."""

import logging
from copy import deepcopy
from dataclasses import replace

import httpx
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select, update

from lab.api.app import create_app
from lab.api.storage import budget, fixtures, links, metadata, samples
from lab.current.predict import generate
from lab.current.provider import PROVIDER, utc
from lab.markets.api import details
from lab.markets.common import SECONDARY
from lab.markets.prices import comparison, decimal, margin, odds_api_quotes
from lab.markets.secondary import Odds, OddsSettings
from lab.markets.validation import case, consensus, walk_forward
from tests.test_current import (
    KEY,
    SCOPE,
    Harness,
    T,
    fixture,
    history,
    league,
    ready,
    reply,
)

SECRET = "isolated-secondary-test-token"
SPORT = "soccer_epl"
ROSTER = [{"group": "Soccer", "key": SPORT, "active": True, "title": "EPL"}]


def event(at=T, price=2.1):
    def market(key, values):
        return {
            "key": key,
            "last_update": utc(at).isoformat(),
            "outcomes": [
                {
                    "name": side,
                    "price": odd,
                    **({"point": line} if line is not None else {}),
                }
                for side, odd, line in values
            ],
        }

    return {
        "id": "external-event",
        "sport_key": SPORT,
        "home_team": "Club 1",
        "away_team": "Club 2",
        "commence_time": utc(T + 172800).isoformat(),
        "bookmakers": [
            {
                "key": "alpha",
                "title": "Test A",
                "markets": [
                    market(
                        "h2h",
                        [
                            ("Draw", 3.1, None),
                            ("Club 1", price, None),
                            ("Club 2", 3.7, None),
                        ],
                    ),
                    market("spreads", [("Club 1", 1.83, -0.5), ("Club 2", 1.96, 0.5)]),
                    market(
                        "totals",
                        [("Under", 1.8, 2.5), ("Over", 2, 2.5), ("Over", 1.6, 1.5)],
                    ),
                    market("h2h_lay", [("Draw", 3.4, None)]),
                ],
            },
            {
                "key": "beta",
                "title": "Test B",
                "markets": [
                    market(
                        "h2h",
                        [
                            ("Draw", 3.3, None),
                            ("Club 1", 1.95, None),
                            ("Club 2", 4, None),
                        ],
                    )
                ],
            },
        ],
    }


def api_odds():
    f = fixture()
    return {
        "fixture": f["fixture"],
        "league": f["league"],
        "update": utc(T).isoformat(),
        "bookmakers": [
            {
                "id": 23,
                "name": "Test C",
                "bets": [
                    {
                        "name": "Match Winner",
                        "values": [
                            {"value": side, "odd": price}
                            for side, price in [
                                ("Home", "2.1"),
                                ("Draw", "3.2"),
                                ("Away", "3.8"),
                            ]
                        ],
                    },
                    {
                        "name": "Goals Over/Under",
                        "values": [
                            {"value": "Over 2.5", "odd": "1.80"},
                            {"value": "Under 2.5", "odd": "2.00"},
                        ],
                    },
                ],
            }
        ],
    }


class Pair:
    def __init__(self, db, **overrides):
        self.feed = Harness(db, minute=50)
        self.transport = []
        self.requests = []
        self.s = Odds(
            db,
            OddsSettings(key=SECRET, minute=50, **overrides),
            httpx.MockTransport(self.send),
            lambda: self.feed.now,
            bindings=[],
        )

    def send(self, req):
        assert (
            req.url.host == "api.the-odds-api.com"
            and req.url.params.get("apiKey") == SECRET
        )
        assert "x-apisports-key" not in req.headers
        self.requests.append(req.url.path)
        response = self.transport.pop(0)
        if isinstance(response, Exception):
            raise response
        return (
            response
            if isinstance(response, httpx.Response)
            else httpx.Response(200, json=response)
        )

    def setup(self, indonesia=False):
        m, s = fixture(), league()
        if indonesia:
            m["league"].update(country="Indonesia", name="Liga 1")
            s["country"]["name"] = "Indonesia"
            s["league"]["name"] = "Liga 1"
        self.feed.run("catalog", reply([s]))
        self.feed.run(SCOPE, reply([m]))
        return self.feed.match()["id"]

    def run(self, scope, data, result="ok"):
        self.transport.append(data)
        assert self.s.run(scope, True) == result
        assert not self.transport

    def client(self):
        return TestClient(create_app(self.s.db, self.feed.s, self.s))


@pytest.fixture
def pair(tmp_path):
    db = create_engine("sqlite:///" + str(tmp_path / "odds.sqlite"))
    metadata.create_all(db)
    yield Pair(db)
    db.dispose()


def test_prices_weight_and_pairing():
    assert decimal(-150, "american") == pytest.approx(1 + 2 / 3)
    assert decimal("+135", "american") == 2.35
    assert decimal("3/2", "fractional") == 2.5
    assert decimal("1.75") == 1.75
    p = margin([2, 3, 4])
    assert p["overround"] == pytest.approx(1 / 12)
    assert p["fair"] == pytest.approx([6 / 13, 4 / 13, 3 / 13])
    assert p["implied"][0] == 0.5
    qs = list(odds_api_quotes(event(), T))
    assert len(qs) == 4 and qs[1]["line"] == -0.5 and qs[2]["line"] == 2.5
    assert qs[2]["decimal"] == [2, 1.8] and qs[0]["labels"] == ["home", "draw", "away"]
    broken = event()
    broken["bookmakers"][0]["markets"][1]["outcomes"][0]["point"] = -1.5
    broken["bookmakers"][0]["markets"][0]["outcomes"].pop()
    assert len(list(odds_api_quotes(broken, T))) == 2


@pytest.mark.parametrize("price", [0, 1, -5, True, float("inf"), "NaN"])
def test_bad_price(price):
    with pytest.raises((ValueError, TypeError)):
        decimal(price)


def test_high_probability_can_have_negative_ev():
    q = list(odds_api_quotes(event(price=1.05), T))
    row = {"captured": T, "received": T, "archive": False, "quotes": q}
    model = {"created": T, "prediction": {"p": [0.91, 0.05, 0.04]}}
    x = comparison([row], T, model)[0]["comparison"][0]
    assert (
        x["model_probability"] == 0.91
        and x["ev"] < 0
        and x["market_probability"] != 0.91
    )
    assert comparison([row], T + 900, model)[0]["comparison"] is None
    assert comparison([row], T, {**model, "created": T + 1})[0]["comparison"] is None


def test_indonesia_unverified_no_request(pair):
    fid = pair.setup(indonesia=True)
    pair.run("sports", ROSTER)
    with pair.client() as c:
        assert (
            c.get("/v1/current/catalog?country=Indonesia").json()["seasons"][0][
                "secondary"
            ]["sport"]
            is None
        )
        assert (
            c.post("/v1/markets/" + fid + "/bookmakers").json()["result"]
            == "no_verified_mapping"
        )
        assert c.get("/v1/markets/" + fid).json()["quotes"] == []
    assert pair.requests == ["/v4/sports/"]


def test_discovery_required_and_disabled(pair):
    fid = pair.setup()
    assert pair.s.run("bookmakers:" + fid) == "sports_check_required"
    pair.run("sports", [{**ROSTER[0], "active": False}])
    pair.feed.now += 61
    assert pair.s.run("bookmakers:" + fid) == "sport_inactive_or_absent"
    assert pair.requests == ["/v4/sports/"]
    pair.s.cfg = replace(pair.s.cfg, key="")
    assert pair.s.run("sports", True) == "missing_key"


@pytest.mark.parametrize(
    ("issue", "error"),
    [
        ("reversed", "no_verified_event"),
        ("time", "no_verified_event"),
        ("country", "competition_mismatch"),
        ("ambiguous", "ambiguous_event"),
        ("alias", "no_verified_event"),
        ("missing_field", "invalid_response"),
        ("future", "invalid_response"),
        ("conflict", "no_verified_event"),
    ],
)
def test_fail_closed_mapping(pair, issue, error):
    fid = pair.setup()
    pair.run("sports", ROSTER)
    m = event()
    if issue == "reversed":
        m["home_team"], m["away_team"] = m["away_team"], m["home_team"]
    if issue == "time":
        m["commence_time"] = utc(T + 172801).isoformat()
    if issue == "country":
        m["sport_key"] = "soccer_other"
    if issue == "alias":
        m["home_team"] = "Club 1 FC"
    if issue == "missing_field":
        del m["home_team"]
    if issue == "future":
        m["bookmakers"][0]["markets"][0]["last_update"] = utc(T + 300).isoformat()
    if issue == "conflict":
        pair.feed.now += 65
        other = fixture(2, teams=(5, 6))
        other["teams"]["home"]["name"] = "Club 1"
        pair.feed.run(SCOPE, reply([fixture(), other]))
    pair.run("bookmakers:" + fid, [m, m] if issue == "ambiguous" else [m], error)
    with pair.s.db.connect() as c:
        assert (
            c.scalar(select(links.c.event)) is None
            and c.scalar(select(samples.c.id)) is None
        )


def test_immutable_link_and_movement(pair):
    key = pair.setup()
    pair.run("sports", ROSTER)
    pair.run("bookmakers:" + key, [event()])
    pair.feed.now += 61
    pair.run("bookmakers:" + key, [event(T + 60, 2.2)])
    data = details(pair.feed.s, pair.s, key)
    assert (
        len(data["history"]) == 2 and data["quotes"][0]["opening"]["decimal"][0] == 2.1
    )
    assert data["quotes"][0]["decimal"][0] == 2.2 and data["quotes"][0]["fresh"]
    pair.feed.now += 61
    pair.run("bookmakers:" + key, [{**event(), "id": "other"}], "link_conflict")
    stale = details(pair.feed.s, pair.s, key)
    assert len(stale["history"]) == 2 and not stale["quotes"][0]["fresh"]
    with pair.s.db.begin() as c:
        c.execute(update(fixtures).values(kickoff=T + 180000))
    assert not details(pair.feed.s, pair.s, key)["quotes"]


def test_two_sources_independent_budgets_and_pick(pair, caplog):
    caplog.set_level(logging.DEBUG)
    fid = ready(pair.feed, history())
    model = generate(pair.feed.s, fid)
    assert model["prediction"]
    base = "/v1/markets/" + fid
    with pair.client() as c:
        pair.feed.queue = [reply([api_odds()])]
        assert c.post(base + "/odds").json() == {"result": "ok"}
        pair.transport.extend([ROSTER, [event(price=6.2)]])
        assert c.post("/v1/markets/sports").json()["result"] == "ok"
        assert c.post(base + "/bookmakers").json()["result"] == "ok"
        result = c.get(base).json()
        assert result["model"] == model and result["candidate"]["ev"] > 0
        assert (
            result["candidate"]["market_probability"]
            != result["candidate"]["model_probability"]
        )
        assert len(result["quotes"]) == 6
        assert {x["event"] for x in result["history"]} == {"external-event", "1"}
        assert c.get("/v1/markets/sports").json()["reserved"] == 3
        public = (
            str(result) + c.get("/v1/markets/log").text + caplog.text + repr(pair.s.cfg)
        )
        assert KEY not in public and SECRET not in public
        assert (
            c.get("/v1/markets/validation").json()["sources"][SECONDARY]["status"]
            == "insufficient_data"
        )
        assert c.post(base + "/archive").status_code == 422
        assert c.get("/v1/markets/" + "e" * 32).status_code == 404
    with pair.s.db.connect() as conn:
        assert dict(conn.execute(select(budget.c.provider, budget.c.daily)).all()) == {
            PROVIDER: 4,
            SECONDARY: 3,
        }


def test_partial_primary_endpoint_coverage(pair):
    fid = pair.setup()
    f = fixture()
    team = f["teams"]["home"]
    goals = {"total": {"total": 4}}
    stats = {
        "league": f["league"],
        "team": team,
        "fixtures": {k: {"total": 1} for k in ("played", "wins", "draws", "loses")},
        "goals": {"for": goals, "against": goals},
    }
    table = {
        "league": {
            **f["league"],
            "standings": [[{"rank": 1, "team": team, "points": 4}]],
        }
    }
    injury = {**f, "team": team, "player": {"name": "Sample", "type": "Questionable"}}
    pair.feed.queue = [
        reply([table]),
        httpx.Response(
            200, json={"errors": [], "results": len(stats), "response": stats}
        ),
        reply([injury]),
    ]
    with pair.client() as c:
        url = "/v1/markets/" + fid
        assert c.post(url + "/lineups").json()["result"] == "unavailable"
        for kind in ("standings", "home_stats", "injuries"):
            assert c.post(url + "/" + kind).json()["result"] == "ok"
        rows = c.get(url).json()["endpoints"]
        assert len([e for e in rows if e.get("fresh")]) == 3
        assert pair.feed.calls[-1].url.path == "/injuries"
        pair.feed.now += 60
        pair.feed.queue = [reply([])]
        assert c.post(url + "/injuries").json()["result"] == "no_records"
        old = next(
            e for e in c.get(url).json()["endpoints"] if e["endpoint"] == "injuries"
        )
        assert not old["fresh"] and old["report"]["data"][0]["status"] == "Questionable"


def test_lineups_and_foreign_team(pair):
    s = league()
    s["seasons"][0]["coverage"]["fixtures"]["lineups"] = True
    pair.feed.run("catalog", reply([s]))
    pair.feed.run(SCOPE, reply([fixture()]))
    url = "/v1/markets/" + pair.feed.match()["id"] + "/lineups"
    lineup = {
        "team": fixture()["teams"]["home"],
        "formation": "4-3-3",
        "startXI": [{"player": {"name": "Test", "pos": "G"}}],
    }
    with pair.client() as c:
        pair.feed.queue = [reply([deepcopy(lineup)])]
        assert c.post(url).json()["result"] == "ok"
        pair.feed.now += 60
        lineup["team"]["id"] = 88
        pair.feed.queue = [reply([lineup])]
        assert c.post(url).json()["result"] == "team_mismatch"


@pytest.mark.parametrize(
    ("status", "reason"),
    [(401, "authentication"), (429, "rate_limit"), (503, "provider_error")],
)
def test_odds_failures_do_not_block_primary(pair, status, reason):
    pair.run("sports", httpx.Response(status), reason)
    assert pair.setup()
    assert pair.s.run("sports", True) == "backoff"


def test_archives_never_backfill(pair):
    key = pair.setup()
    pair.run("sports", ROSTER)
    assert pair.s.run(f"archive:{key}:{T - 1}") == "historical_disabled"
    pair.s.cfg = replace(pair.s.cfg, historical=True, daily=100)
    pair.run(
        f"archive:{key}:{T - 100}",
        {"timestamp": utc(T - 99).isoformat(), "data": []},
        "future_snapshot",
    )
    pair.run(
        f"archive:{key}:{T - 101}",
        {"timestamp": utc(T - 105).isoformat(), "data": [event(T - 106)]},
    )
    d = details(pair.feed.s, pair.s, key)
    assert not d["quotes"] and d["history"][0]["archive"]
    assert len(d["archive_quotes"]) == 4 and not d["candidate"]
    assert all(not q["fresh"] and q["comparison"] is None for q in d["archive_quotes"])
    assert consensus(d["history"], T) is None


def test_cutoff_and_no_future_leakage():
    q = list(odds_api_quotes(event(), T))
    row = {"captured": T, "received": T, "archive": False, "quotes": q}
    assert consensus([row], T - 1) is None
    assert consensus([{**row, "received": T + 1}], T) is None
    assert consensus([{**row, "archive": True}], T) is None
    assert consensus([row], T) == pytest.approx(
        [(a + b) / 2 for a, b in zip(q[0]["fair"], q[-1]["fair"], strict=True)]
    )
    assert (
        consensus(
            [row, {**row, "received": T + 10, "captured": T + 10, "quotes": []}], T + 10
        )
        is None
    )
    m = {
        "status": "FT",
        "provider": PROVIDER,
        "league": 1,
        "season": 2025,
        "confirmed": True,
        "id": "f",
        "home_id": 1,
        "away_id": 2,
        "home_score": 1,
        "away_score": 0,
        "kickoff": T + 300,
        "first_final": T + 7000,
        "changed": T + 7000,
        "updated": None,
        "completed": None,
    }
    p = {
        "identity": [PROVIDER, 1, 2025, 1, 2, T + 300],
        "created": T,
        "cutoff": T,
        "prediction": {"p": [0.5, 0.2, 0.3]},
    }
    assert case(m, p, [row])["outcome"] == 0
    assert case(m, p, [{**row, "received": T + 1}]) is None
    assert case(m, {**p, "created": T + 301}, [row]) is None


def test_chronological_evaluation():
    rows = [
        {
            "at": 2 * i,
            "known": 2 * i + 1,
            "model": [0.3, 0.3, 0.4],
            "market": [0.5, 0.2, 0.3],
            "outcome": 0,
        }
        for i in range(45)
    ]
    result = walk_forward(rows[::-1])
    assert result["scored"] == 15 and result["blend_minus_model_log_loss"] < 0
    assert result["selected_weights"]["1.0"] == 15
    for row in rows[:25]:
        row["known"] = 1000
    assert walk_forward(rows)["status"] == "insufficient_data"


def test_no_mix_ambiguous_canonical_fixture(pair):
    key = pair.setup()
    pair.run("sports", ROSTER)
    pair.feed.now += 61
    pair.feed.run(SCOPE, reply([fixture(), fixture(9)]))
    pair.run("bookmakers:" + key, [event()], "ambiguous_fixture")


def test_reviewed_alias_and_configuration_failure(pair, monkeypatch, tmp_path):
    monkeypatch.setenv("ODDS_MAPPING_FILE", str(tmp_path / "absent"))
    assert Odds(pair.s.db, OddsSettings(key=SECRET)).cfg.blocker == "invalid_mapping"
    key = pair.setup()
    pair.s.configure(
        [
            {
                "sport": SPORT,
                "country": "England",
                "competition": "Premier League",
                "teams": {"Club One": 1},
                "evidence": "test-only identity review",
            }
        ]
    )
    pair.run("sports", ROSTER)
    e = event()
    e["home_team"] = "Club One"
    for book in e["bookmakers"]:
        for market in book["markets"]:
            for item in market["outcomes"]:
                if item["name"] == "Club 1":
                    item["name"] = "Club One"
    pair.run("bookmakers:" + key, [e])
    assert details(pair.feed.s, pair.s, key)["quotes"]


def test_real_migration_for_immutable_prices(tmp_path, monkeypatch):
    from alembic import command
    from alembic.config import Config
    from sqlalchemy.exc import IntegrityError

    url = "sqlite:///" + str(tmp_path / "migrated.sqlite")
    monkeypatch.setenv("DATABASE_URL", url)
    command.upgrade(Config("alembic.ini"), "head")
    db = create_engine(url)
    pair = Pair(db)
    key = pair.setup()
    pair.run("sports", ROSTER)
    pair.run("bookmakers:" + key, [event()])
    for stmt in (samples.update().values(received=1), samples.delete()):
        with pytest.raises(IntegrityError), db.begin() as c:
            c.execute(stmt)
    db.dispose()


def test_archived_prices_cannot_displace_current_quotes(pair):
    key = pair.setup()
    pair.s.cfg = replace(pair.s.cfg, historical=True, daily=100)
    pair.run("sports", ROSTER)
    pair.run("bookmakers:" + key, [event(T, 2.3)])
    pair.feed.now += 300
    for age, price in [(100, 2.4), (200, 2.8)]:
        pair.run(
            f"archive:{key}:{T + age}",
            {"timestamp": utc(T + age).isoformat(), "data": [event(T + age, price)]},
        )
    data = details(pair.feed.s, pair.s, key)
    assert data["quotes"][0]["decimal"][0] == 2.3
    q = data["archive_quotes"][0]
    assert q["decimal"][0] == 2.8 and q["opening"]["decimal"][0] == 2.4
    assert not q["fresh"] and q["comparison"] is None


def test_budget_and_expired_discovery(pair):
    key = pair.setup()
    pair.s.cfg = replace(pair.s.cfg, daily=2)
    pair.run("sports", ROSTER)
    assert pair.s.run("bookmakers:" + key, True) == "daily_limit"
    assert pair.requests == ["/v4/sports/"]
    pair.feed.now += 86401
    assert details(pair.feed.s, pair.s, key)["sports_status"] == "sports_check_required"
