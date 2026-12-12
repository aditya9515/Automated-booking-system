from argparse import Namespace
from datetime import datetime, timedelta, timezone
from pathlib import Path
from uuid import uuid4

import pytest
from alembic import command
from alembic.autogenerate import compare_metadata
from alembic.config import Config
from alembic.migration import MigrationContext
from alembic.script import ScriptDirectory
from sqlalchemy import BigInteger, MetaData, Table, func, inspect, select, text
from sqlalchemy.exc import IntegrityError

from app.core.database import create_database_engine, create_session_factory


@pytest.fixture(scope="module", autouse=True)
def user_migrations(test_database_url):
    config = Config(str(Path(__file__).resolve().parents[2] / "alembic.ini"))
    config.cmd_opts = Namespace(x=["database=test"])
    engine = create_database_engine(test_database_url)

    try:
        with engine.connect() as connection:
            identity = connection.execute(
                text("SELECT current_database(), current_user")
            ).one()
            assert tuple(identity) == ("booking_test", "booking_test_user")
            starting_revision = (
                MigrationContext.configure(connection).get_current_revision() or "base"
            )

        try:
            command.upgrade(config, "head")
            yield config
        finally:
            command.downgrade(config, starting_revision)
    finally:
        engine.dispose()


@pytest.fixture
def user_connection(database_engine):
    with database_engine.connect() as connection:
        transaction = connection.begin()
        try:
            yield connection
        finally:
            transaction.rollback()


def users_table(connection):
    assert inspect(connection).has_table("users", schema="public"), (
        "Alembic upgrade head must create public.users; the user migration is missing."
    )
    return Table("users", MetaData(), schema="public", autoload_with=connection)


def user_values():
    return {
        "email": f"schema-{uuid4().hex}@example.com",
        "password_hash": "$argon2id$synthetic-schema-test-placeholder",
        "role": "customer",
    }


def test_database_generates_bigint_user_identity(user_connection):
    users = users_table(user_connection)
    column = next(
        item
        for item in inspect(user_connection).get_columns("users", schema="public")
        if item["name"] == "id"
    )
    assert isinstance(column["type"], BigInteger)
    assert column.get("identity") is not None
    assert column["nullable"] is False
    assert inspect(user_connection).get_pk_constraint("users")["constrained_columns"] == [
        "id"
    ]

    first_id = user_connection.scalar(
        users.insert().values(**user_values()).returning(users.c.id)
    )
    second_id = user_connection.scalar(
        users.insert().values(**user_values()).returning(users.c.id)
    )
    assert isinstance(first_id, int) and first_id > 0
    assert isinstance(second_id, int) and second_id > 0
    assert first_id != second_id


def test_user_persists_across_independent_sessions(database_engine):
    from app.models import User

    values = user_values()
    session_factory = create_session_factory(database_engine)
    try:
        with session_factory() as observer:
            observer_backend = observer.scalar(text("SELECT pg_backend_pid()"))
            with session_factory.begin() as writer:
                assert writer.scalar(text("SELECT pg_backend_pid()")) != observer_backend
                user = User(**values)
                writer.add(user)
                writer.flush()
                user_id = user.id

            persisted = observer.get(User, user_id)
            assert persisted is not None
            assert persisted.email == values["email"]
            assert persisted.password_hash == values["password_hash"]
            assert persisted.role == "customer"
    finally:
        with database_engine.begin() as connection:
            connection.execute(
                User.__table__.delete().where(User.email == values["email"])
            )


def test_database_rejects_duplicate_normalized_email(user_connection):
    users = users_table(user_connection)
    values = user_values()
    user_connection.execute(users.insert().values(**values))

    with pytest.raises(IntegrityError) as error:
        with user_connection.begin_nested():
            user_connection.execute(users.insert().values(**values))

    assert error.value.orig.sqlstate == "23505"
    assert user_connection.scalar(
        select(func.count()).select_from(users).where(users.c.email == values["email"])
    ) == 1


