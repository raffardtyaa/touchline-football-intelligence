"""Chronological, paired evaluation using only locally observed pre-forecast prices."""

import json
from math import log
from statistics import fmean

from sqlalchemy import select

from lab.api.storage import database, fixtures, snapshots
from lab.current.predict import VERSION, identity
from lab.current.provider import PROVIDER

from .common import SECONDARY, observations
from .prices import comparison

WEIGHTS = (0.0, 0.25, 0.5, 0.75, 1.0)
MIN_PAST = 30
MIN_TEST = 10


def consensus(samples, cutoff):
    # Archive snapshots arrive after the fact. A later feed cannot backfill a forecast.
    offers = comparison(samples, cutoff)
    books = [q["fair"] for q in offers if q["market"] == "h2h" and q["fresh"]]
    if not books:
        return None
    return [fmean(col) for col in zip(*books, strict=True)]


def case(m, p, samples):
    if (
        m["status"] != "FT"
        or not m["confirmed"]
        or m["first_final"] is None
        or None in (m["home_score"], m["away_score"])
        or p["identity"] != identity(m)
        or not 0 < p["cutoff"] <= p["created"] < m["kickoff"]
    ):
        return None
    fair = consensus(samples, p["cutoff"])
    if not fair:
        return None
    delta = m["home_score"] - m["away_score"]
    return {
        "id": m["id"],
        "at": p["cutoff"],
        "known": max(
            m["kickoff"],
            m["first_final"],
            m["changed"],
            m["completed"] or 0,
            m["updated"] or 0,
        ),
        "outcome": 0 if delta > 0 else 1 if delta == 0 else 2,
        "model": p["prediction"]["p"],
        "market": fair,
    }


def score(row, w):
    probs = [
        a * (1 - w) + b * w for a, b in zip(row["model"], row["market"], strict=True)
    ]
    y = row["outcome"]
    return -log(max(probs[y], 1e-15)), sum(
        (p - int(i == y)) ** 2 for i, p in enumerate(probs)
    )


def walk_forward(rows):
    """Fit only a research blend weight. Never call or refit the prediction engine."""
    known = sorted(rows, key=lambda x: x["known"])
    idx = 0
    cumulative = {w: 0.0 for w in WEIGHTS}
    losses = {"model": [], "market": [], "blend": []}
    selected = {str(w): 0 for w in WEIGHTS}
    for row in sorted(rows, key=lambda x: x["at"]):
        while idx < len(known) and known[idx]["known"] < row["at"]:
            for w in WEIGHTS:
                cumulative[w] += score(known[idx], w)[0]
            idx += 1
        if idx < MIN_PAST:
            continue
        weight = min(WEIGHTS, key=cumulative.get)
        selected[str(weight)] += 1
        for label, w in (("model", 0.0), ("market", 1.0), ("blend", weight)):
            losses[label].append(score(row, w))
    n = len(losses["blend"])
    result = {
        "pairs": len(rows),
        "scored": n,
        "min_past": MIN_PAST,
        "min_test": MIN_TEST,
        "status": "insufficient_data",
        "metrics": None,
        "blend_minus_model_log_loss": None,
    }
    if n >= MIN_TEST:
        metrics = {
            k: {
                "log_loss": fmean(x for x, _ in values),
                "brier": fmean(y for _, y in values),
            }
            for k, values in losses.items()
        }
        result.update(
            status="evaluated",
            metrics=metrics,
            selected_weights=selected,
            blend_minus_model_log_loss=metrics["blend"]["log_loss"]
            - metrics["model"]["log_loss"],
        )
    return result


def validation(engine):
    cohorts = {p: [] for p in (PROVIDER, SECONDARY)}
    with engine.connect() as c:
        predictions = (
            c.execute(select(snapshots).where(snapshots.c.version == VERSION))
            .mappings()
            .all()
        )
        for p in predictions:
            m = (
                c.execute(select(fixtures).where(fixtures.c.id == p["fixture"]))
                .mappings()
                .first()
            )
            if not m:
                continue
            for provider, rows in cohorts.items():
                item = case(m, p, observations(c, m, provider))
                if item:
                    rows.append(item)
    return {
        "model_version": VERSION,
        "forecasts": len(predictions),
        "sources": {k: walk_forward(v) for k, v in cohorts.items()},
    }


if __name__ == "__main__":
    print(json.dumps(validation(database()), indent=2))
