"""Render the published tables from frozen numbers, without fitting."""

import json

from .backtest import store
from .data import ROOT, RUN


def generate():
    summary = json.loads((RUN / "summary.json").read_text())
    cohort = summary["cohorts"]["overall"]
    model = summary["selected"]
    result = cohort["models"][model]
    lines = [
        "# Walk-forward results · Engine B",
        "",
        "E13–E15 · Independent results, version results-v1.0. Lower loss is better. The 2022–23 validation winner is **"
        + model
        + "**. No reselection on the test set. Intervals resample calendar months, using 3,000 draws. Small group intervals are descriptive.",
        "",
        "| Candidate | Validation loss | Test loss | Brier | Accuracy | BTTS loss | Goal MAE |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ]
    for name, m in sorted(
        cohort["models"].items(),
        key=lambda x: summary["validation"]["models"][x[0]]["log_loss"],
    ):
        v = summary["validation"]["models"][name]
        tail = " | ".join(
            f"{m[k]:.4f}" if k in m else "—" for k in ["btts_log_loss", "goal_mae"]
        )
        lines.append(
            f"| {name} | {v['log_loss']:.4f} | {m['log_loss']:.4f} | {m['brier']:.4f} | {m['accuracy']:.1%} | {tail} |"
        )
    lines += [
        "",
        "## Validation winner by test group",
        "",
        "| Group | Matches | Log loss | 95% interval | Brier | Top class | BTTS Brier | Team goal MAE |",
        "|---|---:|---:|---|---:|---:|---:|---:|",
    ]
    for group, c in summary["cohorts"].items():
        m = c["models"][model]
        lo, hi = m["log_loss_ci"]
        lines.append(
            f"| {group} | {c['n']} | {m['log_loss']:.4f} | {lo:.4f}–{hi:.4f} | {m['brier']:.4f} | {m['accuracy']:.1%} | {m['btts_brier']:.4f} | {m['goal_mae']:.4f} |"
        )
    lines += [
        "",
        "en.1 is the English Premier League. de.1 is the German Bundesliga. A dash indicates the model only produces 1X2. Goal errors compare conditional means with actual team goals. No shot-level xG was used.",
        "",
        "## Calibration",
        "",
        "![Calibration for four outcomes](experiments/results-v1.0/reliability.svg)",
        "",
        "Vertical bars are 95% Wilson intervals for observed rates. The diagonal represents perfect calibration. The smallest groups are especially uncertain.",
    ]
    svg = [
        '<svg xmlns="http://www.w3.org/2000/svg" width="960" height="325" viewBox="0 0 960 325" role="img" aria-label="Holdout reliability diagrams for home, draw, away and both teams scoring"><rect width="100%" height="100%" fill="white"/><g font-family="sans-serif" fill="#142743">'
    ]
    for i, key in enumerate(["home", "draw", "away", "btts"]):
        bins = result["calibration"][key]
        ece = (
            sum(z["n"] * abs(z["observed"] - z["predicted"]) for z in bins)
            / cohort["n"]
        )
        title = ["Home win", "Draw", "Away win", "Both score"][i]
        lines += [
            "",
            f"### {title} · weighted absolute calibration gap {100 * ece:.2f} pp",
            "",
            "| Forecast range | n | Mean forecast | Observed | Wilson 95% |",
            "|---|---:|---:|---:|---:|",
        ]
        svg.append(
            f'<g transform="translate({i * 238 + 35} 58)"><text y="-21" font-size="16" font-weight="bold">{title}</text>'
        )
        for x in [0, 90, 180]:
            svg.append(
                f'<path d="M0 {x}h180 M{x} 0v180" stroke="#dce4ea"/><text x="{x}" y="201" font-size="11" text-anchor="middle">{x / 180:.0%}</text><text y="{x + 4}" x="-5" font-size="10" text-anchor="end">{1 - x / 180:.0%}</text>'
            )
        svg.append('<path d="M0 180L180 0" stroke="#8999ac" stroke-dasharray="5 4"/>')
        for z in bins:
            lo, hi = z["wilson95"]
            lines.append(
                f"| {z['lower']:.0%}–{z['lower'] + 0.1:.0%} | {z['n']} | {z['predicted']:.1%} | {z['observed']:.1%} | {lo:.1%}–{hi:.1%} |"
            )
            x = 180 * z["predicted"]
            svg.append(
                f'<path d="M{x} {180 * (1 - hi)}V{180 * (1 - lo)}" stroke="#77b0ad" stroke-width="2"/><circle cx="{x}" cy="{180 * (1 - z["observed"])}" r="3.5" fill="#03645e"/>'
            )
        svg.append("</g>")
    svg.append(
        '<text x="480" y="298" font-size="14" text-anchor="middle">Forecast probability (horizontal) · Observed frequency (vertical) · 1,371 test matches</text></g></svg>'
    )
    store(RUN / "reliability.svg", "".join(svg).encode())
    store(ROOT / "research/backtest.md", ("\n".join(lines) + "\n").encode())


if __name__ == "__main__":
    generate()
