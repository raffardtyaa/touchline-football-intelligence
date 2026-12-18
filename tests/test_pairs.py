"""Fixtures here test calculations only, never observations about a product."""

import pytest

from lab.behavior.audit import audit


def example():
    shared = {
        "match_id": "artificial",
        "home_team": "H",
        "away_team": "A",
        "competition": "unit_test",
        "market_period": "FT",
        "kickoff": "2001-06-01T17:00:00Z",
        "as_of": "2001-06-01T10:00:00Z",
    }
    return {
        "observation": shared
        | {
            "kind": "public_forecast",
            "evidence_ids": ["UNIT"],
            "observed_at": "2001-06-01T11:00:00Z",
            "probabilities": {"home": 0.455, "draw": 0.22},
            "score_distribution": {"0:0": 0.1, "other": 0.9},
        },
        "estimate": shared
        | {
            "version": "unit-v1",
            "probabilities": {"home": 0.4551},
            "score_distribution": {"other": 0.7, "0:0": 0.3},
        },
    }


def test_offline_audit():
    a = example()
    b = example()
    for row in b.values():
        row["match_id"] = "artificial2"
    b["estimate"]["probabilities"]["home"] = 0.4
    report = audit([a, b])
    assert report["pairs"][0]["fields"]["probabilities"]["missing"] == ["draw"]
    assert report["pairs"][0]["distributions"]["score_distribution"][
        "tv"
    ] == pytest.approx(0.2)
    assert report["pairs"][0]["beyond_rounding"] == []
    assert report["pairs"][1]["beyond_rounding"] == ["probabilities.home"]
    assert report["by_field"]["probabilities.home"]["mae"] == pytest.approx(0.02755)
    assert audit([])["n"] == 0
    with pytest.raises(ValueError, match="Duplicate"):
        audit([a, a])
    b["estimate"]["version"] = "changed"
    with pytest.raises(ValueError, match="Mixed"):
        audit([a, b])
    b["estimate"]["score_distribution"] = {"0:0": 1.0}
    with pytest.raises(ValueError, match="support"):
        audit([b])
