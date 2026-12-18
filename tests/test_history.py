import json
from dataclasses import replace
from datetime import timedelta

import pytest

from lab.football.data import load, parse, prior, team
from lab.football.features import build
from lab.football.models import fit, forecast


@pytest.fixture(scope="module")
def history():
    return load()[0]


def test_integrity(history):
    assert len(history) == len({r.fixture.id for r in history}) == 3429
    assert [e["status"] for e in load()[1]["excluded"]] == ["awarded"]
    assert team(" Bayern  Munich ") == team("FC Bayern München")
    assert team("Manchester United FC") != team("Manchester City FC")


def test_source_validation(tmp_path):
    import hashlib

    row = {
        "date": "2024-08-28",
        "time": "15:30",
        "team1": "A",
        "team2": "B",
        "score": {"ft": [1, 0]},
    }
    for update in [
        {"score": {}},
        {"status": "postponed"},
        {"time": ""},
        {"team2": "A"},
    ]:
        with pytest.raises(ValueError):
            parse(row | update, "de.1", "2024-25")
    assert parse(row, "de.1", "2024-25").fixture.kickoff.hour == 13
    assert (
        parse(row | {"date": "2024-12-28"}, "de.1", "2024-25").fixture.kickoff.hour
        == 14
    )
    f = tmp_path / "2024-25-de.1.json"
    f.write_text(json.dumps({"matches": [row, row | {"date": "2024-10-05"}]}))
    f.with_suffix(".meta").write_text(
        json.dumps(
            {
                "league": "de.1",
                "season": "2024-25",
                "sha256": hashlib.sha256(f.read_bytes()).hexdigest(),
            }
        )
    )
    with pytest.raises(ValueError, match="Duplicate"):
        load(tmp_path)
    f.write_text("{}")
    with pytest.raises(ValueError, match="changed"):
        load(tmp_path)


def test_invariance(history):
    target = history[2000]
    f = target.fixture
    prior_only = prior(history, f)
    assert max(r.available for r in prior_only) < f.cutoff
    future = [
        replace(r, goals=(9, 9)) if r.available >= f.cutoff else r for r in history
    ]
    clean = build(f, prior_only)
    assert clean == build(f, prior(future, f))
    assert forecast(clean, {}) == forecast(build(f, prior(history[:2000], f)), {})
    boundary = replace(
        target, fixture=replace(f, kickoff=f.cutoff - timedelta(hours=48))
    )
    assert prior([boundary], f) == []
    with pytest.raises(ValueError):
        build(f, [boundary])
    with pytest.raises(ValueError):
        fit([(clean, target)], f.cutoff)
    for pred in forecast(clean, {}).values():
        assert sum(pred["p"]) == pytest.approx(1)


def test_cold_start(history):
    f = replace(history[1400].fixture, home="Promoted club")
    features = build(f, prior(history, f))
    assert features.games[0] == 0 and features.strength[:2] == (1, 1)
