"""Independent models for results only. No demonstration data enters this module."""

from math import exp

import numpy as np
from sklearn.ensemble import HistGradientBoostingRegressor
from sklearn.linear_model import PoissonRegressor

from lab.score import matrix

from .features import Features


def fit(examples, cutoff):
    if not examples or any(
        r.available >= cutoff or feat.fixture != r.fixture for feat, r in examples
    ):
        raise ValueError("Training data unavailable at cutoff")
    x = np.array([row for feat, _ in examples for row in feat.design()])
    y = np.array([g for _, r in examples for g in r.goals])
    models = {
        "Regression": PoissonRegressor(alpha=0.025, max_iter=300),
        "Boosting": HistGradientBoostingRegressor(
            loss="poisson",
            max_iter=45,
            learning_rate=0.05,
            max_leaf_nodes=7,
            min_samples_leaf=40,
            l2_regularization=2,
            early_stopping=False,
            random_state=17,
        ),
    }
    return {name: m.fit(x, y) for name, m in models.items()}


def predict_rates(features: Features, learned: dict):
    h, a = features.base
    attack_h, weak_h, attack_a, weak_a = features.strength
    rates = (h * attack_h * weak_a, a * attack_a * weak_h)
    elo = exp(0.55 * features.elo_gap)
    candidates = {
        "Neutral": ((h + a) / 2,) * 2,
        "Venue": (h, a),
        "Poisson": rates,
        "Dixon-Coles": rates,
        "Elo": (h * elo, a / elo),
    }
    for key, m in learned.items():
        candidates[key] = tuple(float(v) for v in m.predict(features.design()))
    return candidates


def distribution(model: str, rates):
    return matrix(*rates, rho=-0.05 if model == "Dixon-Coles" else 0)


def forecast(features: Features, learned: dict):
    predictions = {"Frequency": {"p": features.freq}}
    for model, rates in predict_rates(features, learned).items():
        joint = distribution(model, rates)
        p = (
            float(np.tril(joint, -1).sum()),
            float(np.trace(joint)),
            float(np.triu(joint, 1).sum()),
        )
        predictions[model] = {"xg": rates, "p": p, "btts": float(joint[1:, 1:].sum())}
    return predictions
