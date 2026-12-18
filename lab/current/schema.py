"""Current data is namespaced independently from frozen OpenFootball artifacts."""

from sqlalchemy import (
    JSON,
    BigInteger,
    Boolean,
    Column,
    Integer,
    String,
    Table,
    UniqueConstraint,
)


def fields(kind, names, nullable=False):
    return [Column(name, kind, nullable=nullable) for name in names.split()]


def register(metadata):
    fixtures = Table(
        "current_fixtures",
        metadata,
        Column("id", String(32), primary_key=True),
        *fields(String, "provider competition country home away status timezone"),
        *fields(
            BigInteger,
            "external_id league season home_id away_id original kickoff synced changed",
        ),
        *fields(BigInteger, "completed first_final updated", True),
        *fields(Integer, "elapsed home_score away_score", True),
        *fields(Boolean, "confirmed"),
        *fields(JSON, "missing"),
        Column("statistics", JSON),
        Column("stats_at", BigInteger),
        UniqueConstraint("provider", "external_id", name="uq_source_fixture"),
    )
    from sqlalchemy import Index

    Index("ix_schedule", fixtures.c.provider, fixtures.c.kickoff)
    seasons = Table(
        "current_seasons",
        metadata,
        Column("provider", String, primary_key=True),
        Column("league", BigInteger, primary_key=True),
        Column("season", Integer, primary_key=True),
        *fields(String, "country competition kind"),
        *fields(String, "start end", True),
        *fields(Boolean, "current"),
        *fields(JSON, "capabilities"),
        *fields(BigInteger, "synced"),
    )
    snapshots = Table(
        "current_predictions",
        metadata,
        Column("fixture", String(32), primary_key=True),
        Column("version", String, primary_key=True),
        *fields(BigInteger, "created kickoff cutoff"),
        *fields(JSON, "identity prediction evidence"),
    )
    jobs = Table(
        "sync_jobs",
        metadata,
        Column("provider", String, primary_key=True),
        Column("scope", String, primary_key=True),
        *fields(BigInteger, "attempt next_at"),
        *fields(BigInteger, "success", True),
        *fields(Integer, "failures rows"),
        *fields(String, "result"),
    )
    events = Table(
        "sync_events",
        metadata,
        Column("id", Integer, primary_key=True),
        *fields(String, "provider scope result"),
        *fields(BigInteger, "at"),
        *fields(Integer, "rows"),
    )
    budget = Table(
        "sync_budget",
        metadata,
        Column("provider", String, primary_key=True),
        *fields(BigInteger, "day minute blocked lease heartbeat"),
        *fields(Integer, "daily burst"),
        *fields(String, "owner"),
    )
    return fixtures, seasons, snapshots, jobs, events, budget
