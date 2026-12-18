"""Canonical fixture joins, immutable price observations and provider coverage."""

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    Column,
    ForeignKey,
    Index,
    String,
    Table,
    UniqueConstraint,
)


def register(metadata):
    sports = Table(
        "odds_sports",
        metadata,
        Column("sport", String, primary_key=True),
        Column("title", String, nullable=False),
        Column("active", Boolean, nullable=False),
        Column("checked", BigInteger, nullable=False),
    )
    links = Table(
        "market_links",
        metadata,
        Column("provider", String, primary_key=True),
        Column("event", String, primary_key=True),
        Column("fixture", ForeignKey("current_fixtures.id"), nullable=False),
        Column("sport", String, nullable=False),
        Column("teams", JSON, nullable=False),
        Column("verified", BigInteger, nullable=False),
        UniqueConstraint("provider", "fixture", name="uq_market_fixture"),
    )
    samples = Table(
        "market_samples",
        metadata,
        Column("id", String(32), primary_key=True),
        Column("provider", String, nullable=False),
        Column("event", String, nullable=False),
        Column("fixture", ForeignKey("current_fixtures.id"), nullable=False),
        Column("identity", JSON, nullable=False),
        Column("captured", BigInteger, nullable=False),
        Column("received", BigInteger, nullable=False),
        Column("archive", Boolean, nullable=False),
        Column("quotes", JSON, nullable=False),
        UniqueConstraint(
            "provider",
            "fixture",
            "event",
            "captured",
            "archive",
            name="uq_market_reading",
        ),
    )
    Index("ix_market_time", samples.c.fixture, samples.c.provider, samples.c.captured)
    reports = Table(
        "fixture_reports",
        metadata,
        Column("provider", String, primary_key=True),
        Column("fixture", ForeignKey("current_fixtures.id"), primary_key=True),
        Column("endpoint", String, primary_key=True),
        Column("identity", JSON, nullable=False),
        Column("received", BigInteger, nullable=False),
        Column("data", JSON, nullable=False),
    )
    return sports, links, samples, reports
