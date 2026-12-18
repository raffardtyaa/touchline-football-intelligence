"""Compare authorized public records offline. A record may not enter twice."""

import argparse
import json
from pathlib import Path

from .compare import aligned, compare, divergence, instant


def audit(pairs):
    results = []
    seen = set()
    versions = set()
    grouped = {}
    for pair in pairs:
        obs, model = pair["observation"], pair["estimate"]
        values = aligned(obs, model)
        identity = (obs["match_id"], instant(obs["as_of"]), obs["market_period"])
        if identity in seen:
            raise ValueError("Duplicate observation")
        seen.add(identity)
        versions.add(model["version"])
        if len(versions) > 1:
            raise ValueError("Mixed model versions")
        issues = []
        for domain, summary in values.items():
            for key, residual in summary.get("residuals", {}).items():
                targets, predictions = grouped.setdefault((domain, key), ({}, {}))
                targets[len(results)] = obs[domain][key]
                predictions[len(results)] = model[domain][key]
                tolerance = 0.0005 if domain == "probabilities" else 0.005
                if abs(residual) > tolerance + 1e-12:
                    issues.append(f"{domain}.{key}")
            summary["missing"] = sorted(
                obs.get(domain, {}).keys() - model.get(domain, {}).keys()
            )
        distributions = {}
        for kind in ["score_distribution", "outcome_distribution"]:
            if kind in obs and kind in model:
                x, y = obs[kind], model[kind]
                if x.keys() != y.keys():
                    raise ValueError("Different distribution support")
                distributions[kind] = divergence(
                    [x[k] for k in sorted(x)], [y[k] for k in sorted(x)]
                )
        if not distributions and not any(m["n"] for m in values.values()):
            raise ValueError("No common measurements")
        results.append(
            {
                "match_id": obs["match_id"],
                "as_of": obs["as_of"],
                "evidence": obs["evidence_ids"],
                "fields": values,
                "distributions": distributions,
                "beyond_rounding": issues,
            }
        )
    return {
        "n": len(results),
        "unique_matches": len({k[0] for k in seen}),
        "version": next(iter(versions), None),
        "by_field": {
            f"{domain}.{key}": compare(x, y, domain == "probabilities")
            for (domain, key), (x, y) in grouped.items()
        },
        "pairs": results,
    }


def main():
    p = argparse.ArgumentParser()
    p.add_argument("pairs", type=Path)
    p.add_argument("report", type=Path)
    args = p.parse_args()
    result = audit(json.loads(args.pairs.read_text()))
    with args.report.open("x") as stream:
        json.dump(result, stream, allow_nan=False, indent=2)


if __name__ == "__main__":
    main()
