"""Additional API-Football operations share the original credentials, lease and budget."""

from lab.api.storage import reports
from lab.current.predict import identity
from lab.current.provider import Failure
from lab.current.sync import Sync, put

from .common import check_catalog, check_schedule, context, store_sample
from .prices import name, primary_quotes

EXTRAS = ("standings", "home_stats", "away_stats", "lineups", "injuries", "odds")


def endpoint(m, s, kind):
    if kind not in EXTRAS:
        raise Failure("unknown_endpoint")
    if s["capabilities"].get(kind) is False:
        raise Failure("unavailable")
    query = {"league": m["league"], "season": m["season"]}
    if kind == "standings":
        return "/standings", query
    if kind.endswith("_stats"):
        return "/teams/statistics", {**query, "team": m[kind.split("_")[0] + "_id"]}
    path = "/fixtures/lineups" if kind == "lineups" else "/" + kind
    return path, {"fixture": m["external_id"]}


def count(v):
    if type(v) is not int or v < 0:
        raise ValueError
    return v


def parse_report(m, kind, rows):
    data = []
    for r in rows:
        if kind != "lineups" and (r["league"]["id"], r["league"]["season"]) != (
            m["league"],
            m["season"],
        ):
            raise Failure("competition_mismatch")
        if kind == "standings":
            for group in r["league"]["standings"]:
                for team in group:
                    data.append(
                        {
                            "rank": count(team["rank"]),
                            "team": name(team["team"]["name"]),
                            "id": count(team["team"]["id"]),
                            "points": int(team["points"]),
                            "group": team.get("group"),
                        }
                    )
        else:
            team = count(r["team"]["id"])
            if team not in (m["home_id"], m["away_id"]):
                raise Failure("team_mismatch")
            if kind.endswith("_stats"):
                if team != m[kind.split("_")[0] + "_id"]:
                    raise Failure("team_mismatch")
                f = r["fixtures"]
                data.append(
                    {
                        "team": name(r["team"]["name"]),
                        "id": team,
                        **{
                            k: count(f[k]["total"])
                            for k in ("played", "wins", "draws", "loses")
                        },
                        "scored": count(r["goals"]["for"]["total"]["total"]),
                        "conceded": count(r["goals"]["against"]["total"]["total"]),
                    }
                )
            elif kind == "lineups":
                for player in r["startXI"]:
                    p = player["player"]
                    data.append(
                        {
                            "team": name(r["team"]["name"]),
                            "id": team,
                            "formation": r.get("formation"),
                            "player": name(p["name"]),
                            "position": p.get("pos"),
                        }
                    )
            elif kind == "injuries":
                if r["fixture"]["id"] != m["external_id"]:
                    raise Failure("fixture_mismatch")
                p = r["player"]
                data.append(
                    {
                        "team": name(r["team"]["name"]),
                        "id": team,
                        "player": name(p["name"]),
                        "status": name(p["type"]),
                        "reason": p.get("reason"),
                    }
                )
    if not data:
        raise Failure("no_records")
    return data


class Extras(Sync):
    def endpoint(self, scope):
        kind, key = scope.split(":")
        now = self.clock()
        with self.db.connect() as c:
            m, s = context(c, key)
            check_catalog(c, m, s, now)
            if kind == "odds":
                check_schedule(c, m, now)
            return endpoint(m, s, kind)

    def fetch(self, scope, owner):
        with self.db.connect() as c:
            m, _ = context(c, scope.split(":")[1])
        return identity(m), super().fetch(scope, owner)

    def persist(self, c, scope, raw, now):
        kind, key = scope.split(":")
        m, s = context(c, key)
        check_catalog(c, m, s, now)
        before, rows = raw
        if identity(m) != before:
            raise Failure("fixture_changed")
        if kind == "odds":
            check_schedule(c, m, now)
            if not rows:
                raise Failure("no_records")
            quotes = []
            for r in rows:
                if (
                    r["fixture"]["id"],
                    r["fixture"]["timestamp"],
                    r["league"]["id"],
                    r["league"]["season"],
                ) != (m["external_id"], m["kickoff"], m["league"], m["season"]):
                    raise Failure("fixture_mismatch")
                quotes.extend(primary_quotes(r, now))
            return store_sample(
                c,
                self.source,
                m,
                str(m["external_id"]),
                str(m["league"]),
                quotes,
                now,
                now,
            )
        data = parse_report(m, kind, rows)
        put(
            c,
            reports,
            [
                {
                    "provider": self.source,
                    "fixture": key,
                    "endpoint": kind,
                    "identity": identity(m),
                    "received": now,
                    "data": data,
                }
            ],
            ["provider", "fixture", "endpoint"],
        )
        return len(data)
