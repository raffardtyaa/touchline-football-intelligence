import json
import math

import numpy as np
import pytest

from lab.behavior.compare import aligned, compare, divergence
from lab.behavior.replay import BANDS, ROOT, experiment, fixtures, guest, sample
from lab.score import markets, matrix, pmf


@pytest.mark.parametrize("h,a", [(0.0, 0.0), (0.0, 2.0), (1.3, 0.8), (10.0, 10.0)])
def test_mass_and_analytic_events(h, a):
    m = matrix(h, a)
    assert m.sum() == pytest.approx(1)
    assert m[0, 0] == pytest.approx(math.exp(-h - a))
    assert pmf(h)[2] == pytest.approx(math.exp(-h) * h * h / 2)
    p = markets(m)
    assert p["home"] + p["away"] + p["draw"] == pytest.approx(1)
    assert p["home"] == pytest.approx(np.tril(m, -1).sum())
    assert p["btts_yes"] == pytest.approx((1 - math.exp(-a)) * (1 - math.exp(-h)))
    assert p["over25"] == pytest.approx(
        1 - math.exp(-h - a) * (1 + h + a + (h + a) ** 2 / 2)
    )
    for k in range(4):
        assert p[f"under{k}5"] + p[f"over{k}5"] == pytest.approx(1)


def test_limits():
    for h in (-1, float("nan"), 11):
        with pytest.raises(ValueError):
            matrix(h, 1)
    with pytest.raises(ValueError):
        matrix(3, 2, rho=0.3)
    with pytest.raises(ValueError):
        matrix(2, 1, shared=1.01)
    with pytest.raises(ValueError):
        matrix(2, 1, n=4)


def test_controls():
    cases = [
        json.loads(
            (ROOT / f"research/experiments/output_cases/compare{i}.json").read_text()
        )
        for i in range(4)
    ]
    assert list(fixtures()) == json.loads(
        (ROOT / "data/observations/fixtures.json").read_text()
    )
    for row, obs in zip(cases[0]["table"], fixtures(), strict=True):
        assert (
            obs["home_team"] in row
            and obs["away_team"] in row
            and not obs["output_fields"]
        )
    for r in cases:
        state = guest(r["click"] or "Seimbang")
        assert r["table"] == cases[0]["table"]
        assert state["active"] in r["active"][0]
        assert all(
            label.endswith(state["locked_card_mode"].upper()) for label in r["cards"]
        )


def test_card():
    obs = sample()["output_fields"]
    p = obs["probabilities"]
    assert sum(p["total_" + v] for v in ["0", "1", "2", "3", "4plus"]) == pytest.approx(
        1
    )
    assert p["home"] == pytest.approx(p["home_under25"] + p["home_over25"])
    for mode, keys in obs["modes"].items():
        lo, hi = BANDS[mode]
        assert all(lo <= p[k] <= hi for k in keys)
        assert all(round(1 / p[k], 2) == obs["model_odds"][k] for k in keys)
    result = experiment()["Independent"]
    assert result["metrics"]["within_display"] == result["metrics"]["n"] == 21
    assert result["odds"]["maximum"] < 0.005
    assert (
        result
        == json.loads(
            (ROOT / "research/experiments/comparisons/demo.json").read_text()
        )["Independent"]
    )


def test_nonidentifiability():
    # A checkerboard transfer in the upper home-win tail keeps even the marginal means.
    m = matrix(3.1, 1)
    perturbed = m.copy()
    perturbed[5:7, 1:3] += np.array([[1, -1], [-1, 1]]) * 0.001
    assert perturbed.min() >= 0 and not np.array_equal(m, perturbed)
    np.testing.assert_allclose(perturbed.sum(0), m.sum(0))
    np.testing.assert_allclose(perturbed.sum(1), m.sum(1))
    for k in sample()["output_fields"]["probabilities"]:
        assert markets(perturbed)[k] == pytest.approx(markets(m)[k])


def test_future_pairs():
    a = {
        "kind": "public_forecast",
        "match_id": "fiction",
        "home_team": "A",
        "away_team": "B",
        "competition": "X",
        "market_period": "FT",
        "evidence_ids": ["test"],
        "version": "v1",
        "observed_at": "2020-01-01T09:00:00Z",
        "kickoff": "2020-01-01T12:00:00Z",
        "as_of": "2020-01-01T08:00:00Z",
        "probabilities": {"home": 0.6},
    }
    assert aligned(a, a)["probabilities"]["mae"] == 0
    for override in [
        {"match_id": "y"},
        {"as_of": a["kickoff"]},
        {"market_period": "HT"},
    ]:
        with pytest.raises(ValueError):
            aligned(a, a | override)
    with pytest.raises(ValueError):
        aligned(a | {"observed_at": a["kickoff"]}, a)
    with pytest.raises(ValueError):
        aligned(a | {"kind": "marketing_example"}, a)
    assert compare({}, a)["n"] == 0
    assert divergence([1, 0], [0, 1])["js_nats"] == pytest.approx(math.log(2))
    with pytest.raises(ValueError):
        divergence([0.55], [0.56])
