"""Conditional Engine A. No team-to-xG estimate and no hidden target API."""

import json
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

from lab.score import markets, matrix

from .compare import compare, divergence

ROOT = Path(__file__).resolve().parents[2]
EVIDENCE = ROOT / "research/evidence"
BANDS = {"Aman": (0.72, 0.90), "Seimbang": (0.60, 0.72), "Berani": (0.50, 0.60)}
CANDIDATES = {
    "Independent": {},
    "DC -0.05": {"rho": -0.05},
    "DC +0.05": {"rho": 0.05},
    "Shared 0.10": {"shared": 0.1},
    "NB 10": {"size": 10, "n": 110},
}


def guest(mode):
    if mode not in BANDS:
        raise ValueError("Unknown mode")
    return {
        "active": mode,
        "locked_card_mode": "Seimbang",
        "bands": BANDS,
        "forecast": None,
    }


def fixtures():
    raw = json.loads((ROOT / "data/raw/popular-20261218.json").read_text())
    for i, m in enumerate(raw["matches"], 1):
        kickoff = datetime.fromisoformat(m["kickoff"]).astimezone(
            ZoneInfo("Asia/Jakarta")
        )
        yield {
            "observation_id": f"FIX-{i:03}",
            "observed_at": raw["observed_at"],
            "target_url": "https://taqtiq.dev/",
            "competition": m["league"],
            "home_team": m["home"],
            "away_team": m["away"],
            "match_date": str(kickoff.date()),
            "input_fields": {
                "venue": m["venue"],
                "kickoff": kickoff.isoformat(),
                "kickoff_tbd": m["kickoffTbd"],
            },
            "output_fields": {},
            "interaction_context": {"kind": "fixture_only", "access": "guest"},
            "evidence_ids": ["E02", "E03"],
            "notes": "No observed prediction",
            "confidence": 98,
        }


def sample():
    return json.loads((EVIDENCE / "output_samples/card-01.json").read_text())


def conditional(h, a, config):
    full = markets(matrix(h, a, **config))
    return {
        "probabilities": full,
        "model_odds": {k: 1 / p for k, p in full.items() if p > 0},
    }


def experiment():
    obs = sample()["output_fields"]
    xg = obs["xg"]
    p = obs["probabilities"]
    out = {}
    buckets = ["total_0", "total_1", "total_2", "total_3", "total_4plus"]
    for name, config in CANDIDATES.items():
        result = conditional(xg["home"], xg["away"], config)
        q = result["probabilities"]
        out[name] = {
            "metrics": compare(p, q),
            "odds": compare(obs["model_odds"], result["model_odds"], False),
            "totals": divergence(*[[v[k] for k in buckets] for v in (p, q)]),
            "estimate": {k: q[k] for k in p},
        }
    return out


if __name__ == "__main__":
    (ROOT / "data/observations/fixtures.json").write_text(
        json.dumps(list(fixtures()), indent=2, ensure_ascii=False)
    )
    output = experiment()
    (ROOT / "research/experiments/comparisons/demo.json").write_text(
        json.dumps(output, indent=2)
    )
    for key, r in output.items():
        m = r["metrics"]
        print(
            key,
            m["n"],
            m["within_display"],
            m["mae_pp"],
            100 * m["maximum"],
            r["totals"],
        )
    print(output["Independent"]["metrics"]["residuals"])
