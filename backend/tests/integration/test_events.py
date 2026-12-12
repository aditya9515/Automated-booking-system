from datetime import datetime, timedelta, timezone
from decimal import Decimal
from uuid import uuid4

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import (
    BigInteger,
    CheckConstraint,
    MetaData,
    Numeric,
    Table,
    func,
    inspect,
    select,
    text,
)
from sqlalchemy.exc import DBAPIError, IntegrityError

from app.core.database import create_session_factory


pytestmark = pytest.mark.usefixtures("user_migrations")
USER_REVISION = "bf9ca0d07a7f"


@pytest.fixture
def event_connection(database_engine):
    with database_engine.connect() as connection:
        transaction = connection.begin()
        try:
            yield connection
        finally:
            transaction.rollback()


def events_table(connection):
    assert inspect(connection).has_table("events", schema="public"), (
        "Alembic upgrade head must create public.events; the event migration is missing."
    )
    return Table("events", MetaData(), schema="public", autoload_with=connection)


def event_values():
    return {
        "event_code": f"event-{uuid4().hex}",
        "name": "Synthetic conference",
        "venue": "Test auditorium",
        "category": "conference",
        "starts_at": datetime(
            2027, 1, 15, 18, 30, tzinfo=timezone(timedelta(hours=5, minutes=30))
        ),
        "ticket_price": Decimal("1250.50"),
        "seats_available": 50,
    }


def test_database_generates_bigint_event_identity(event_connection):
    events = events_table(event_connection)
    column = next(
        item
        for item in inspect(event_connection).get_columns("events", schema="public")
        if item["name"] == "id"
    )
    assert isinstance(column["type"], BigInteger)
    assert column.get("identity") is not None
    assert column["nullable"] is False
    assert inspect(event_connection).get_pk_constraint("events")["constrained_columns"] == [
        "id"
    ]

    identifiers = [
        event_connection.scalar(
            events.insert().values(**event_values()).returning(events.c.id)
        )
        for _ in range(2)
    ]
    assert all(isinstance(identifier, int) and identifier > 0 for identifier in identifiers)
    assert identifiers[0] != identifiers[1]


def test_event_persists_across_independent_sessions(database_engine):
    from app.models import Event

    values = event_values()
    session_factory = create_session_factory(database_engine)
    try:
        with session_factory() as observer:
            observer_backend = observer.scalar(text("SELECT pg_backend_pid()"))
            with session_factory.begin() as writer:
                assert writer.scalar(text("SELECT pg_backend_pid()")) != observer_backend
                event = Event(**values)
                writer.add(event)
                writer.flush()
                event_id = event.id

            persisted = observer.get(Event, event_id)
            assert persisted is not None
            for field, expected in values.items():
                assert getattr(persisted, field) == expected
            assert isinstance(persisted.ticket_price, Decimal)
    finally:
        with database_engine.begin() as connection:
            connection.execute(
                Event.__table__.delete().where(Event.event_code == values["event_code"])
            )


def test_database_rejects_duplicate_event_code(event_connection):
    events = events_table(event_connection)
    values = event_values()
    event_connection.execute(events.insert().values(**values))

    with pytest.raises(IntegrityError) as error:
        with event_connection.begin_nested():
            event_connection.execute(events.insert().values(**values))

    assert error.value.orig.sqlstate == "23505"
    assert error.value.orig.diag.constraint_name == "uq_events_event_code"
    assert event_connection.scalar(
        select(func.count())
        .select_from(events)
        .where(events.c.event_code == values["event_code"])
    ) == 1


def test_event_code_uniqueness_is_case_sensitive(event_connection):
    events = events_table(event_connection)
    values = event_values()
    codes = [values["event_code"], values["event_code"].upper()]
    for code in codes:
        assert event_connection.scalar(
            events.insert()
            .values(**(values | {"event_code": code}))
            .returning(events.c.event_code)
        ) == code


@pytest.mark.parametrize(
    "field",
    ["event_code", "name", "venue", "category", "starts_at", "ticket_price", "seats_available"],
)
def test_database_rejects_null_required_event_fields(event_connection, field):
    events = events_table(event_connection)
    with pytest.raises(IntegrityError) as error:
        with event_connection.begin_nested():
            event_connection.execute(
                events.insert().values(**(event_values() | {field: None}))
            )

    assert error.value.orig.sqlstate == "23502"
    assert error.value.orig.diag.column_name == field


@pytest.mark.parametrize("price", [Decimal("0.00"), Decimal("1250.50"), Decimal("9999999999.99")])
def test_database_accepts_valid_inr_prices(event_connection, price):
    events = events_table(event_connection)
    assert isinstance(events.c.ticket_price.type, Numeric)
    assert events.c.ticket_price.type.precision == 12
    assert events.c.ticket_price.type.scale == 2
    stored = event_connection.scalar(
        events.insert()
        .values(**(event_values() | {"ticket_price": price}))
        .returning(events.c.ticket_price)
    )
    assert isinstance(stored, Decimal)
    assert stored == price


def test_database_rejects_negative_ticket_price(event_connection):
    events = events_table(event_connection)
    with pytest.raises(IntegrityError) as error:
        with event_connection.begin_nested():
            event_connection.execute(
                events.insert().values(**(event_values() | {"ticket_price": Decimal("-0.01")}))
            )
    assert error.value.orig.sqlstate == "23514"


