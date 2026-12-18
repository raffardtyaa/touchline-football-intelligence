"""Private API over the local cache. Only explicit POSTs and the worker spend requests."""

from collections import Counter
from contextlib import asynccontextmanager
from datetime import datetime
from threading import Event, Thread
from typing import Annotated, Literal

from fastapi import APIRouter, Path, Query
from sqlalchemy import select

from lab.api.storage import budget, events, fixtures, jobs, seasons, snapshots

from .predict import INSUFFICIENT, SUPPORTED, VERSION, assessment, compatible, generate
from .provider import ACTIVE, CHANGES, FINAL, PROVIDER, WIB, day
from .sync import fresh, plan, records, where

View = Literal["upcoming", "live", "finished"]
Days = Annotated[int | None, Query(ge=1, le=30)]
Key = Annotated[str, Path(pattern="^[0-9a-f]{32}$")]


def lifecycle(service):
    @asynccontextmanager
    async def lifespan(app):
        worker = None
        stop = Event()
        if service.cfg.automatic and not service.cfg.blocker:
            worker = Thread(target=service.loop, args=(stop,), daemon=True)
            worker.start()
        try:
            yield
        finally:
            stop.set()
            if worker:
                worker.join(timeout=12)

    return lifespan


def status(c, service, scopes):
    now = service.clock()
    cfg = service.cfg
    tasks = {r["scope"]: r for r in records(c, jobs, jobs.c.scope.in_(scopes))}
    b = next(iter(records(c, budget)), {})
    ok = [s for s in scopes if fresh(tasks.get(s), now, cfg)]
    latest = max([j["success"] or 0 for j in tasks.values()], default=0)
    blocked = cfg.blocker
    heartbeat = b.get("heartbeat", 0)
    last_event = (
        c.execute(
            select(events).where(where(events)).order_by(events.c.id.desc()).limit(1)
        )
        .mappings()
        .first()
    )
    state = (
        "blocked"
        if blocked
        else "fresh"
        if len(ok) == len(scopes)
        else "partial"
        if ok
        else "stale"
        if latest
        else "unverified"
    )
    return {
        "provider": PROVIDER,
        "state": state,
        "blocker": blocked,
        "last_success": latest or None,
        "now": now,
        "jobs": list(tasks.values()),
        "expected": len(scopes),
        "fresh": len(ok),
        "last_event": dict(last_event) if last_event else None,
        "worker": bool(service.worker and heartbeat and now - heartbeat < 180),
        "heartbeat": heartbeat or None,
        "blocked_until": b.get("blocked", 0) if b.get("blocked", 0) > now else None,
        "requests_today": b.get("daily", 0) if b.get("day") == now // 86400 else 0,
        "limit": cfg.daily,
        "live_interval": cfg.live,
    }


def board(service, view, days):
    now = service.clock()
    today = day(now)
    days = days or service.cfg.days
    scopes = list(plan(view, now, days))
    midnight = int(datetime.combine(today, datetime.min.time(), WIB).timestamp())
    criterion = {
        "live": fixtures.c.status.in_(ACTIVE)
        & (fixtures.c.kickoff >= midnight - 172800),
        "upcoming": fixtures.c.kickoff.between(
            midnight, midnight + (days + 1) * 86400 - 1
        )
        & fixtures.c.status.in_(CHANGES | {"NS"}),
        "finished": fixtures.c.kickoff.between(midnight - 172800, now)
        & fixtures.c.status.in_(FINAL),
    }[view]
    with service.db.connect() as c:
        meta = status(c, service, scopes)
        tasks = {j["scope"]: j for j in meta["jobs"]}
        matches = records(c, fixtures, criterion)
        matches.sort(key=lambda r: (r["kickoff"], r["id"]), reverse=view == "finished")
        leagues = {m["league"] for m in matches}
        cat = {
            (r["league"], r["season"]): r
            for r in records(c, seasons, seasons.c.league.in_(leagues))
        }
        preds = {
            r["fixture"]: r
            for r in c.execute(
                select(snapshots).where(snapshots.c.version == VERSION)
            ).mappings()
        }
        played = Counter()
        counts = Counter()
        if view == "upcoming":
            eligible = {
                m["league"]
                for m in matches
                if compatible(m, cat.get((m["league"], m["season"])))
            }
            f = fixtures.c
            for league, year, h, a in c.execute(
                select(f.league, f.season, f.home_id, f.away_id).where(
                    where(fixtures),
                    f.league.in_(eligible),
                    f.status == "FT",
                    f.confirmed.is_(True),
                    f.home_score.is_not(None),
                    f.away_score.is_not(None),
                    f.kickoff < now - 172800,
                    f.changed < now,
                    f.first_final < now,
                )
            ):
                counts[league, year] += 1
                played[league, year, h] += 1
                played[league, year, a] += 1
        output = []
        for m in matches:
            scope = "live" if view == "live" else str(day(m["kickoff"]))
            task = tasks.get(scope)
            m["fresh"] = bool(
                m["confirmed"]
                and fresh(task, now, service.cfg)
                and (
                    view != "live"
                    or 0 <= now - m["synced"] < 120
                    and m["synced"] >= task["success"] - 1
                )
            )
            m["as_live"] = (
                view == "live" and m["fresh"] and m["status"] not in ("SUSP", "INT")
            )
            m["upcoming"] = (
                m["status"] == "NS" and m["kickoff"] > now and m["confirmed"]
            )
            season = cat.get((m["league"], m["season"]))
            m["stats_available"] = bool(
                season and season["capabilities"]["match_statistics"] is True
            )
            m["snapshot"] = assessment(m, preds.get(m["id"]))
            if view == "upcoming":
                m["availability"] = (
                    "Schedule unconfirmed"
                    if not m["upcoming"]
                    else "Stale data"
                    if not m["fresh"]
                    else INSUFFICIENT
                    if not compatible(m, season)
                    or counts[m["league"], m["season"]] < 90
                    or min(
                        played[m["league"], m["season"], t]
                        for t in (m["home_id"], m["away_id"])
                    )
                    < 8
                    else "Forecast window closed"
                    if now > m["kickoff"] - 86400
                    else "Check eligibility"
                )
            output.append(m)
        return {"meta": meta, "days": days, "matches": output}


