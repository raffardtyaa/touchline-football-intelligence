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
    outer.rollback()
print("PostgreSQL shortlist insert, upsert, list and delete passed")
