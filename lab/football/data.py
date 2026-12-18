"""Read versioned OpenFootball results. Keep outcomes out of fixture objects."""

import hashlib
import json
import unicodedata
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

ROOT = Path(__file__).resolve().parents[2]
ARCHIVE = ROOT / "data/historical"
ZONES = {"en.1": "Europe/London", "de.1": "Europe/Berlin"}
ALIASES = {
    "Bayern Munich": "FC Bayern München",
    "Manchester United": "Manchester United FC",
}
VERSION = "results-v1.0"
RUN = ROOT / "research/experiments" / VERSION


def team(raw: str) -> str:
    label = " ".join(unicodedata.normalize("NFC", raw).split())
    if not label:
        raise ValueError("Missing club")
    return ALIASES.get(label, label)


@dataclass(frozen=True)
class Fixture:
    league: str
    season: str
    home: str
    away: str
    kickoff: datetime

    @property
    def id(self):
        # Each pairing occurs once per league season. A schedule revision retains its ID.
        key = f"{self.league}|{self.season}|{self.home}|{self.away}"
        return hashlib.sha256(key.encode()).hexdigest()[:16]

    @property
    def cutoff(self):
        return self.kickoff - timedelta(hours=24)


@dataclass(frozen=True)
class Result:
    fixture: Fixture
    goals: tuple[int, int]

    @property
    def available(self):
        return self.fixture.kickoff + timedelta(hours=48)

    @property
    def outcome(self):
        h, a = self.goals
        return 0 if h > a else 1 if h == a else 2


def parse(row: dict, league: str, season: str) -> Result:
    if row.get("status") not in (None, "finished"):
        raise ValueError("Nonstandard result")
    if not row.get("time"):
        raise ValueError("No local kickoff time")
    local = datetime.strptime(row["date"] + " " + row["time"], "%Y-%m-%d %H:%M")
    kickoff = local.replace(tzinfo=ZoneInfo(ZONES[league])).astimezone(UTC)
    year = int(season[:4])
    if not (year, 7) <= (local.year, local.month) < (year + 1, 7):
        raise ValueError("Out of season")
    f = Fixture(league, season, team(row["team1"]), team(row["team2"]), kickoff)
    if f.home == f.away:
        raise ValueError("Same team")
    goals = row.get("score", {}).get("ft")
    if (
        not isinstance(goals, list)
        or len(goals) != 2
        or any(type(v) is not int or v < 0 for v in goals)
    ):
        raise ValueError("Missing or invalid full-time score")
    return Result(f, tuple(goals))


def load(folder: Path = ARCHIVE):
    files, excluded, seen, results = {}, [], set(), []
    for path in sorted(folder.glob("*.json")):
        raw = path.read_bytes()
        meta = json.loads(path.with_suffix(".meta").read_text())
        if hashlib.sha256(raw).hexdigest() != meta["sha256"]:
            raise ValueError(f"Archive changed: {path}")
        label = meta["season"] + "-" + meta["league"]
        if label != path.stem:
            raise ValueError("Wrong source identity")
        files[label] = meta["sha256"]
        for row in json.loads(raw)["matches"]:
            if row.get("status") in ("awarded", "postponed", "abandoned", "cancelled"):
                excluded.append(
                    {k: row[k] for k in ["date", "team1", "team2", "status"]}
                    | {"source": label}
                )
                continue
            r = parse(row, meta["league"], meta["season"])
            if r.fixture.id in seen:
                raise ValueError("Duplicate fixture")
            seen.add(r.fixture.id)
            results.append(r)
    return sorted(results, key=lambda r: (r.fixture.kickoff, r.fixture.id)), {
        "sources": files,
        "excluded": excluded,
    }


def prior(results: list[Result], f: Fixture, days: int = 730) -> list[Result]:
    start = f.cutoff - timedelta(days=days)
    return [
        r
        for r in results
        if r.fixture.league == f.league
        and r.fixture.kickoff >= start
        and r.available < f.cutoff
    ]
