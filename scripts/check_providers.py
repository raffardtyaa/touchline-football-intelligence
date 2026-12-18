"""Opt-in real discovery checks. Never fetch prices, purchase credits or print tokens."""

from lab.api.storage import database
from lab.current.api import coverage
from lab.current.sync import Sync
from lab.markets.api import discovery
from lab.markets.secondary import Odds


def main():
    db = database()
    primary = Sync(db)
    odds = Odds(db)
    failed = False
    for adapter, scope in ((primary, "catalog"), (odds, "sports")):
        if adapter.cfg.blocker:
            print(adapter.source, "skipped", adapter.cfg.blocker)
            continue
        result = adapter.run(scope, manual=True)
        print(adapter.source, scope, result)
        if result not in {"ok", "cached"}:
            failed = True
            continue
        if scope == "sports":
            rows = discovery(odds)["sports"]
            print("Active soccer competitions", sum(s["active"] for s in rows))
            print(
                "Indonesia labels found",
                [
                    s["title"]
                    for s in rows
                    if "indonesia" in (s["sport"] + " " + s["title"]).lower()
                ],
            )
        else:
            rows = coverage(adapter, "Indonesia", True)["seasons"]
            print(
                "Indonesia current seasons",
                [
                    (r["league"], r["competition"], r["season"])
                    for r in rows
                    if r["verified"]
                ],
            )
    db.dispose()
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