@pytest.mark.parametrize("price", [Decimal("NaN"), Decimal("Infinity"), Decimal("-Infinity")])
def test_database_rejects_nonfinite_ticket_prices(event_connection, price):
    events = events_table(event_connection)
    with pytest.raises(DBAPIError) as error:
        with event_connection.begin_nested():
            event_connection.execute(
                events.insert().values(**(event_values() | {"ticket_price": price}))
            )
    # A CHECK rejects NaN; PostgreSQL may reject infinity at NUMERIC(12,2) conversion.
    assert error.value.orig.sqlstate in {"23514", "22003"}


def test_database_rejects_ticket_price_outside_numeric_precision(event_connection):
    events = events_table(event_connection)
    with pytest.raises(DBAPIError) as error:
        with event_connection.begin_nested():
            event_connection.execute(
                events.insert().values(
                    **(event_values() | {"ticket_price": Decimal("10000000000.00")})
                )
            )
    assert error.value.orig.sqlstate == "22003"


@pytest.mark.parametrize("seats", [0, 50])
def test_database_accepts_nonnegative_available_seats(event_connection, seats):
    events = events_table(event_connection)
    assert event_connection.scalar(
        events.insert()
        .values(**(event_values() | {"seats_available": seats}))
        .returning(events.c.seats_available)
    ) == seats


def test_database_rejects_negative_available_seats(event_connection):
    events = events_table(event_connection)
    with pytest.raises(IntegrityError) as error:
        with event_connection.begin_nested():
            event_connection.execute(
                events.insert().values(**(event_values() | {"seats_available": -1}))
            )
    assert error.value.orig.sqlstate == "23514"


def test_event_timestamp_preserves_aware_instant_in_another_timezone(event_connection):
    events = events_table(event_connection)
    assert events.c.starts_at.type.timezone is True
    values = event_values()
    event_id = event_connection.scalar(events.insert().values(**values).returning(events.c.id))
    event_connection.execute(text("SET LOCAL TIME ZONE 'America/New_York'"))
    stored = event_connection.scalar(select(events.c.starts_at).where(events.c.id == event_id))
    assert isinstance(stored, datetime)
    assert stored.utcoffset() == timedelta(hours=-5)
    assert stored.astimezone(timezone.utc) == values["starts_at"].astimezone(timezone.utc)


def test_migration_upgrade_creates_events_table(database_engine, user_migrations):
    command.upgrade(user_migrations, "head")
    with database_engine.connect() as connection:
        events_table(connection)
        assert MigrationContext.configure(connection).get_current_revision() == (
            ScriptDirectory.from_config(user_migrations).get_current_head()
        )


def test_event_migration_round_trip_preserves_users_and_records(database_engine, user_migrations):
    from app.models import User

    event_revision = next(
        (
            revision
            for revision in ScriptDirectory.from_config(user_migrations).walk_revisions()
            if revision.down_revision == USER_REVISION
        ),
        None,
    )
    assert event_revision is not None, (
        "An event migration following the users revision is required."
    )
    email = f"event-migration-{uuid4().hex}@example.com"
    try:
        with database_engine.connect() as connection:
            events = events_table(connection)
            assert connection.scalar(select(func.count()).select_from(events)) == 0, (
                "Migration round-trip requires an empty events table "
                "in the isolated test database."
            )
        command.downgrade(user_migrations, USER_REVISION)
        with database_engine.begin() as connection:
            tables_before = set(inspect(connection).get_table_names(schema="public"))
            connection.execute(
                User.__table__.insert().values(
                    email=email,
                    password_hash="$argon2id$synthetic-migration-placeholder",
                    role="customer",
                )
            )
            users_before = connection.execute(select(User.__table__).order_by(User.id)).all()

        command.upgrade(user_migrations, event_revision.revision)
        with database_engine.connect() as connection:
            events_table(connection)
            assert (
                set(inspect(connection).get_table_names(schema="public")) - tables_before
            ) == {"events"}
            assert (
                connection.execute(select(User.__table__).order_by(User.id)).all()
                == users_before
            )

        command.downgrade(user_migrations, USER_REVISION)
        with database_engine.connect() as connection:
            assert not inspect(connection).has_table("events", schema="public")
            assert inspect(connection).has_table("users", schema="public")
            assert MigrationContext.configure(connection).get_current_revision() == USER_REVISION
            assert (
                connection.execute(select(User.__table__).order_by(User.id)).all()
                == users_before
            )

        command.upgrade(user_migrations, event_revision.revision)
        with database_engine.connect() as connection:
            events_table(connection)
            assert (
                connection.execute(select(User.__table__).order_by(User.id)).all()
                == users_before
            )
    finally:
        try:
            command.upgrade(user_migrations, "head")
        finally:
            with database_engine.begin() as connection:
                connection.execute(User.__table__.delete().where(User.email == email))


def test_migrated_event_schema_matches_registered_metadata(event_connection):
    from app.models import Base

    assert "events" in Base.metadata.tables, "Register the Event model in app.models."
    events_table(event_connection)
    context = MigrationContext.configure(
        event_connection, opts={"compare_type": True, "compare_server_default": True}
    )
    assert compare_metadata(context, Base.metadata) == []
    inspector = inspect(event_connection)
    assert any(
        index["column_names"] == ["starts_at"]
        for index in inspector.get_indexes("events", schema="public")
    )
    assert {
        constraint.name
        for constraint in Base.metadata.tables["events"].constraints
        if isinstance(constraint, CheckConstraint)
    } == {
        constraint["name"]
        for constraint in inspector.get_check_constraints("events", schema="public")
    }
