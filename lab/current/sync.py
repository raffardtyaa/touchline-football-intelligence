"""Quota reservations commit before HTTP. A failed page never partially updates a scope."""

import time
from datetime import datetime, timedelta
from uuid import uuid4

from sqlalchemy import select, update
from sqlalchemy.dialects.postgresql import insert as pg
from sqlalchemy.dialects.sqlite import insert as sqlite
from sqlalchemy.exc import SQLAlchemyError

from lab.api.storage import budget, events, fixtures, jobs, seasons

from .provider import (
    ACTIVE,
    FINAL,
    PROVIDER,
    WIB,
    ZONE,
    Failure,
    Settings,
    catalog,
    day,
    normalize,
    request,
)


def epoch():
    return int(time.time())


def where(table, source=PROVIDER):
    return table.c.provider == source


def records(conn, table, *criteria, source=PROVIDER):
    return [
        dict(x)
        for x in conn.execute(
            select(table).where(where(table, source), *criteria)
        ).mappings()
    ]


def put(conn, table, rows, keys=None):
    if not rows:
        return
    stmt = (pg if conn.dialect.name == "postgresql" else sqlite)(table)
    if keys is None:
        stmt = stmt.on_conflict_do_nothing()
    else:
        stmt = stmt.on_conflict_do_update(
            index_elements=keys,
            set_={k: stmt.excluded[k] for k in rows[0] if k not in keys},
        )
    conn.execute(stmt, rows)


def plan(view, now, days):
    today = day(now)
    if view in ("all", "catalog"):
        yield "catalog"
    if view in ("all", "live"):
        yield "live"
    if view in ("all", "upcoming", "finished"):
        yield str(today)
    if view in ("all", "finished"):
        for n in (1, 2):
            yield str(today - timedelta(days=n))
    if view in ("all", "upcoming"):
        for n in range(1, days + 1):
            yield str(today + timedelta(days=n))


def interval(scope, now, cfg):
    if scope == "live":
        return cfg.live
    if scope == "catalog" or ":" in scope:
        return 86400
    if scope == str(day(now)):
        return 3600
    if scope < str(day(now)):
        return 21600
    return 86400


def fresh(job, now, cfg):
    if not job or job["result"] != "ok" or cfg.blocker:
        return False
    ttl = 120 if job["scope"] == "live" else interval(job["scope"], now, cfg) + 300
    return 0 <= now - job["success"] < ttl


def merge(conn, raw, scope, now):
    rows = {}
    for payload in raw:
        new = normalize(payload, now)
        if scope == "live":
            if new["status"] not in ACTIVE:
                raise ValueError
        elif scope.startswith("history:"):
            _, league, season = scope.split(":")
            if (new["league"], new["season"]) != (int(league), int(season)) or new[
                "status"
            ] not in FINAL:
                raise ValueError
        elif str(day(new["kickoff"])) != scope:
            raise ValueError
        key = new["id"]
        if key in rows and rows[key] != new:
            raise ValueError
        rows[key] = new
    previous = {}
    ids = list(rows)
    for start in range(0, len(ids), 500):
        previous.update(
            {
                r["id"]: r
                for r in records(
                    conn, fixtures, fixtures.c.id.in_(ids[start : start + 500])
                )
            }
        )
    for key, new in rows.items():
        old = previous.get(key, {})
        if (
            old.get("status") in FINAL
            and (
                new["status"] not in FINAL
                or ("score" in new["missing"] and "score" not in old["missing"])
            )
            or old.get("updated")
            and new["updated"]
            and old["updated"] > new["updated"]
            or old.get("status") in ACTIVE
            and new["status"] == "NS"
            and new["kickoff"] == old["kickoff"]
        ):
            raise Failure("regressive_update")
        new["original"] = old.get("original", new["kickoff"])
        new["first_final"] = old.get("first_final") or (
            now if new["status"] in FINAL else None
        )
        if old.get("completed") and not new["completed"]:
            new["completed"] = old["completed"]
            new["missing"].remove("completion_time")
        same = all(
            old.get(k) == new[k]
            for k in (
                "kickoff",
                "status",
                "home_score",
                "away_score",
                "league",
                "season",
                "home_id",
                "away_id",
            )
        )
        new["changed"] = old["changed"] if same else now
        new["statistics"] = old.get("statistics") if same else None
        new["stats_at"] = old.get("stats_at") if same else None
    # A disappeared fixture may have moved to another date. Keep its record but withdraw confirmation.
    if not scope.startswith("history:"):
        if scope == "live":
            criterion = fixtures.c.status.in_(ACTIVE)
        else:
            start = int(datetime.fromisoformat(scope).replace(tzinfo=WIB).timestamp())
            criterion = fixtures.c.kickoff.between(start, start + 86399)
        conn.execute(
            update(fixtures).where(where(fixtures), criterion).values(confirmed=False)
        )
    put(conn, fixtures, list(rows.values()), ["id"])
    return len(rows)


