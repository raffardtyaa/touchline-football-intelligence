"""Source identity, credential-free cache records and conflict detection."""

import unicodedata
from uuid import uuid4

from sqlalchemy import select

from lab.api.storage import fixtures, jobs, links, samples, seasons
from lab.current.predict import identity
from lab.current.provider import PROVIDER, Failure, day, stamp
from lab.current.sync import put, records

from .prices import signature

SECONDARY = "the-odds-api"
# Candidate crosswalk only. Active authenticated discovery is mandatory even here.
COMPETITIONS = {
    ("England", "Premier League"): "soccer_epl",
    ("Germany", "Bundesliga"): "soccer_germany_bundesliga",
    ("Spain", "La Liga"): "soccer_spain_la_liga",
    ("Italy", "Serie A"): "soccer_italy_serie_a",
    ("France", "Ligue 1"): "soccer_france_ligue_one",
}


def norm(label):
    return " ".join(unicodedata.normalize("NFC", label).casefold().split())


def context(c, key):
    m = next(iter(records(c, fixtures, fixtures.c.id == key)), None)
    if not m:
        raise Failure("unknown_fixture")
    s = next(
        iter(
            records(
                c,
                seasons,
                seasons.c.league == m["league"],
                seasons.c.season == m["season"],
            )
        ),
        None,
    )
    if s and (s["competition"], s["country"]) != (m["competition"], m["country"]):
        s = None
    return m, s


def job(c, provider, scope):
    return next(iter(records(c, jobs, jobs.c.scope == scope, source=provider)), None)


def check_catalog(c, m, s, now):
    catalog = job(c, PROVIDER, "catalog")
    if (
        not s
        or not m["confirmed"]
        or not catalog
        or catalog["result"] != "ok"
        or s["synced"] != catalog["success"]
        or not 0 <= now - s["synced"] < 86700
    ):
        raise Failure("catalog_required")


def check_schedule(c, m, now):

    task = job(c, PROVIDER, str(day(m["kickoff"])))
    if m["status"] != "NS" or now >= m["kickoff"]:
        raise Failure("prematch_only")
    ttl = 3900 if day(now) == day(m["kickoff"]) else 86700
    if not task or task["result"] != "ok" or not 0 <= now - m["synced"] < ttl:
        raise Failure("stale_fixture")


def event_for(c, m, sport, rows, bindings):
    """The Odds API exposes ordered team names, not API-Football IDs."""
    date = str(day(m["kickoff"]))
    season = records(
        c, seasons, seasons.c.league == m["league"], seasons.c.season == m["season"]
    )[0]
    if (
        not season["start"]
        or not season["end"]
        or not season["start"] <= date <= season["end"]
    ):
        raise Failure("season_unverified")
    teams = {}
    for r in records(
        c, fixtures, fixtures.c.league == m["league"], fixtures.c.season == m["season"]
    ):
        if (
            r["id"] != m["id"]
            and r["kickoff"] == m["kickoff"]
            and r["home_id"] == m["home_id"]
            and r["away_id"] == m["away_id"]
        ):
            raise Failure("ambiguous_fixture")
        for side in ("home", "away"):
            teams.setdefault(norm(r[side]), set()).add(r[side + "_id"])
    for label, number in bindings.get(sport, {}).items():
        teams.setdefault(norm(label), set()).add(number)
    matches = []

    for item in rows:
        if item["sport_key"] != sport:
            raise Failure("competition_mismatch")
        if stamp(item["commence_time"]) != m["kickoff"]:
            continue
        if all(
            teams.get(norm(item[side + "_team"])) == {m[side + "_id"]}
            for side in ("home", "away")
        ):
            matches.append(item)
    if len(matches) != 1:
        raise Failure("ambiguous_event" if matches else "no_verified_event")
    return matches[0]


def store_sample(c, provider, m, event, sport, quotes, at, now, archive=False):
    if not isinstance(event, str) or not event.strip() or len(event) > 150:
        raise ValueError
    if not 0 < at <= now or at >= m["kickoff"]:
        raise Failure("outside_market_window")
    if not archive and (m["status"] != "NS" or now >= m["kickoff"]):
        raise Failure("prematch_only")
    if len(set(map(signature, quotes))) != len(quotes):
        raise Failure("duplicate_market")
    ids = identity(m)[1:-1]
    link = {
        "provider": provider,
        "event": event,
        "fixture": m["id"],
        "sport": sport,
        "teams": ids,
        "verified": now,
    }
    put(c, links, [link])
    matches = (
        c.execute(
            select(links).where(
                links.c.provider == provider,
                (links.c.fixture == m["id"]) | (links.c.event == event),
            )
        )
        .mappings()
        .all()
    )
    if len(matches) != 1 or any(
        matches[0][k] != link[k] for k in ("sport", "event", "fixture", "teams")
    ):
        raise Failure("link_conflict")
    result = {
        "id": uuid4().hex,
        "provider": provider,
        "event": event,
        "fixture": m["id"],
        "identity": identity(m),
        "captured": at,
        "received": now,
        "archive": archive,
        "quotes": quotes,
    }
    put(c, samples, [result])
    return len(quotes)


def observations(c, m, provider):
    return [
        r
        for r in records(c, samples, samples.c.fixture == m["id"], source=provider)
        if r["identity"] == identity(m)
    ]
