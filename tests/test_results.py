import json
import math
from datetime import datetime, timedelta

import pytest

from lab.football.backtest import read_rows, store
from lab.football.data import RUN, VERSION, load
from lab.football.evaluation import bins, interval, score


def test_scoring():
    pred = {"p": [0.5, 0.25, 0.25]}
    m = score(pred, (2, 0), "Frequency")
    assert m["log_loss"] == pytest.approx(math.log(2))
    assert m["brier"] == pytest.approx(0.375)
    assert m["rps"] == pytest.approx(0.15625)
    assert interval([1, 1, 1], ["a", "a", "b"]) == [1, 1]
    assert bins([0.25, 0.29], [1, 0])[0]["observed"] == 0.5
    with pytest.raises(ValueError):
        score({"p": [1, 0, 0.5]}, (0, 0), "Frequency")
    m = score({"p": [0.4, 0.2, 0.4], "btts": 0.5, "xg": [1, 1]}, (0, 0), "Poisson")
    assert m["score_log_loss"] == pytest.approx(2)
    assert m["btts_brier"] == pytest.approx(0.25)
    assert m["goal_mae"] == 1 and m["poisson_deviance"] == 2


def test_stored(tmp_path):
    p = tmp_path / "file"
    store(p, b"a")
    store(p, b"a")
    with pytest.raises(RuntimeError):
        store(p, b"b")
    assert p.read_bytes() == b"a"


def test_full_snapshot_audit():
    report = json.loads((RUN / "summary.json").read_text())
    records, manifest = load()
    assert report["archive"] == manifest
    expected = {r.fixture.id: r for r in records if r.fixture.season >= "2022"}
    validation = report["validation"]
    assert report["selected"] == min(
        validation["models"], key=lambda k: validation["models"][k]["log_loss"]
    )
    losses = []
    for row in read_rows():
        assert "goals" not in row and "actual" not in row
        r = expected.pop(row["id"])
        assert row["version"] == VERSION
        assert row["home"] == r.fixture.home and row["away"] == r.fixture.away
        assert datetime.fromisoformat(row["kickoff"]) == r.fixture.kickoff
        assert datetime.fromisoformat(row["as_of"]) == r.fixture.kickoff - timedelta(
            hours=24
        )
        assert row["fit_at"] < row["as_of"] and row["latest_available"] < row["as_of"]
        assert all(sum(fc["p"]) == pytest.approx(1) for fc in row["forecasts"].values())
        if row["season"] >= "2023":
            losses.append(
                -math.log(row["forecasts"][report["selected"]]["p"][r.outcome])
            )
    assert not expected
    held = report["cohorts"]["overall"]
    assert held["n"] == len(losses) == 1371 and validation["n"] == 686
    assert held["models"][report["selected"]]["log_loss"] == pytest.approx(
        sum(losses) / len(losses)
    )
    for model in held["models"].values():
        for points in model["calibration"].values():
            assert sum(x["n"] for x in points) == held["n"]
