"""Lagged features. The prediction interface accepts no target score."""

from collections import defaultdict
from dataclasses import dataclass
from math import exp

from .data import Fixture, Result


@dataclass(frozen=True)
class Features:
    fixture: Fixture
    n: int
    latest: str
    base: tuple[float, float]
    freq: tuple[float, float, float]
    strength: tuple[float, float, float, float]
    games: tuple[int, int]
    elo_gap: float

    def design(self):
        h_for, h_against, a_for, a_against = self.strength
        return [
            [1, self.base[0], h_for, a_against, self.elo_gap],
            [0, self.base[1], a_for, h_against, -self.elo_gap],
        ]


def build(f: Fixture, history: list[Result]) -> Features:
    if not history or any(
        r.available >= f.cutoff or r.fixture.league != f.league for r in history
    ):
        raise ValueError("Ineligible history")
    history = sorted(history, key=lambda r: (r.fixture.kickoff, r.fixture.id))
    home, away = f.home, f.away
    counts = [1, 1, 1]
    totals = [0, 0]
    rating = defaultdict(float)
    club = {team: [0.0, 0.0, 0.0, 0.0, 0.0, 0] for team in (home, away)}
    for r in history:
        h, a = r.fixture.home, r.fixture.away
        x, y = r.goals
        counts[r.outcome] += 1
        totals[0] += x
        totals[1] += y
        expected = 1 / (1 + 10 ** ((rating[a] - rating[h] - 55) / 400))
        delta = 20 * ((1, 0.5, 0)[r.outcome] - expected)
        rating[h] += delta
        rating[a] -= delta
    n = len(history)
    mu = tuple(t / n for t in totals)
    if min(mu) <= 0:
        raise ValueError("League means not estimable")
    for r in history:
        x, y = r.goals
        for team, gf, ga, loc in [(r.fixture.home, x, y, 0), (r.fixture.away, y, x, 1)]:
            if team not in club:
                continue
            w = exp(
                -0.69314718056
                * (f.cutoff - r.fixture.kickoff).total_seconds()
                / (86400 * 180)
            )
            s = club[team]
            s[0] += w * gf
            s[1] += w * mu[loc]
            s[2] += w * ga
            s[3] += w * mu[1 - loc]
            s[4] += w
            s[5] += 1

    def ratios(t):
        gf, ef, ga, ea, _, _ = club[t]
        # Twelve prior goals per component shrink small samples toward the league mean.
        return (gf + 12) / (ef + 12), (ga + 12) / (ea + 12)

    return Features(
        f,
        n,
        history[-1].available.isoformat(),
        mu,
        tuple(c / (n + 3) for c in counts),
        (*ratios(home), *ratios(away)),
        (club[home][5], club[away][5]),
        (rating[home] - rating[away]) / 400,
    )
