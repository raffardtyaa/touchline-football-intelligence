"""Guard the existing results-only model with source, clock and identity checks."""

from math import isfinite, log

from sqlalchemy import select

from lab.api.storage import fixtures, jobs, seasons, snapshots
from lab.football.data import Fixture, Result
from lab.football.features import build
from lab.football.models import forecast

from .provider import day, utc
from .sync import fresh, put, records

VERSION = "results-v1.0/dc-current-v1"
SUPPORTED = {("England", "Premier League"): "en.1", ("Germany", "Bundesliga"): "de.1"}
INSUFFICIENT = "INSUFFICIENT HISTORICAL DATA — PREDICTION UNAVAILABLE"


def identity(m):
    return [
        m[k] for k in ("provider", "league", "season", "home_id", "away_id", "kickoff")
    ]


def saved(c, key):
    return (
        c.execute(
            select(snapshots).where(
                snapshots.c.fixture == key, snapshots.c.version == VERSION
            )
        )
        .mappings()
        .first()
    )


def assessment(m, snapshot):
    if not snapshot or snapshot["identity"] != identity(m):
        return None
    out = {k: snapshot[k] for k in ("version", "created", "cutoff", "prediction")}
    if m["status"] == "FT" and None not in (m["home_score"], m["away_score"]):
        diff = m["home_score"] - m["away_score"]
        outcome = 0 if diff > 0 else 1 if diff == 0 else 2
        out["evaluation"] = {
            "outcome": ["Home", "Draw", "Away"][outcome],
            "log_loss": -log(max(snapshot["prediction"]["p"][outcome], 1e-15)),
        }
    return out


def compatible(m, s):
    return (
        s
        and s["kind"] == "League"
        and s["current"]
        and s["start"]
        and s["end"]
        and s["start"] <= str(day(m["kickoff"])) <= s["end"]
        and (m["country"], m["competition"]) == (s["country"], s["competition"])
        and (s["country"], s["competition"]) in SUPPORTED
    )


def prepare(m, s, rows, now):
    if not compatible(m, s):
        return None
    league = SUPPORTED[m["country"], m["competition"]]
    start = m["kickoff"] - 731 * 86400
    cutoff = min(now, m["kickoff"] - 86400)

    def fixture(r):
        return Fixture(
            league,
            str(r["season"]),
            str(r["home_id"]),
            str(r["away_id"]),
            utc(r["kickoff"]),
        )

    target = fixture(m)
    history = []
    seen = set()
    evidence = []
    recent = set()
    for r in rows:
        if (
            r["status"] != "FT"
            or not r["confirmed"]
            or r["provider"] != m["provider"]
            or r["league"] != m["league"]
            or r["season"] != m["season"]
            or r["id"] == m["id"]
            or (r["country"], r["competition"]) != (m["country"], m["competition"])
            or not start <= r["kickoff"]
            or not s["start"] <= str(day(r["kickoff"])) <= s["end"]
            or None in (r["home_score"], r["away_score"], r["first_final"])
        ):
            continue
        available = max(
            r["kickoff"] + 172800,
            r["first_final"],
            r["changed"],
            r["completed"] or 0,
            r["updated"] or 0,
        )
        if available >= cutoff:
            continue
        f = fixture(r)
        if f.id in seen:
            return None
        seen.add(f.id)
        if r["kickoff"] >= cutoff - 120 * 86400:
            recent.update((f.home, f.away))
        history.append(Result(f, (r["home_score"], r["away_score"])))
        evidence.append(
            [
                r["external_id"],
                r["kickoff"],
                r["home_id"],
                r["away_id"],
                r["home_score"],
                r["away_score"],
                available,
            ]
        )
    if len(history) < 90 or not {target.home, target.away} <= recent:
        return None
    try:
        features = build(target, history)
        if min(features.games) < 8 or not all(
            map(isfinite, (*features.base, *features.strength, features.elo_gap))
        ):
            return None
        p = forecast(features, {})["Dixon-Coles"]["p"]
        if not all(0 <= v <= 1 for v in p) or abs(sum(p) - 1) > 1e-9:
            return None
    except (ValueError, OverflowError):
        return None
    return {
        "fixture": m["id"],
        "version": VERSION,
        "identity": identity(m),
        "created": now,
        "kickoff": m["kickoff"],
        "cutoff": cutoff,
        "evidence": sorted(evidence),
        "prediction": {
            "model": "Dixon-Coles",
            "p": list(p),
            "prior": features.n,
            "games": list(features.games),
            "excluded": ["shot xG", "odds", "lineups", "injuries"],
        },
    }


def generate(service, key):
    with service.db.begin() as c:
        m = (
            c.execute(select(fixtures).where(fixtures.c.id == key).with_for_update())
            .mappings()
            .first()
        )
        if not m:
            return {"reason": "unknown_fixture"}
        previous = saved(c, key)
        if previous:
            result = assessment(m, previous)
            return result or {"reason": "schedule_or_identity_changed"}
        now = service.clock()
        if (
            m["status"] != "NS"
            or now > m["kickoff"] - 86400
            or m["synced"] > now
            or m["home_score"] is not None
            or m["away_score"] is not None
        ):
            return {"reason": "outside_forecast_window"}
        scopes = ["catalog", str(day(m["kickoff"]))]
        tasks = records(c, jobs, jobs.c.scope.in_(scopes))
        if (
            not m["confirmed"]
            or len(tasks) != 2
            or not all(fresh(j, now, service.cfg) for j in tasks)
        ):
            return {"reason": "stale_or_unverified"}
        cat = records(
            c, seasons, seasons.c.league == m["league"], seasons.c.season == m["season"]
        )
        if not cat or cat[0]["synced"] != next(
            j["success"] for j in tasks if j["scope"] == "catalog"
        ):
            return {"reason": INSUFFICIENT}
        history = records(
            c,
            fixtures,
            fixtures.c.league == m["league"],
            fixtures.c.season == m["season"],
            fixtures.c.status == "FT",
        )
        row = prepare(m, cat[0], history, now)
        if not row:
            return {"reason": INSUFFICIENT}
        put(c, snapshots, [row])
        return assessment(m, saved(c, key))