def merge_catalog(conn, raw, now):
    rows = {}
    for item in raw:
        for row in catalog(item, now):
            key = row["league"], row["season"]
            if key in rows and rows[key] != row:
                raise ValueError
            rows[key] = row
    if not rows:
        raise Failure("empty_catalog")
    put(conn, seasons, list(rows.values()), ["provider", "league", "season"])
    return len(rows)


def stats(conn, items, key, now):
    match = records(conn, fixtures, fixtures.c.id == key)[0]
    result = {}
    for item in items:
        team = item["team"]["id"]
        if team not in (match["home_id"], match["away_id"]) or team in result:
            raise ValueError
        result[team] = {}
        for stat in item["statistics"]:
            name, value = stat["type"], stat["value"]
            if not isinstance(name, str) or type(value) not in (
                int,
                float,
                str,
                type(None),
            ):
                raise ValueError
            if (
                isinstance(value, str)
                and not value.replace(".", "", 1).rstrip("%").isdigit()
            ):
                raise ValueError
            if value is not None:
                result[team][name] = value
    if not any(result.values()):
        raise Failure("statistics_unavailable")
    conn.execute(
        update(fixtures)
        .where(fixtures.c.id == key)
        .values(statistics=result, stats_at=now)
    )
    return len(result)


class Sync:
    source = PROVIDER

    def __init__(self, engine, settings=None, transport=None, clock=epoch):
        self.db = engine
        self.cfg = settings or Settings.environment()
        self.transport = transport
        self.clock = clock
        self.worker = False

    def initialize(self, c):
        put(
            c,
            budget,
            [
                {
                    "provider": self.source,
                    "day": 0,
                    "minute": 0,
                    "daily": 0,
                    "burst": 0,
                    "blocked": 0,
                    "lease": 0,
                    "owner": "",
                    "heartbeat": 0,
                }
            ],
        )

    def reserve(self, owner, units=1):
        now = self.clock()
        with self.db.begin() as c:
            locked = c.execute(
                update(budget)
                .where(where(budget, self.source), budget.c.owner == owner)
                .values(lease=now + 180)
            )
            if locked.rowcount != 1:
                raise Failure("busy")
            b = records(c, budget, source=self.source)[0]
            today, minute = now // 86400, now // 60
            d = b["daily"] if b["day"] == today else 0
            m = b["burst"] if b["minute"] == minute else 0
            if b["blocked"] > now:
                raise Failure("cooldown", b["blocked"] - now)
            if d + units > self.cfg.daily:
                raise Failure("daily_limit", (today + 1) * 86400 - now)
            if m >= self.cfg.minute:
                raise Failure("minute_limit", (minute + 1) * 60 - now)
            c.execute(
                update(budget)
                .where(where(budget, self.source))
                .values(day=today, minute=minute, daily=d + units, burst=m + 1)
            )

    def limits(self, headers):
        now = self.clock()
        until = 0
        if headers.get("x-ratelimit-remaining") == "0":
            until = now + 61
        if headers.get("x-ratelimit-requests-remaining") == "0":
            until = (now // 86400 + 1) * 86400
        if until:
            with self.db.begin() as c:
                c.execute(
                    update(budget)
                    .where(where(budget, self.source), budget.c.blocked < until)
                    .values(blocked=until)
                )

    def acquire(self, scope, manual, owner):
        now = self.clock()
        with self.db.begin() as c:
            self.initialize(c)
            lock = c.execute(
                update(budget)
                .where(where(budget, self.source), budget.c.lease <= now)
                .values(lease=now + 180, owner=owner)
            )
            if lock.rowcount != 1:
                return "busy", {}
            b = records(c, budget, source=self.source)[0]
            job = next(
                iter(records(c, jobs, jobs.c.scope == scope, source=self.source)), {}
            )
            reason = None
            if b["blocked"] > now:
                reason = "cooldown"
            # A future date turns into today's hourly job at midnight WIB.
            due = job.get("next_at", 0)
            if job and not job["failures"]:
                due = min(due, job["attempt"] + interval(scope, now, self.cfg))
            if (
                job
                and now < due
                and (not manual or job["failures"] or now - job["attempt"] < 60)
            ):
                reason = "cached" if not job["failures"] else "backoff"
            if reason:
                c.execute(
                    update(budget)
                    .where(where(budget, self.source))
                    .values(lease=0, owner="")
                )
            return reason, job

    def endpoint(self, scope):
        if scope == "catalog":
            return "/leagues", {}
        if scope == "live":
            return "/fixtures", {"live": "all", "timezone": ZONE}
        if scope.startswith("statistics:"):
            with self.db.connect() as c:
                key = scope.split(":")[1]
                rows = records(c, fixtures, fixtures.c.id == key)
                if not rows or rows[0]["status"] not in FINAL:
                    raise Failure("not_eligible")
                m = rows[0]
                cat = records(
                    c,
                    seasons,
                    seasons.c.league == m["league"],
                    seasons.c.season == m["season"],
                )
                if not cat or cat[0]["capabilities"]["match_statistics"] is not True:
                    raise Failure("not_eligible")
                return "/fixtures/statistics", {"fixture": m["external_id"]}
        if scope.startswith("history:"):
            _, league, season = scope.split(":")
            with self.db.connect() as c:
                if not records(
                    c,
                    seasons,
                    seasons.c.league == int(league),
                    seasons.c.season == int(season),
                ):
                    raise Failure("unknown_season")
            return "/fixtures", {
                "league": league,
                "season": season,
                "status": "FT",
                "timezone": ZONE,
            }
        return "/fixtures", {"date": scope, "timezone": ZONE}

    def fetch(self, scope, owner):
        path, params = self.endpoint(scope)
        return request(
            self.cfg,
            path,
            params,
            self.transport,
            lambda: self.reserve(owner),
            self.limits,
        )

    def persist(self, c, scope, raw, now):
        if scope == "catalog":
            return merge_catalog(c, raw, now)
        elif scope.startswith("statistics:"):
            return stats(c, raw, scope.split(":")[1], now)
        else:
            return merge(c, raw, scope, now)

    def run(self, scope, manual=False):
        if self.cfg.blocker:
            return self.cfg.blocker
        owner = uuid4().hex
        reason, job = self.acquire(scope, manual, owner)
        if reason:
            return reason
        count, retry, result = 0, 0, "ok"
        try:
            raw = self.fetch(scope, owner)
            now = self.clock()
            with self.db.begin() as c:
                lock = c.execute(
                    update(budget)
                    .where(where(budget, self.source), budget.c.owner == owner)
                    .values(lease=now + 180)
                )
                if lock.rowcount != 1:
                    raise Failure("busy")
                count = self.persist(c, scope, raw, now)
        except Failure as exc:
            result, retry = exc.code, exc.retry
        except SQLAlchemyError:
            result = "storage_error"
        except (
            ValueError,
            TypeError,
            KeyError,
            IndexError,
            AttributeError,
            OverflowError,
            OSError,
        ):
            result = "invalid_response"
        if result != "ok":
            now = self.clock()
        failed = job.get("failures", 0) + 1 if result != "ok" else 0
        wait = (
            max(retry, min(3600, 60 * 2 ** min(failed - 1, 6)))
            if failed
            else interval(scope, now, self.cfg)
        )
        with self.db.begin() as c:
            if not c.execute(
                update(budget)
                .where(where(budget, self.source), budget.c.owner == owner)
                .values(lease=0, owner="")
            ).rowcount:
                return "busy"
            if result in (
                "authentication",
                "rate_limit",
                "daily_limit",
                "minute_limit",
                "network_error",
                "provider_error",
            ):
                c.execute(
                    update(budget)
                    .where(where(budget, self.source), budget.c.blocked < now + wait)
                    .values(blocked=now + wait)
                )
            entry = {
                "provider": self.source,
                "scope": scope,
                "result": result,
                "rows": count,
            }
            c.execute(events.insert().values(**entry, at=now))
            put(
                c,
                jobs,
                [
                    dict(
                        **entry,
                        attempt=now,
                        next_at=now + wait,
                        failures=failed,
                        success=job.get("success") if failed else now,
                    )
                ],
                ["provider", "scope"],
            )
        return result

    def refresh(self, view, days=None, manual=False, stop=None):
        if self.cfg.blocker:
            return {"provider": self.cfg.blocker}
        output = {}
        now = self.clock()
        scopes = list(plan(view, now, days or self.cfg.days))
        with self.db.connect() as c:
            known = {j["scope"]: j for j in records(c, jobs, jobs.c.scope.in_(scopes))}
        # Complete partial manual ranges before re-spending quota on fresh dates.
        if manual and view in ("upcoming", "finished"):
            missing = [s for s in scopes if not fresh(known.get(s), now, self.cfg)]
            scopes = missing or scopes
        for scope in scopes:
            job = known.get(scope)
            if (
                not manual
                and job
                and now < job["next_at"]
                and (
                    job["failures"]
                    or now < job["attempt"] + interval(scope, now, self.cfg)
                )
            ):
                output[scope] = "cached"
                continue
            if stop and stop.is_set():
                break
            output[scope] = self.run(scope, manual)
            if output[scope] in (
                "busy",
                "cooldown",
                "daily_limit",
                "minute_limit",
                "authentication",
                "network_error",
                "rate_limit",
                "provider_error",
            ):
                break
        return output

    def loop(self, stop):
        self.worker = True
        try:
            while not stop.is_set():
                with self.db.begin() as c:
                    self.initialize(c)
                    c.execute(
                        update(budget)
                        .where(where(budget, self.source))
                        .values(heartbeat=self.clock())
                    )
                self.refresh("all", stop=stop)
                stop.wait(30)
        finally:
            self.worker = False
