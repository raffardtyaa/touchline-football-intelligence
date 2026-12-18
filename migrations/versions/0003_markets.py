"""Independent event links, match reports and immutable prices."""

import sqlalchemy as sa
from alembic import op

revision = "0003"
down_revision = "0002"


def upgrade():
    op.create_table(
        "odds_sports",
        sa.Column("sport", sa.String(), nullable=False),
        sa.Column("title", sa.String(), nullable=False),
        sa.Column("active", sa.Boolean(), nullable=False),
        sa.Column("checked", sa.BigInteger(), nullable=False),
        sa.PrimaryKeyConstraint("sport"),
    )
    op.create_table(
        "fixture_reports",
        sa.Column("provider", sa.String(), nullable=False),
        sa.Column("fixture", sa.String(length=32), nullable=False),
        sa.Column("endpoint", sa.String(), nullable=False),
        sa.Column("identity", sa.JSON(), nullable=False),
        sa.Column("received", sa.BigInteger(), nullable=False),
        sa.Column("data", sa.JSON(), nullable=False),
        sa.ForeignKeyConstraint(
            ["fixture"],
            ["current_fixtures.id"],
        ),
        sa.PrimaryKeyConstraint("provider", "fixture", "endpoint"),
    )
    op.create_table(
        "market_links",
        sa.Column("provider", sa.String(), nullable=False),
        sa.Column("event", sa.String(), nullable=False),
        sa.Column("fixture", sa.String(length=32), nullable=False),
        sa.Column("sport", sa.String(), nullable=False),
        sa.Column("teams", sa.JSON(), nullable=False),
        sa.Column("verified", sa.BigInteger(), nullable=False),
        sa.ForeignKeyConstraint(
            ["fixture"],
            ["current_fixtures.id"],
        ),
        sa.PrimaryKeyConstraint("provider", "event"),
        sa.UniqueConstraint("provider", "fixture", name="uq_market_fixture"),
    )
    op.create_table(
        "market_samples",
        sa.Column("id", sa.String(length=32), nullable=False),
        sa.Column("provider", sa.String(), nullable=False),
        sa.Column("event", sa.String(), nullable=False),
        sa.Column("fixture", sa.String(length=32), nullable=False),
        sa.Column("identity", sa.JSON(), nullable=False),
        sa.Column("captured", sa.BigInteger(), nullable=False),
        sa.Column("received", sa.BigInteger(), nullable=False),
        sa.Column("archive", sa.Boolean(), nullable=False),
        sa.Column("quotes", sa.JSON(), nullable=False),
        sa.ForeignKeyConstraint(
            ["fixture"],
            ["current_fixtures.id"],
        ),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "provider",
            "fixture",
            "event",
            "captured",
            "archive",
            name="uq_market_reading",
        ),
    )
    op.create_index(
        "ix_market_time",
        "market_samples",
        ["fixture", "provider", "captured"],
        unique=False,
    )

    if op.get_bind().dialect.name == "postgresql":
        op.execute("""CREATE TRIGGER immutable_prices BEFORE UPDATE OR DELETE ON market_samples
            FOR EACH ROW EXECUTE FUNCTION deny_prediction_edit()""")
    else:
        for action in ("UPDATE", "DELETE"):
            op.execute(f"""CREATE TRIGGER immutable_prices_{action} BEFORE {action} ON market_samples
                BEGIN SELECT RAISE(ABORT,'Market samples are immutable'); END""")


def downgrade():
    op.drop_index("ix_market_time", table_name="market_samples")
    op.drop_table("market_samples")
    op.drop_table("market_links")
    op.drop_table("fixture_reports")
    op.drop_table("odds_sports")
