"""Pure, offline differential metrics. Never fill absent target values."""

from datetime import datetime

import numpy as np
from scipy.spatial.distance import jensenshannon


def compare(actual: dict, estimate: dict, probability: bool = True) -> dict:
    keys = sorted(actual.keys() & estimate.keys())
    if not keys:
        return {"n": 0, "status": "no shared fields"}
    x, y = [np.array([d[k] for k in keys], float) for d in (actual, estimate)]
    if (
        not np.isfinite([x, y]).all()
        or min(x.min(), y.min()) < 0
        or (probability and max(x.max(), y.max()) > 1)
    ):
        raise ValueError("Values out of range")
    d = y - x
    result = {
        "n": len(d),
        "mae": float(abs(d).mean()),
        "rmse": float(np.sqrt((d**2).mean())),
        "maximum": float(abs(d).max()),
        "residuals": dict(zip(keys, d.tolist())),
        "missing": sorted(actual.keys() - estimate.keys()),
    }
    if probability:
        result.update(
            mean_signed_pp=float(100 * d.mean()),
            mae_pp=float(100 * abs(d).mean()),
            within_display=int((abs(d) <= 0.0005 + 1e-12).sum()),
        )
    return result


def divergence(x, y):
    x, y = np.array(x, float), np.array(y, float)
    if (
        x.shape != y.shape
        or x.ndim != 1
        or not all(
            np.isfinite(z).all() and z.min() >= 0 and abs(z.sum() - 1) < 1e-9
            for z in [x, y]
        )
    ):
        raise ValueError("Need matching complete distributions")
    return {
        "tv": float(abs(x - y).sum() / 2),
        "js_nats": float(jensenshannon(x, y) ** 2),
    }


def instant(x):
    d = datetime.fromisoformat(x)
    if d.tzinfo is None:
        raise ValueError("Timestamp must include zone")
    return d


def aligned(obs, estimate):
    if (
        obs.get("kind") != "public_forecast"
        or not obs.get("evidence_ids")
        or not estimate.get("version")
    ):
        raise ValueError("Missing source or version, or ineligible observation")
    for k in ("match_id", "home_team", "away_team", "competition", "market_period"):
        if not obs.get(k) or obs[k] != estimate[k]:
            raise ValueError(f"Unaligned {k}")
    for k in ("kickoff", "as_of"):
        if instant(obs[k]) != instant(estimate[k]):
            raise ValueError(f"Unaligned {k}")
    if (
        not instant(obs["as_of"])
        <= instant(obs["observed_at"])
        < instant(obs["kickoff"])
    ):
        raise ValueError("Late observation")
    return {
        k: compare(obs.get(k, {}), estimate.get(k, {}), k == "probabilities")
        for k in ["probabilities", "xg", "model_odds"]
    }
