"""The Odds API v4. Direct transport prevents httpx client URL logging of apiKey."""

import json
import os
import re
from dataclasses import dataclass, field, replace
from pathlib import Path

import httpx
from sqlalchemy import select, update

from lab.api.storage import budget, sports
from lab.current.predict import identity
from lab.current.provider import Failure, Settings, stamp, utc
from lab.current.sync import Sync, epoch, put

from .common import (
    COMPETITIONS,
    SECONDARY,
    check_catalog,
    check_schedule,
    context,
    event_for,
    job,
    store_sample,
)
from .prices import name, odds_api_quotes


@dataclass(frozen=True)
class OddsSettings:
    key: str = field(default="", repr=False)
    daily: int = 30
    minute: int = 8
    historical: bool = False
    region: str = "eu"
    mapping_invalid: bool = False

    @property
    def blocker(self):
        if self.mapping_invalid:
            return "invalid_mapping"
        if self.region not in {"uk", "eu", "us", "us2", "au"}:
            return "invalid_region"
        return Settings(key=self.key).blocker

    @classmethod
    def environment(cls):
        try:
            limit = int(os.getenv("ODDS_DAILY_CREDITS", "30"))
        except ValueError:
            limit = 0
        return cls(
            key=os.getenv("THE_ODDS_API_KEY", "").strip(),
            daily=max(0, min(limit, 100000)),
            historical=os.getenv("ODDS_HISTORICAL_ENABLED", "false").lower() == "true",
            region=os.getenv("ODDS_REGION", "eu"),
        )


def discovered(c, now):
    state = job(c, SECONDARY, "sports")
    if not state or state["result"] != "ok" or not 0 <= now - state["success"] < 86400:
        return None
    return {
        s["sport"]: dict(s)
        for s in c.execute(
            select(sports).where(sports.c.checked == state["success"])
        ).mappings()
    }


def catalog_rows(raw, now):
    found = {}
    for row in raw:
        key = name(row["key"])
        if not key.startswith("soccer_"):
            continue
        if (
            row["group"] != "Soccer"
            or not re.fullmatch(r"soccer_[a-z0-9_]+", key)
            or key in found
            or type(row["active"]) is not bool
        ):
            raise ValueError
        found[key] = {
            "sport": key,
            "active": row["active"],
            "title": name(row["title"]),
            "checked": now,
        }
    if not found:
        raise Failure("empty_catalog")
    return list(found.values())


