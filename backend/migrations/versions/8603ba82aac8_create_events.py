"""create events

Revision ID: 8603ba82aac8
Revises: bf9ca0d07a7f
Create Date: 2026-12-13 00:33:24.576521

"""
from typing import Sequence, Union

import sqlalchemy as sa
from alembic import op


# revision identifiers, used by Alembic.
revision: str = "8603ba82aac8"
down_revision: Union[str, Sequence[str], None] = "bf9ca0d07a7f"
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Upgrade schema."""
    op.create_table(
        "events",
        sa.Column("id", sa.BigInteger(), sa.Identity(always=False), nullable=False),
        sa.Column("event_code", sa.String(), nullable=False),
        sa.Column("name", sa.String(), nullable=False),
        sa.Column("venue", sa.String(), nullable=False),
        sa.Column("category", sa.String(), nullable=False),
        sa.Column("starts_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("ticket_price", sa.Numeric(12, 2), nullable=False),
        sa.Column("seats_available", sa.Integer(), nullable=False),
        sa.CheckConstraint(
            "ticket_price >= 0 AND ticket_price <= 9999999999.99",
            name="ck_events_ticket_price",
        ),
        sa.CheckConstraint("seats_available >= 0", name="ck_events_seats_available"),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint("event_code", name="uq_events_event_code"),
    )
    op.create_index("ix_events_starts_at", "events", ["starts_at"], unique=False)


def downgrade() -> None:
    """Downgrade schema."""
    op.drop_index("ix_events_starts_at", table_name="events")
    op.drop_table("events")
