"""The mutable shortlist references immutable forecast files by version and ID."""

import os
from datetime import UTC, datetime

from sqlalchemy import Column, MetaData, String, Table, create_engine, delete, select
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from lab.current.schema import register
from lab.football.data import ROOT, VERSION
from lab.markets.schema import register as register_markets

metadata = MetaData()
fixtures, seasons, snapshots, jobs, events, budget = register(metadata)
sports, links, samples, reports = register_markets(metadata)
saved = Table(
    "shortlist",
    metadata,
    Column("version", String(40), primary_key=True),
    Column("fixture", String(16), primary_key=True),
    Column("saved_at", String(40), nullable=False),
    Column("note", String(280), nullable=False),
)


def database():
    url = os.getenv("DATABASE_URL")
    if not url:
        (ROOT / ".local").mkdir(exist_ok=True)
        url = f"sqlite:///{ROOT}/.local/demo.sqlite"
    return create_engine(url, pool_pre_ping=True, hide_parameters=True)


class Shortlist:
    def __init__(self, engine):
        self.engine = engine

    def list(self):
        with self.engine.connect() as conn:
            return [
                dict(row)
                for row in conn.execute(
                    select(saved)
                    .where(saved.c.version == VERSION)
                    .order_by(saved.c.saved_at.desc())
                ).mappings()
            ]

    def put(self, fixture, note):
        insert = (
            pg_insert if self.engine.dialect.name == "postgresql" else sqlite_insert
        )
        stmt = insert(saved).values(
            version=VERSION,
            fixture=fixture,
            saved_at=datetime.now(UTC).isoformat(),
            note=note,
        )
        with self.engine.begin() as conn:
            conn.execute(
                stmt.on_conflict_do_update(
                    index_elements=["version", "fixture"], set_={"note": note}
                )
            )

    def remove(self, fixture):
        with self.engine.begin() as conn:
            conn.execute(
                delete(saved).where(
                    saved.c.version == VERSION, saved.c.fixture == fixture
                )
            )
