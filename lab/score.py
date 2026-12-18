"""Finite joint distributions. Rows are home scores. Columns are away scores."""

import math

import numpy as np


def pmf(rate: float, n: int = 41, size: float | None = None) -> np.ndarray:
    if not math.isfinite(rate) or not 0 <= rate <= 10 or n < 2:
        raise ValueError("Rate must be in [0,10] and n >= 2")
    if size is not None and (not math.isfinite(size) or size <= 0):
        raise ValueError("Bad dispersion")
    p = np.empty(n)
    p[0] = math.exp(-rate) if size is None else (size / (rate + size)) ** size
    for k in range(1, n):
        p[k] = (
            p[k - 1]
            * rate
            / k
            * (1 if size is None else (k - 1 + size) / (rate + size))
        )
    return p


def matrix(
    h: float,
    a: float,
    *,
    rho: float = 0,
    shared: float = 0,
    size: float | None = None,
    n: int = 41,
) -> np.ndarray:
    if (
        not 0 <= shared <= min(h, a)
        or max(h, a) > 10
        or sum([rho != 0, shared != 0, size is not None]) > 1
    ):
        raise ValueError("Invalid joint model")
    m = np.outer(pmf(h - shared, n, size), pmf(a - shared, n, size))
    if shared:
        base = m.copy()
        m.fill(0)
        for k, p in enumerate(pmf(shared, n)):
            m[k:, k:] += p * base[: n - k, : n - k]
    if rho:
        # Standard Dixon–Coles factors preserve both marginal distributions.
        m[:2, :2] *= np.array([[1 - rho * h * a, 1 + rho * h], [1 + rho * a, 1 - rho]])
    if not np.isfinite(m).all() or m.min() < 0 or abs(1 - m.sum()) > 1e-9:
        raise ValueError("Invalid correction or insufficient grid support")
    return m / m.sum()


def markets(m: np.ndarray) -> dict[str, float]:
    if (
        m.ndim != 2
        or min(m.shape) < 4
        or (m < 0).any()
        or not math.isclose(float(m.sum()), 1, abs_tol=1e-10)
    ):
        raise ValueError("Invalid distribution")
    h, a = np.indices(m.shape)
    t = h + a
    b = (h > 0) & (a > 0)
    masks = {
        "home": h > a,
        "draw": h == a,
        "away": h < a,
        "not_home": h <= a,
        "home_under25": (h > a) & (t <= 2),
        "home_or_draw_over15": (h >= a) & (t >= 2),
        "home_ge2": h >= 2,
        "home_ge3": h >= 3,
        "home_over25": (h > a) & (t >= 3),
        "btts_yes": b,
        "btts_no": ~b,
        "home_minus15": h - a >= 2,
        "over25_btts": (t >= 3) & b,
        "total_4plus": t >= 4,
    }
    for k in range(4):
        masks[f"total_{k}"] = t == k
        masks[f"over{k}5"] = t > k
        masks[f"under{k}5"] = t <= k
    values = {k: float(m[mask].sum()) for k, mask in masks.items()}
    values.update(
        {
            f"score_{i}_{j}": float(m[i, j])
            for i in range(7)
            for j in range(7)
            if i < len(m) and j < m.shape[1]
        }
    )
    return values
