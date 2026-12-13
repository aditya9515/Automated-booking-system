"""Create bookings."""
from alembic import op
import sqlalchemy as sa
revision = "93c03a9f2841"
down_revision = "8603ba82aac8"
branch_labels = None
depends_on = None

def upgrade():
    op.create_table("bookings",
        sa.Column("id", sa.BigInteger(), sa.Identity(), primary_key=True),
        sa.Column("user_id", sa.BigInteger(), sa.ForeignKey("users.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("event_id", sa.BigInteger(), sa.ForeignKey("events.id", ondelete="RESTRICT"), nullable=False),
        sa.Column("ticket_count", sa.Integer(), nullable=False),
        sa.Column("total_price", sa.Numeric(22,2), nullable=False),
        sa.Column("booked_at", sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column("status", sa.String(), nullable=False),
        sa.CheckConstraint("ticket_count > 0", name="ck_bookings_ticket_count"),
        sa.CheckConstraint("total_price >= 0 AND total_price <= 99999999999999999999.99", name="ck_bookings_total_price"),
        sa.CheckConstraint("status IN ('confirmed', 'cancelled')", name="ck_bookings_status"))
    op.create_index("ix_bookings_user_id", "bookings", ["user_id"])
    op.create_index("ix_bookings_event_id", "bookings", ["event_id"])

def downgrade():
    op.drop_table("bookings")