class Odds(Sync):
    source = SECONDARY

    def __init__(
        self, engine, settings=None, transport=None, clock=epoch, bindings=None
    ):
        super().__init__(
            engine, settings or OddsSettings.environment(), transport, clock
        )
        self.competitions = dict(COMPETITIONS)
        self.aliases = {}
        try:
            self.configure(bindings)
        except (ValueError, KeyError, AttributeError, TypeError, OSError):
            self.cfg = replace(self.cfg, mapping_invalid=True)
            self.competitions.clear()
            self.aliases.clear()

    def configure(self, bindings):
        if bindings is None and os.getenv("ODDS_MAPPING_FILE"):
            bindings = json.loads(Path(os.environ["ODDS_MAPPING_FILE"]).read_text())
        if bindings is not None and not isinstance(bindings, list):
            raise TypeError
        for mapping in bindings or []:
            key = mapping["sport"]
            pair = name(mapping["country"]), name(mapping["competition"])
            if not re.fullmatch("soccer_[a-z0-9_]+", key) or not mapping.get(
                "evidence"
            ):
                raise ValueError("Invalid reviewed mapping")
            if any(
                type(i) is not int or i <= 0 for i in mapping.get("teams", {}).values()
            ):
                raise ValueError("Invalid team mapping")
            if key in self.competitions.values() and self.competitions.get(pair) != key:
                raise ValueError("Competition collision")
            if pair in self.competitions and self.competitions[pair] != key:
                raise ValueError("Competition conflict")
            self.competitions[pair] = key
            self.aliases[key] = mapping.get("teams", {})

    def eligibility(self, m, active):
        if self.cfg.blocker:
            return None, self.cfg.blocker
        if active is None:
            return None, "sports_check_required"
        key = self.competitions.get((m["country"], m["competition"]))
        if not key:
            return None, "no_verified_mapping"
        if key not in active or not active[key]["active"]:
            return None, "sport_inactive_or_absent"
        return key, "verified_active"

    def request(self, path, params, owner, cost):
        self.reserve(owner, cost)
        req = httpx.Request(
            "GET",
            "https://api.the-odds-api.com/v4/" + path,
            params={**params, "apiKey": self.cfg.key},
            headers={"Accept": "application/json"},
            extensions={"timeout": httpx.Timeout(12).as_dict()},
        )
        transport = self.transport or httpx.HTTPTransport(trust_env=False)
        try:
            from contextlib import closing

            with closing(transport.handle_request(req)) as response:
                response.read()
                if response.status_code in (401, 403):
                    raise Failure("authentication", 3600)
                if response.status_code == 429:
                    wait = response.headers.get("retry-after", "")
                    raise Failure(
                        "rate_limit", min(86400, int(wait)) if wait.isdigit() else 300
                    )
                if response.status_code != 200:
                    raise Failure("provider_error")
                remaining = response.headers.get("x-requests-remaining", "")
                if remaining.isdigit() and int(remaining) < 3:
                    with self.db.begin() as c:
                        c.execute(
                            update(budget)
                            .where(budget.c.provider == self.source)
                            .values(blocked=self.clock() + 3600)
                        )
                if self.cfg.key.encode() in response.content:
                    raise Failure("invalid_response")
                data = response.json()
                if self.cfg.key in str(data):
                    raise Failure("invalid_response")
                if isinstance(data, dict) and "error_code" in data:
                    raise Failure("access_or_parameters", 1800)
                return data
        except httpx.HTTPError:
            raise Failure("network_error") from None
        finally:
            if self.transport is None:
                transport.close()

    def fetch(self, scope, owner):
        if scope == "sports":
            return self.request("sports/", {"all": "true"}, owner, 0)
        mode, key, *dates = scope.split(":")
        archive = mode == "archive"
        now = self.clock()
        with self.db.connect() as c:
            m, s = context(c, key)
            check_catalog(c, m, s, now)
            sport, reason = self.eligibility(m, discovered(c, now))
            if not sport:
                raise Failure(reason)
            if not archive:
                check_schedule(c, m, now)
        params = {
            "regions": self.cfg.region,
            "markets": "h2h,spreads,totals",
            "oddsFormat": "decimal",
            "dateFormat": "iso",
        }
        path = "sports/" + sport + "/odds"
        if archive:
            if not self.cfg.historical:
                raise Failure("historical_disabled")
            when = int(dates[0])
            if not 0 < when < min(now, m["kickoff"]):
                raise Failure("outside_market_window")
            params["date"] = utc(when).strftime("%Y-%m-%dT%H:%M:%SZ")
            path = "historical/" + path
        data = self.request(path, params, owner, 30 if archive else 3)
        captured = self.clock()
        if archive:
            captured = stamp(data["timestamp"])
            if captured > when:
                raise Failure("future_snapshot")
            data = data["data"]
        if not isinstance(data, list):
            raise TypeError
        return identity(m), sport, data, captured

    def persist(self, c, scope, raw, now):
        if scope == "sports":
            rows = catalog_rows(raw, now)
            put(c, sports, rows, ["sport"])
            return len(rows)
        mode, key, *_ = scope.split(":")
        before, sport, events, at = raw
        m, s = context(c, key)
        check_catalog(c, m, s, now)
        if identity(m) != before or self.eligibility(m, discovered(c, now))[0] != sport:
            raise Failure("fixture_changed")
        if mode != "archive":
            check_schedule(c, m, now)
        event = event_for(c, m, sport, events, self.aliases)
        return store_sample(
            c,
            self.source,
            m,
            event["id"],
            sport,
            list(odds_api_quotes(event, at)),
            at,
            now,
            mode == "archive",
        )
