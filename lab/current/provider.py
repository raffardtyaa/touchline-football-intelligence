"""Direct API-SPORTS v3 REST adapter. No browser credentials or raw payload logging."""

import hashlib
import os
from dataclasses import dataclass, field
from datetime import UTC, date, datetime
from zoneinfo import ZoneInfo

import httpx
from pydantic import BaseModel, ConfigDict, Field, PositiveInt, StrictBool

PROVIDER = "api-football"
ZONE = "Asia/Jakarta"
WIB = ZoneInfo(ZONE)
ACTIVE = {"1H", "HT", "2H", "ET", "BT", "P", "LIVE", "INT", "SUSP"}
FINAL = {"FT", "AET", "PEN"}
CHANGES = {"PST", "CANC", "ABD", "TBD", "AWD", "WO"}


def utc(stamp):
    return datetime.fromtimestamp(stamp, UTC)


def day(stamp):
    return utc(stamp).astimezone(WIB).date()


def stamp(raw):
    dt = datetime.fromisoformat(raw)
    if dt.tzinfo is None:
        raise ValueError
    return int(dt.timestamp())


@dataclass(frozen=True)
class Settings:
    key: str = field(default="", repr=False)
    provider: str = PROVIDER
    days: int = 7
    daily: int = 95
    minute: int = 8
    live: int = 1800
    automatic: bool = True

    @property
    def blocker(self):
        if self.provider != PROVIDER:
            return "provider_disabled"
        if not self.key:
            return "missing_key"
        if (
            not self.key.isascii()
            or not self.key.isprintable()
            or any(ch.isspace() for ch in self.key)
        ):
            return "invalid_key"
        return None

    @classmethod
    def environment(cls):
        def number(name, default, low, high):
            try:
                return min(
                    high, max(low, int(os.getenv("FOOTBALL_" + name, str(default))))
                )
            except ValueError:
                return default

        return cls(
            os.getenv("API_FOOTBALL_KEY", "").strip(),
            os.getenv("FOOTBALL_DATA_PROVIDER", PROVIDER).lower(),
            number("DAYS", 7, 1, 30),
            number("DAILY_LIMIT", 95, 1, 100000),
            number("MINUTE_LIMIT", 8, 1, 300),
            number("LIVE_SECONDS", 1800, 60, 86400),
            os.getenv("FOOTBALL_AUTO_SYNC", "true").lower() in ("true", "1", "yes"),
        )


class Failure(Exception):
    def __init__(self, code, retry=0):
        self.code, self.retry = code, retry
        super().__init__(code)


class Strict(BaseModel):
    model_config = ConfigDict(strict=True, str_strip_whitespace=True, str_min_length=1)


class Team(Strict):
    id: PositiveInt
    name: str


class Pair(Strict):
    home: Team
    away: Team


class Scores(Strict):
    home: int | None = Field(None, ge=0)
    away: int | None = Field(None, ge=0)


class State(Strict):
    short: str
    elapsed: int | None = Field(None, ge=0)


class Kick(Strict):
    id: PositiveInt
    date: str
    timestamp: PositiveInt
    status: State
    updated: str | None = None
    completed: str | None = None


class League(Team):
    country: str
    season: int = Field(ge=1850, le=2200)


class Match(Strict):
    fixture: Kick
    league: League
    teams: Pair
    goals: Scores | None = None


def normalize(raw, now):
    m = Match.model_validate(raw)
    k, l, h, a, g = m.fixture, m.league, m.teams.home, m.teams.away, m.goals or Scores()
    s = k.status.short
    if (
        h.id == a.id
        or stamp(k.date) != k.timestamp
        or s not in ACTIVE | FINAL | CHANGES | {"NS"}
    ):
        raise ValueError
    completed = stamp(k.completed) if k.completed else None
    updated = stamp(k.updated) if k.updated else None
    if completed is not None and (
        s not in FINAL or not k.timestamp <= completed <= now
    ):
        raise ValueError
    if updated is not None and updated > now:
        raise ValueError
    if s in FINAL and k.timestamp > now:
        raise ValueError
    missing = []
    if s in ACTIVE | FINAL and None in (g.home, g.away):
        missing.append("score")
    if s in FINAL and completed is None:
        missing.append("completion_time")
    if updated is None:
        missing.append("source_update")
    return {
        "id": hashlib.sha256(f"{PROVIDER}:{k.id}".encode()).hexdigest()[:32],
        "provider": PROVIDER,
        "external_id": k.id,
        "league": l.id,
        "competition": l.name,
        "country": l.country,
        "season": l.season,
        "home_id": h.id,
        "away_id": a.id,
        "home": h.name,
        "away": a.name,
        "timezone": ZONE,
        "kickoff": k.timestamp,
        "status": s,
        "elapsed": k.status.elapsed,
        "home_score": g.home,
        "away_score": g.away,
        "completed": completed,
        "updated": updated,
        "synced": now,
        "missing": missing,
        "confirmed": True,
    }


