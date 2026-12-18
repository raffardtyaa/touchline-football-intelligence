"""Walk forward by football season. Frozen output files are never replaced."""

import gzip
import hashlib
import json
import logging
from datetime import UTC, datetime
from pathlib import Path

from threadpoolctl import threadpool_limits

from .data import RUN, VERSION, load, prior
from .evaluation import evaluate
from .features import build
from .models import fit, forecast


def store(path: Path, data: bytes):
    if path.exists():
        if path.read_bytes() != data:
            raise RuntimeError(f"Frozen output differs: {path}. Use a new run version.")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("xb") as fp:
        fp.write(data)


def freeze(folder, year, rows):
    raw = "".join(
        json.dumps(row, sort_keys=True, allow_nan=False, separators=(",", ":")) + "\n"
        for row in rows
    ).encode()
    store(folder / f"{year}.jsonl.gz", gzip.compress(raw, compresslevel=6, mtime=0))
    return hashlib.sha256(raw).hexdigest()


def read_rows(folder=RUN):
    manifest = json.loads((folder / "summary.json").read_text())
    for year, digest in manifest["partitions"].items():
        raw = gzip.decompress((folder / f"{year}.jsonl.gz").read_bytes())
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError("Snapshot checksum mismatch")
        yield from (json.loads(line) for line in raw.splitlines())


def snapshot(features, learned, refit):
    f = features.fixture
    return {
        "id": f.id,
        "league": f.league,
        "season": f.season,
        "home": f.home,
        "away": f.away,
        "kickoff": f.kickoff.isoformat(),
        "as_of": f.cutoff.isoformat(),
        "version": VERSION,
        "source": "OpenFootball",
        "latest_available": features.latest,
        "fit_at": refit.isoformat(),
        "prior_n": features.n,
        "club_games": features.games,
        "relative_strength": features.strength,
        "forecasts": forecast(features, learned),
    }


def run(folder=RUN):
    results, audit = load()
    if len(audit["sources"]) != 10 or len(results) != 3429:
        raise ValueError("Expected frozen five-season sample")
    labels = {r.fixture.id: r.goals for r in results}
    features = []
    by_league = {
        k: [r for r in results if r.fixture.league == k] for k in ["en.1", "de.1"]
    }
    for group in by_league.values():
        for i, r in enumerate(group):
            f = r.fixture
            history = prior(group[:i], f)
            if len(history) >= 90:
                features.append((build(f, history), r))
    report = {
        "version": VERSION,
        "archive": audit,
        "partitions": {},
        "training_n": {},
        "cohorts": {},
    }
    held = []
    for year in [2022, 2023, 2024]:
        refit = datetime(year, 7, 1, tzinfo=UTC)
        train = [(x, r) for x, r in features if r.available < refit]
        report["training_n"][str(year)] = len(train)
        model = fit(train, refit)
        active = sorted(
            [x for x, _ in features if int(x.fixture.season[:4]) == year],
            key=lambda x: (x.fixture.kickoff, x.fixture.id),
        )
        if min(x.fixture.cutoff for x in active) <= refit:
            raise ValueError("Late model fit")
        rows = [snapshot(x, model, refit) for x in active]
        report["partitions"][str(year)] = freeze(folder, year, rows)
        if year == 2022:
            validation = evaluate(rows, labels)
            selected = min(
                validation["models"], key=lambda k: validation["models"][k]["log_loss"]
            )
            report.update(selected=selected, validation=validation)
            logging.getLogger(__name__).info(
                "Validation selection: %s on %d fixtures", selected, len(rows)
            )
        else:
            held.extend(rows)
    groups = {"overall": held}
    for row in held:
        for key in [
            row["league"],
            row["season"],
            row["league"] + " / " + row["season"],
        ]:
            groups.setdefault(key, []).append(row)
    for key, subset in groups.items():
        report["cohorts"][key] = evaluate(subset, labels, selected)
    store(
        folder / "summary.json",
        json.dumps(report, sort_keys=True, indent=1, allow_nan=False).encode() + b"\n",
    )
    return report


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    with threadpool_limits(limits=1):
        report = run()
    shown = report["cohorts"]["overall"]
    for name, m in shown["models"].items():
        print(
            name,
            report["validation"]["models"][name]["log_loss"],
            m["log_loss"],
            m["brier"],
        )
    print(shown["n"], report["selected"], shown["selected_minus_venue"])
