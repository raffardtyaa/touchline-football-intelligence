"""Exercise the real database inside a rollback-only transaction."""

from sqlalchemy import inspect, select

from lab.api.storage import Shortlist, database, saved
from lab.football.backtest import read_rows

engine = database()
assert engine.dialect.name == "postgresql"
assert inspect(engine).has_table("shortlist")
with engine.connect() as conn, conn.begin() as outer:
    key = next(read_rows())["id"]
    exists = conn.scalar(select(saved.c.fixture).where(saved.c.fixture == key))
    assert exists is None, "Choose an empty integration database"
    from contextlib import nullcontext

    class RollbackOnly:
        dialect = engine.dialect

        def begin(self):
            return nullcontext(conn)

        def connect(self):
            return nullcontext(conn)

    items = Shortlist(RollbackOnly())
    items.put(key, "initial")
    items.put(key, "edit")
    assert items.list()[0]["note"] == "edit"
    items.remove(key)
    assert all(item["fixture"] != key for item in items.list())
    # Use recorded local test shapes and MockTransport inside this transaction only.
    from sqlalchemy.exc import DBAPIError

    from lab.api.storage import budget, fixtures, snapshots
    from lab.current.predict import generate
    from tests.test_current import Harness, history, ready

    for table in (fixtures, snapshots, budget):
        assert conn.scalar(select(table).limit(1)) is None, (
            "Use an empty integration database"
        )
    service = Harness(RollbackOnly())
    fid = ready(service, history())
    result = generate(service.s, fid)
    assert result["prediction"]["prior"] == 131
    assert generate(service.s, fid) == result
    assert service.match()["snapshot"] == result
    try:
        with conn.begin_nested():
            conn.execute(snapshots.update().values(created=0))
    except DBAPIError as e:
        assert "Predictions are immutable" in str(e.orig)
    else:
        raise AssertionError("Snapshot update was accepted")
    from lab.api.storage import samples
    from tests.test_markets import ROSTER, Pair, event

    pair = Pair(RollbackOnly())
    pair.run("sports", ROSTER)
    pair.run("bookmakers:" + fid, [event()])
    assert conn.scalar(select(samples.c.event)) == "external-event"
    with conn.begin_nested() as price_tx:
        try:
            conn.execute(samples.update().values(received=0))
        except DBAPIError as e:
            assert "immutable" in str(e.orig)
            price_tx.rollback()
        else:
            raise AssertionError("Price update was accepted")
    outer.rollback()
print(
    "PostgreSQL shortlist, provider ingestion, forecast, odds and immutability checks passed. All writes rolled back."
)