class Coverage(Strict):
    fixtures: dict[str, StrictBool | None] | None = None
    standings: StrictBool | None = None
    odds: StrictBool | None = None
    injuries: StrictBool | None = None


class Season(Strict):
    year: int = Field(ge=1850, le=2200)
    current: bool
    start: str | None = None
    end: str | None = None
    coverage: Coverage | None = None


class Competition(Team):
    type: str


class Country(Strict):
    name: str


class Entry(Strict):
    league: Competition
    country: Country
    seasons: list[Season]


def catalog(raw, now):
    entry = Entry.model_validate(raw)
    for s in entry.seasons:
        c = s.coverage or Coverage()
        f = c.fixtures or {}
        for d in (s.start, s.end):
            if d and date.fromisoformat(d).isoformat() != d:
                raise ValueError
        if s.start and s.end and s.end < s.start:
            raise ValueError
        yield {
            "provider": PROVIDER,
            "league": entry.league.id,
            "season": s.year,
            "current": s.current,
            "competition": entry.league.name,
            "country": entry.country.name,
            "kind": entry.league.type,
            "start": s.start,
            "end": s.end,
            "synced": now,
            "capabilities": {
                "standings": c.standings,
                "lineups": f.get("lineups"),
                "odds": c.odds,
                "injuries": c.injuries,
                "match_statistics": f.get("statistics_fixtures"),
                "team_statistics": None,
                "expected_goals": None,
                "fixtures": None,
                "historical_results": None,
                "live_scores": None,
            },
        }


class Envelope(Strict):
    errors: dict | list
    results: int = Field(ge=0)
    response: list[dict]
    paging: dict[str, int] | None = None


def request(settings, path, params, transport, reserve, limits):
    records = []
    with httpx.Client(
        base_url="https://v3.football.api-sports.io",
        headers={"x-apisports-key": settings.key},
        timeout=10,
        transport=transport,
        trust_env=False,
        follow_redirects=False,
    ) as client:
        total = None
        for page in range(1, 11):
            reserve()
            try:
                r = client.get(
                    path, params=params if page == 1 else {**params, "page": page}
                )
            except httpx.HTTPError:
                raise Failure("network_error") from None
            limits(r.headers)
            if r.status_code in (401, 403):
                raise Failure("authentication", 3600)
            if r.status_code == 429:
                retry = r.headers.get("retry-after", "")
                raise Failure(
                    "rate_limit", min(int(retry), 86400) if retry.isdigit() else 120
                )
            if r.status_code != 200:
                raise Failure("provider_error")
            body = r.json()
            if not isinstance(body, dict):
                raise TypeError
            if settings.key in str(body.get("response")):
                raise Failure("invalid_response")
            if body.get("errors"):
                kinds = str(body["errors"]).lower()
                if "rate" in kinds or "limit" in kinds or "quota" in kinds:
                    raise Failure("rate_limit", 300)
                if "token" in kinds or "key" in kinds or "access" in kinds:
                    raise Failure("authentication", 3600)
                raise Failure("access_or_parameters", 1800)
            # Team statistics count fields of a single object, unlike the list endpoints.
            if path == "/teams/statistics" and isinstance(body.get("response"), dict):
                if body.get("results") != len(body["response"]):
                    raise ValueError
                return [body["response"]] if body["response"] else []
            envelope = Envelope.model_validate(body)
            paging = envelope.paging or {"current": 1, "total": 1}
            if (
                envelope.results != len(envelope.response)
                or paging.get("current") != page
                or not 1 <= paging["total"] <= 10
                or total is not None
                and total != paging["total"]
            ):
                raise ValueError
            total = paging["total"]
            records.extend(envelope.response)
            if page == total:
                return records
    raise ValueError
