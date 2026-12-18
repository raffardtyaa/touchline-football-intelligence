"""Full-time, per-bookmaker markets. Only complete sets can be de-vigged."""

import math
from collections import defaultdict
from fractions import Fraction

from lab.current.provider import stamp

OUTCOMES = {
    "h2h": ("home", "draw", "away"),
    "spreads": ("home", "away"),
    "totals": ("over", "under"),
}
MAX_AGE = 900


def decimal(value, fmt="decimal"):
    if isinstance(value, bool):
        raise TypeError
    if fmt == "fractional":
        try:
            d = 1 + float(Fraction(str(value)))
        except ZeroDivisionError:
            raise ValueError("Invalid denominator") from None
    elif fmt == "american":
        x = float(value)
        if not math.isfinite(x) or abs(x) < 100:
            raise ValueError
        d = 1 + (x / 100 if x > 0 else -100 / x)
    elif fmt == "decimal":
        d = float(value)
    else:
        raise ValueError
    if not math.isfinite(d) or d <= 1:
        raise ValueError
    return d


def margin(prices):
    if len(prices) < 2:
        raise ValueError
    raw = [1 / decimal(x) for x in prices]
    total = math.fsum(raw)
    return {"implied": raw, "overround": total - 1, "fair": [x / total for x in raw]}


def name(value):
    if not isinstance(value, str) or not value.strip() or len(value) > 150:
        raise ValueError
    return value.strip()


def line(value):
    if isinstance(value, bool):
        raise TypeError
    x = float(value)
    if not math.isfinite(x) or abs(x) > 100 or not (x * 4).is_integer():
        raise ValueError
    return x or 0.0


def build(book, title, market, updated, values, observed):
    if not 0 < updated <= observed:
        raise ValueError
    prices = defaultdict(dict)
    for label, point, price in values:
        if label not in OUTCOMES[market]:
            continue
        if market == "h2h":
            if point is not None:
                raise ValueError
            handicap = None
        else:
            handicap = line(point)
            if market == "spreads" and label == "away":
                handicap = -handicap or 0.0
            if market == "totals" and handicap < 0:
                raise ValueError
        group = prices[handicap]
        if label in group:
            raise ValueError
        group[label] = decimal(price)
    for point, group in prices.items():
        labels = OUTCOMES[market]
        if not all(x in group for x in labels):
            continue
        ds = [group[x] for x in labels]
        yield {
            "book": name(book),
            "title": name(title),
            "market": market,
            "line": point,
            "labels": list(labels),
            "decimal": ds,
            "updated": updated,
            **margin(ds),
        }


def odds_api_quotes(event, at):
    sides = {event["home_team"]: "home", event["away_team"]: "away", "Draw": "draw"}
    for book in event["bookmakers"]:
        for m in book["markets"]:
            key = m["key"]
            if key not in OUTCOMES:
                continue
            raw = m.get("last_update") or book.get("last_update")
            if not raw:
                continue
            values = []
            for o in m["outcomes"]:
                label = o["name"]
                side = label.lower() if key == "totals" else sides.get(label)
                values.append((side, o.get("point"), o["price"]))
            yield from build(book["key"], book["title"], key, stamp(raw), values, at)


def primary_quotes(row, at):
    updated = stamp(row["update"])
    for book in row["bookmakers"]:
        if type(book["id"]) is not int or book["id"] < 1:
            raise ValueError
        for market in book["bets"]:
            key = {
                "Match Winner": "h2h",
                "Asian Handicap": "spreads",
                "Goals Over/Under": "totals",
            }.get(market["name"])
            if not key:
                continue
            values = []
            for item in market["values"]:
                parts = str(item["value"]).lower().split()
                if len(parts) != (1 if key == "h2h" else 2):
                    continue
                values.append(
                    (parts[0], parts[1] if len(parts) == 2 else None, item["odd"])
                )
            yield from build(str(book["id"]), book["name"], key, updated, values, at)


def signature(q):
    return q["book"], q["market"], q["line"]


def comparison(observations, at, model=None, enabled=True, show_archives=False):
    """Price movement uses the earliest observed quote, never an inferred opener."""
    first = {}
    latest = {}
    for sample in sorted(observations, key=lambda r: (r["captured"], not r["archive"])):
        if sample["captured"] > at or sample["received"] > at:
            continue
        for q in sample["quotes"]:
            first.setdefault(signature(q), (sample["captured"], q))
        if not sample["archive"] or show_archives:
            latest = sample
    output = []
    for q in latest.get("quotes", []):
        initial, opening = first[signature(q)]
        fresh = bool(
            enabled
            and not latest["archive"]
            and 0 <= at - q["updated"] < MAX_AGE
            and 0 <= at - latest["received"] < MAX_AGE
        )
        result = {
            **q,
            "fresh": fresh,
            "captured": latest["captured"],
            "opening": None,
            "comparison": None,
        }
        if initial < latest["captured"]:
            result["opening"] = {
                "at": initial,
                "decimal": opening["decimal"],
                "fair": opening["fair"],
            }
        if fresh and model and model["created"] <= at and q["market"] == "h2h":
            # An already frozen model can be compared at a later decision time.
            # No odds enter the original forecast or its input evidence.
            result["comparison"] = [
                {"model_probability": p, "market_probability": fair, "ev": p * d - 1}
                for p, fair, d in zip(
                    model["prediction"]["p"], q["fair"], q["decimal"], strict=True
                )
            ]
        output.append(result)
    return output
