"""Version-specific shortlist references."""

import sqlalchemy as sa
from alembic import op

revision = "0001"
down_revision = None


def upgrade():
    op.create_table(
        "shortlist",
        sa.Column("version", sa.String(40), primary_key=True),
        sa.Column("fixture", sa.String(16), primary_key=True),
        sa.Column("saved_at", sa.String(40), nullable=False),
        sa.Column("note", sa.String(280), nullable=False),
    )


def downgrade():
    op.drop_table("shortlist")