def coverage(service, country, current):
    with service.db.connect() as c:
        meta = status(c, service, ["catalog"])
        countries = sorted(
            c.scalars(select(seasons.c.country).where(where(seasons)).distinct())
        )
        filters = []
        if country:
            filters.append(seasons.c.country == country)
        if current:
            filters.append(seasons.c.current.is_(True))
        rows = records(c, seasons, *filters)
        observed = {}
        cols = [
            fixtures.c.league,
            fixtures.c.season,
            fixtures.c.status,
            fixtures.c.home_score,
            fixtures.c.away_score,
        ]
        for league, year, state, h, a in c.execute(
            select(*cols).where(where(fixtures), fixtures.c.confirmed.is_(True))
        ):
            flags = observed.setdefault((league, year), {"fixtures": True})
            if state in FINAL and None not in (h, a):
                flags["historical_results"] = True
            if state in ACTIVE and None not in (h, a):
                flags["live_scores"] = True
        # A returned team split establishes evidence for this season only.
        for league, year, stats in c.execute(
            select(fixtures.c.league, fixtures.c.season, fixtures.c.statistics).where(
                where(fixtures),
                fixtures.c.confirmed.is_(True),
                fixtures.c.stats_at.is_not(None),
            )
        ):
            if not stats:
                continue
            flags = observed.setdefault((league, year), {})
            flags["team_statistics"] = True
            if any("expected_goals" in line for line in stats.values()):
                flags["expected_goals"] = True
        for r in rows:
            flags = r["capabilities"]
            flags.update(observed.get((r["league"], r["season"]), {}))
            r["verified"] = (
                meta["state"] == "fresh" and r["synced"] == meta["last_success"]
            )
            r["prediction_readiness"] = (
                "Fixture checks required"
                if (r["country"], r["competition"]) in SUPPORTED and r["current"]
                else "Unavailable"
            )
        return {
            "meta": meta,
            "countries": countries,
            "seasons": sorted(
                rows, key=lambda r: (r["country"], r["competition"], -r["season"])
            ),
        }


def router(service, odds=None):
    routes = APIRouter(prefix="/v1/current")

    @routes.get("/fixtures")
    def fixtures_view(view: View = "upcoming", days: Days = None):
        return board(service, view, days)

    @routes.get("/catalog")
    def catalog_view(country: str = "", current: bool = True):
        data = coverage(service, country, current)
        if odds is not None:
            from lab.markets.secondary import discovered

            with service.db.connect() as c:
                active = discovered(c, service.clock())
            for season in data["seasons"]:
                sport, state = odds.eligibility(season, active)
                season["secondary"] = {"sport": sport, "status": state}
        return data

    @routes.get("/log")
    def log():
        with service.db.connect() as c:
            return list(
                c.execute(
                    select(events)
                    .where(where(events))
                    .order_by(events.c.id.desc())
                    .limit(50)
                ).mappings()
            )

    @routes.post("/sync")
    def sync(
        view: Literal["upcoming", "live", "finished", "catalog", "all"],
        days: Days = None,
    ):
        return service.refresh(view, days, manual=True)

    @routes.post("/history/{league}/{season}")
    def history(
        league: Annotated[int, Path(gt=0, le=2147483647)],
        season: Annotated[int, Path(ge=1850, le=2200)],
    ):
        return {"result": service.run(f"history:{league}:{season}", True)}

    @routes.post("/statistics/{key}")
    def statistics(key: Key):
        return {"result": service.run("statistics:" + key, True)}

    @routes.post("/predict/{key}")
    def predict(key: Key):
        return generate(service, key)

    return routes
