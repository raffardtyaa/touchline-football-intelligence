import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine

from lab.api.app import create_app
from lab.api.storage import metadata


@pytest.fixture(scope="module")
def client(tmp_path_factory):
    engine = create_engine(
        "sqlite:///" + str(tmp_path_factory.mktemp("db") / "shortlist.sqlite")
    )
    metadata.create_all(engine)
    with TestClient(create_app(engine)) as test:
        yield test
    engine.dispose()


def test_validation(client):
    history = client.get("/v1/history").json()
    assert len(history["matches"]) == 2057
    key = history["matches"][0]["id"]
    assert client.get("/v1/matches/bad").status_code == 422
    assert client.get("/v1/matches/" + "a" * 16).status_code == 404
    assert client.get("/v1/matches/" + key + "?model=made_up").status_code == 422
    assert client.get("/v1/performance?group=future").status_code == 404
    assert client.get("/v1/performance").json()["n"] == 1371
    assert (
        client.post("/v1/conditional", json={"home": -1, "away": 2}).status_code == 422
    )
    assert client.get("/v1/research?mode=Berani").json()["guest"]["forecast"] is None
    case = client.post("/v1/conditional", json={"home": 3.1, "away": 1}).json()
    assert round(case["probabilities"]["home_over25"], 3) == 0.657
    assert client.get("/openapi.json").status_code == 200


def test_batch(client):
    matches = client.get("/v1/history").json()["matches"]
    ids = [matches[0]["id"], "b" * 16, matches[2]["id"]]
    assert client.post("/v1/batch", json={"ids": ids * 11}).status_code == 422
    batch = client.post("/v1/batch", json={"ids": ids}).json()
    assert batch[1]["error"] == "Unknown fixture"
    for i in [0, 2]:
        analysis = client.get("/v1/matches/" + ids[i]).json()
        assert analysis == batch[i]
        assert analysis["snapshot"]["forecasts"]["Regression"]["p"] == matches[i]["p"]
        assert analysis["actual"] == matches[i]["actual"]
        assert abs(sum(map(sum, analysis["matrix"])) + analysis["outside"] - 1) < 1e-10
    for model in ["Dixon-Coles", "Elo", "Boosting", "Poisson", "Venue", "Neutral"]:
        assert (
            client.get("/v1/matches/" + ids[0] + "?model=" + model).json()["model"]
            == model
        )


def test_shortlist(client):
    key = client.get("/v1/history").json()["matches"][2]["id"]
    snap = client.get("/v1/matches/" + key).json()
    url = "/v1/shortlist/" + key
    assert client.put(url, json={"note": "x" * 281}).status_code == 422
    start = client.put(url, json={"note": "a"}).json()[0]
    later = client.put(url, json={"note": "b"}).json()
    assert later == [start | {"note": "b"}]
    assert client.get("/v1/shortlist").json() == later
    assert client.delete(url).json() == []
    assert snap == client.get("/v1/matches/" + key).json()
