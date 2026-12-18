"""Cache queries and explicit, quota-consuming provider actions."""

from typing import Annotated, Literal

from fastapi import APIRouter, HTTPException, Path, Query
from sqlalchemy import select

from lab.api.storage import budget, events, reports
from lab.current.predict import assessment, identity, saved
from lab.current.provider import PROVIDER, Failure
from lab.current.sync import records

from .common import SECONDARY, check_catalog, check_schedule, context, job, observations
from .prices import comparison
from .primary import EXTRAS, Extras
from .secondary import discovered
from .validation import validation

Key = Annotated[str, Path(pattern="^[0-9a-f]{32}$")]
Endpoint = Literal[
    "standings",
    "home_stats",
    "away_stats",
    "lineups",
    "injuries",
    "odds",
    "bookmakers",
    "archive",
]


def discovery(odds):
    now = odds.clock()
    with odds.db.connect() as c:
        state = job(c, SECONDARY, "sports")
        available = discovered(c, now)
        b = next(iter(records(c, budget, source=SECONDARY)), {})
        return {
            "provider": SECONDARY,
            "blocker": odds.cfg.blocker,
            "job": state,
            "sports": list((available or {}).values()) if not odds.cfg.blocker else [],
            "historical_enabled": odds.cfg.historical,
            "region": odds.cfg.region,
            "reserved": b.get("daily", 0) if b.get("day") == now // 86400 else 0,
            "limit": odds.cfg.daily,
            "blocked_until": b.get("blocked", 0) if b.get("blocked", 0) > now else None,
        }


def fixture(c, key):
    try:
        return context(c, key)
    except Failure:
        raise HTTPException(404, "Unknown fixture") from None


def matrix(c, m, s, primary, odds, now):
    sport, availability = odds.eligibility(m, discovered(c, now))
    catalog = schedule = None
    try:
        check_catalog(c, m, s, now)
    except Failure as e:
        catalog = e.code
    try:
        check_schedule(c, m, now)
    except Failure as e:
        schedule = e.code
    flags = s["capabilities"] if s else {}
    entries = []
    for kind in (*EXTRAS, "bookmakers"):
        other = kind == "bookmakers"
        source = SECONDARY if other else PROVIDER
        scope = kind + ":" + m["id"]
        reason = (None if sport else availability) if other else primary.cfg.blocker
        result = job(c, source, scope)
        if flags.get(kind) is False:
            reason = reason or "unavailable"
        blocked = (
            reason or catalog or (schedule if kind in ("bookmakers", "odds") else None)
        )
        entries.append(
            {
                "provider": source,
                "endpoint": kind,
                "coverage": True if other and sport else flags.get(kind),
                "blocked": blocked,
                "job": result,
            }
        )
    return entries, sport, availability


def details(primary, odds, key):
    now = primary.clock()
    with primary.db.connect() as c:
        m, s = fixture(c, key)
        model = assessment(m, saved(c, key))
        entries, sport, status = matrix(c, m, s, primary, odds, now)
        data = records(c, reports, reports.c.fixture == key)
        quotes = []
        archive_quotes = []
        history = []
        for entry in entries:
            kind = entry["endpoint"]
            source = entry["provider"]
            task = entry["job"]
            ok = not entry["blocked"] and task and task["result"] == "ok"
            if kind in ("odds", "bookmakers"):
                rows = observations(c, m, source)
                history.extend(
                    [
                        {
                            k: r[k]
                            for k in (
                                "provider",
                                "event",
                                "received",
                                "captured",
                                "archive",
                                "quotes",
                            )
                        }
                        for r in rows
                    ]
                )
                for q in comparison(
                    [r for r in rows if r["archive"]],
                    now,
                    enabled=False,
                    show_archives=True,
                ):
                    archive_quotes.append({**q, "provider": source})
                for q in comparison(rows, now, model, enabled=bool(ok)):
                    quotes.append({**q, "provider": source})
            else:
                report = next(
                    (
                        r
                        for r in data
                        if r["endpoint"] == kind and r["identity"] == identity(m)
                    ),
                    None,
                )
                entry["report"] = report
                entry["fresh"] = bool(
                    ok
                    and report
                    and 0
                    <= now - report["received"]
                    < (900 if kind in ("injuries", "lineups") else 86400)
                )
        candidates = []
        for q in quotes:
            for pos, metric in enumerate(q["comparison"] or []):
                if metric["ev"] > 1e-12:
                    candidates.append(
                        {
                            **metric,
                            "label": q["labels"][pos],
                            "price": q["decimal"][pos],
                            "provider": q["provider"],
                            "book": q["title"],
                            "model_at": model["created"],
                            "quote_at": q["updated"],
                            "decision_at": now,
                        }
                    )
        flags = s["capabilities"] if s else {}
        observed_xg = any(
            "expected_goals" in t for t in (m["statistics"] or {}).values()
        )
        return {
            "coverage": {
                "fixture": "confirmed" if m["confirmed"] else "unconfirmed",
                "match_statistics": "observed"
                if m["statistics"]
                else "listed"
                if flags.get("match_statistics")
                else "unavailable"
                if flags.get("match_statistics") is False
                else "unknown",
                "expected_goals": "observed" if observed_xg else "unknown",
                "historical_odds": "observed"
                if any(r["archive"] for r in history)
                else "unchecked"
                if odds.cfg.historical and sport
                else "disabled",
            },
            "id": key,
            "now": now,
            "league": m["league"],
            "season": m["season"],
            "competition": m["competition"],
            "country": m["country"],
            "kickoff": m["kickoff"],
            "sport": sport,
            "sports_status": status,
            "endpoints": entries,
            "quotes": quotes,
            "archive_quotes": archive_quotes,
            "model": model,
            "history": sorted(history, key=lambda r: r["captured"], reverse=True),
            "candidate": max(candidates, key=lambda x: x["ev"], default=None),
            "historical_enabled": odds.cfg.historical and bool(sport),
        }


def market_router(service, odds):
    routes = APIRouter(prefix="/v1/markets")
    primary = Extras(service.db, service.cfg, service.transport, service.clock)

    @routes.get("/sports")
    def sports():
        return discovery(odds)

    @routes.post("/sports")
    def refresh_sports():
        return {"result": odds.run("sports", True)}

    @routes.get("/validation")
    def validate():
        return validation(service.db)

    @routes.get("/log")
    def log():
        with service.db.connect() as c:
            return list(
                c.execute(
                    select(events)
                    .where(events.c.provider.in_([PROVIDER, SECONDARY]))
                    .order_by(events.c.id.desc())
                    .limit(50)
                ).mappings()
            )

    @routes.get("/{key}")
    def get(key: Key):
        return details(primary, odds, key)

    @routes.post("/{key}/{endpoint}")
    def refresh(
        key: Key,
        endpoint: Endpoint,
        at: Annotated[int | None, Query(gt=0, le=32503680000)] = None,
    ):
        with service.db.connect() as c:
            fixture(c, key)
        if (at is not None) != (endpoint == "archive"):
            raise HTTPException(422, "Only archive requests require a timestamp")
        adapter = primary if endpoint in EXTRAS else odds
        return {
            "result": adapter.run(
                endpoint + ":" + key + (":" + str(at) if at else ""), True
            )
        }

    return routes
