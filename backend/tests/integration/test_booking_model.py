from decimal import Decimal
import pytest
from sqlalchemy import inspect, select
from sqlalchemy.exc import IntegrityError
from alembic import command
from tests.integration.test_event_listing import (persist_event, event_payload, database_now, persist_user, creation_data_cleanup)

pytestmark = pytest.mark.usefixtures("user_migrations")


def test_booking_schema_and_persistence(database_engine, persist_event, persist_user):
    from app.models import Booking
    from app.core.database import create_session_factory
    user, event = persist_user("customer"), persist_event()
    factory = create_session_factory(database_engine)
    try:
        with factory.begin() as session:
            booking = Booking(user_id=user["id"], event_id=event["id"], ticket_count=2, total_price=Decimal("25.00"), status="confirmed")
            session.add(booking)
            session.flush()
            identifier = booking.id
        with factory() as observer:
            stored = observer.get(Booking, identifier)
            assert stored.total_price == Decimal("25.00")
            assert stored.booked_at.utcoffset() is not None
        with database_engine.connect() as connection:
            assert len(inspect(connection).get_foreign_keys("bookings")) == 2
    finally:
        with database_engine.begin() as connection:
            connection.execute(Booking.__table__.delete())


@pytest.mark.parametrize("change", [{"ticket_count":0}, {"total_price":Decimal("NaN")}, {"status":"invalid"}, {"user_id":-1}])
def test_booking_constraints(database_engine, persist_event, persist_user, change):
    from app.models import Booking
    values = dict(user_id=persist_user("customer")["id"], event_id=persist_event()["id"], ticket_count=1, total_price=Decimal("1"), status="confirmed") | change
    with database_engine.connect() as connection:
        with pytest.raises(IntegrityError):
            with connection.begin():
                connection.execute(Booking.__table__.insert().values(**values))


def test_booking_migration_round_trip(database_engine, user_migrations):
    from app.models import Base
    from alembic.autogenerate import compare_metadata
    from alembic.migration import MigrationContext
    assert "bookings" in Base.metadata.tables
    try:
        command.downgrade(user_migrations, "8603ba82aac8")
        with database_engine.connect() as connection:
            assert not inspect(connection).has_table("bookings")
            assert inspect(connection).has_table("users")
            assert inspect(connection).has_table("events")
        command.upgrade(user_migrations, "head")
        with database_engine.connect() as connection:
            assert compare_metadata(MigrationContext.configure(connection), Base.metadata) == []
    finally:
        command.upgrade(user_migrations, "head")
