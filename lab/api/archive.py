"""Read-only joining of forecast and outcome, always in separate fields."""

import json

from lab.football.backtest import read_rows
from lab.football.data import RUN, load, prior
from lab.football.models import distribution
from lab.score import markets


class Archive:
    def __init__(self):
        self.report = json.loads((RUN / "summary.json").read_text())
        self.selected = self.report["selected"]
        self.history, audit = load()
        if audit != self.report["archive"]:
            raise ValueError("Result archive drift")
        self.outcomes = {r.fixture.id: r for r in self.history}
        self.rows = {row["id"]: row for row in read_rows()}
        self.index = []
        for row in self.rows.values():
            key = row["id"]
            r = self.outcomes[key]
            if (r.fixture.home, r.fixture.away, r.fixture.kickoff.isoformat()) != (
                row["home"],
                row["away"],
                row["kickoff"],
            ):
                raise ValueError("Fixture mismatch")
            item = {
                k: row[k]
                for k in [
                    "id",
                    "league",
                    "home",
                    "away",
                    "season",
                    "kickoff",
                    "as_of",
                    "version",
                ]
            }
            item.update(actual=r.goals, p=row["forecasts"][self.selected]["p"])
            self.index.append(item)
        self.index.reverse()

    def analyze(self, key, model):
        row = self.rows[key]
        prediction = row["forecasts"][model]
        m = distribution(model, prediction["xg"])
        prob = markets(m)
        small = m[:7, :7]
        f = self.outcomes[key].fixture
        past = prior(self.history, f)
        teams = []
        for team in [f.home, f.away]:
            games = []
            for result in past:
                if team not in [result.fixture.home, result.fixture.away]:
                    continue
                home = team == result.fixture.home
                gf, ga = result.goals if home else result.goals[::-1]
                games.append(
                    (home, gf, ga, "W" if gf > ga else "L" if gf < ga else "D")
                )

            def split(items):
                return {
                    "played": len(items),
                    "gf": sum(x[1] for x in items),
                    "ga": sum(x[2] for x in items),
                }

            teams.append(
                {
                    "name": team,
                    "form": [x[3] for x in games[-5:]],
                    "home": split([x for x in games if x[0]]),
                    "away": split([x for x in games if not x[0]]),
                }
            )
        return {
            "schema_version": "1.0",
            "snapshot": row,
            "model": model,
            "teams": teams,
            "markets": {k: v for k, v in prob.items() if not k.startswith("score_")},
            "matrix": small.tolist(),
            "outside": max(0, 1 - float(small.sum())),
            "actual": self.outcomes[key].goals,
        }
