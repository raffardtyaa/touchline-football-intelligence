"""Independent forecast scoring, including paired calendar-month bootstrap."""

import math

import numpy as np

from .models import distribution


def score(pred: dict, goals: tuple[int, int], name: str):
    h, a = goals
    outcome = 0 if h > a else 1 if h == a else 2
    p = np.asarray(pred["p"])
    if (
        p.shape != (3,)
        or not np.all(np.isfinite(p))
        or min(p) < 0
        or abs(sum(p) - 1) > 1e-10
    ):
        raise ValueError("1X2 distribution invalid")
    diff = p - np.eye(3)[outcome]
    result = {
        "log_loss": -math.log(max(p[outcome], 1e-15)),
        "brier": float(diff @ diff),
        "rps": float(np.mean(np.cumsum(diff)[:2] ** 2)),
        "accuracy": float(np.argmax(p) == outcome),
    }
    if "xg" not in pred:
        return result
    b = int(min(goals) > 0)
    q = pred["btts"]
    if not 0 <= q <= 1:
        raise ValueError("BTTS probability invalid")
    rates = pred["xg"]
    m = distribution(name, rates)
    # Total goals are ordinal. Collapse the tail only beyond the computed support.
    totals = np.bincount(np.indices(m.shape).sum(axis=0).ravel(), weights=m.ravel())
    result.update(
        btts_log_loss=-math.log(max(q if b else 1 - q, 1e-15)),
        btts_brier=(q - b) ** 2,
        goal_mae=sum(abs(y - mu) for y, mu in zip(goals, rates)) / 2,
        poisson_deviance=sum(
            mu - y + (y * math.log(y / mu) if y else 0) for y, mu in zip(goals, rates)
        ),
        score_log_loss=-math.log(max(float(m[h, a]), 1e-15)),
        total_rps=float(
            np.sum((np.cumsum(totals) - (np.arange(len(totals)) >= h + a)) ** 2)
        ),
    )
    return result


def bins(probability, actual):
    out = []
    x, y = np.array(probability), np.array(actual)
    groups = np.minimum((x * 10).astype(int), 9)
    for k in range(10):
        keep = groups == k
        n = int(keep.sum())
        if n:
            rate = float(y[keep].mean())
            z = 1.959964
            center = (rate + z * z / (2 * n)) / (1 + z * z / n)
            width = (
                z
                * math.sqrt(rate * (1 - rate) / n + z * z / (4 * n * n))
                / (1 + z * z / n)
            )
            out.append(
                {
                    "lower": k / 10,
                    "n": n,
                    "predicted": float(x[keep].mean()),
                    "observed": rate,
                    "wilson95": [max(0.0, center - width), min(1.0, center + width)],
                }
            )
    return out


def interval(values, months):
    _, idx = np.unique(months, return_inverse=True)
    total = np.bincount(idx, weights=values)
    count = np.bincount(idx)
    draws = np.random.default_rng(1701).integers(len(count), size=(3000, len(count)))
    means = total[draws].sum(1) / count[draws].sum(1)
    return np.quantile(means, [0.025, 0.975]).tolist()


def evaluate(rows, labels, selected=None):
    months = [row["kickoff"][:7] for row in rows]
    actual = [labels[row["id"]] for row in rows]
    outcomes = np.array([0 if h > a else 1 if h == a else 2 for h, a in actual])
    metrics = {}
    losses = {}
    for name in rows[0]["forecasts"]:
        preds = [row["forecasts"][name] for row in rows]
        scores = [score(p, y, name) for p, y in zip(preds, actual, strict=True)]
        stats = {k: float(np.mean([s[k] for s in scores])) for k in scores[0]}
        losses[name] = np.array([s["log_loss"] for s in scores])
        stats["log_loss_ci"] = interval(losses[name], months)
        cal = {
            key: bins([p["p"][i] for p in preds], outcomes == i)
            for i, key in enumerate(["home", "draw", "away"])
        }
        if "xg" in preds[0]:
            cal["btts"] = bins([p["btts"] for p in preds], [min(y) > 0 for y in actual])
            for k in (1, 2, 3):
                from scipy.special import pdtr

                # Standard DC only changes total bins 0, 1, 2. Use joint grid for the CDF.
                def cdf(p, name=name, k=k):
                    if name != "Dixon-Coles":
                        return float(pdtr(k, sum(p["xg"])))
                    m = distribution(name, p["xg"])
                    return float(m[np.indices(m.shape).sum(axis=0) <= k].sum())

                cal["total_le_" + str(k)] = bins(
                    [cdf(p) for p in preds], [sum(y) <= k for y in actual]
                )
        stats["calibration"] = cal
        metrics[name] = stats
    result = {"n": len(rows), "months": len(set(months)), "models": metrics}
    if selected:
        dif = losses[selected] - losses["Venue"]
        result["selected_minus_venue"] = {
            "mean": float(dif.mean()),
            "ci": interval(dif, months),
        }
    return result