@pytest.mark.parametrize(
    "variant", ["uppercase", "leading-space", "trailing-space", "tabs"]
)
def test_database_rejects_noncanonical_email_writes(user_connection, variant):
    users = users_table(user_connection)
    values = user_values()
    user_connection.execute(users.insert().values(**values))
    email = values["email"]
    variants = {
        "uppercase": email.upper(),
        "leading-space": f" {email}",
        "trailing-space": f"{email} ",
        "tabs": f"\t{email}\t",
    }

    with pytest.raises(IntegrityError) as error:
        with user_connection.begin_nested():
            user_connection.execute(
                users.insert().values(**(values | {"email": variants[variant]}))
            )

    assert error.value.orig.sqlstate == "23514"


@pytest.mark.parametrize("role", ["customer", "admin"])
def test_database_accepts_customer_and_admin_roles(user_connection, role):
    users = users_table(user_connection)
    values = user_values() | {"role": role}
    assert user_connection.scalar(
        users.insert().values(**values).returning(users.c.role)
    ) == role


@pytest.mark.parametrize("role", ["superuser", "ADMIN"])
def test_database_rejects_invalid_user_roles(user_connection, role):
    users = users_table(user_connection)
    with pytest.raises(IntegrityError) as error:
        with user_connection.begin_nested():
            user_connection.execute(
                users.insert().values(**(user_values() | {"role": role}))
            )

    assert error.value.orig.sqlstate == "23514"


@pytest.mark.parametrize("field", ["email", "password_hash", "role", "created_at"])
def test_database_rejects_null_required_user_fields(user_connection, field):
    users = users_table(user_connection)
    values = user_values() | {"created_at": datetime.now(timezone.utc), field: None}

    with pytest.raises(IntegrityError) as error:
        with user_connection.begin_nested():
            user_connection.execute(users.insert().values(**values))

    assert error.value.orig.sqlstate == "23502"
    assert error.value.orig.diag.column_name == field


def test_database_generates_timezone_aware_creation_timestamp(user_connection):
    users = users_table(user_connection)
    assert users.c.created_at.type.timezone is True
    user_connection.execute(text("SET LOCAL TIME ZONE 'Asia/Kolkata'"))
    created_at = user_connection.scalar(
        users.insert().values(**user_values()).returning(users.c.created_at)
    )

    assert isinstance(created_at, datetime)
    assert created_at.utcoffset() == timedelta(hours=5, minutes=30)


def test_migration_upgrade_creates_users_table(database_engine, user_migrations):
    head = ScriptDirectory.from_config(user_migrations).get_current_head()
    assert head is not None, "A migration revision creating users is required."
    command.upgrade(user_migrations, "head")
    with database_engine.connect() as connection:
        users_table(connection)
        assert MigrationContext.configure(connection).get_current_revision() == head


def test_migration_downgrade_removes_users_and_upgrade_restores_schema(
    database_engine, user_migrations
):
    with database_engine.connect() as connection:
        users = users_table(connection)
        assert connection.scalar(select(func.count()).select_from(users)) == 0, (
            "Migration round-trip requires an empty users table in the isolated test database."
        )

    try:
        command.downgrade(user_migrations, "base")
        with database_engine.connect() as connection:
            assert not inspect(connection).has_table("users", schema="public")
            assert MigrationContext.configure(connection).get_current_revision() is None
    finally:
        command.upgrade(user_migrations, "head")

    with database_engine.connect() as connection:
        users_table(connection)
        assert MigrationContext.configure(connection).get_current_revision() == (
            ScriptDirectory.from_config(user_migrations).get_current_head()
        )


def test_migrated_schema_matches_registered_sqlalchemy_metadata(user_connection):
    from app.models import Base

    assert "users" in Base.metadata.tables, "Register the User model in app.models."
    users_table(user_connection)
    context = MigrationContext.configure(
        user_connection,
        opts={"compare_type": True, "compare_server_default": True},
    )
    assert compare_metadata(context, Base.metadata) == []
