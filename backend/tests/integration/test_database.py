import os
from uuid import uuid4

import pytest
from sqlalchemy import Column, Integer, MetaData, Table, Text, func, select, text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError, DataError, IntegrityError


@pytest.fixture(scope="module")
def test_database_url():
    raw_url = os.environ.get("TEST_DATABASE_URL")
    if not raw_url:
        pytest.fail("TEST_DATABASE_URL is required for integration tests.", pytrace=False)

    try:
        url = make_url(raw_url)
    except (ArgumentError, ValueError):
        pytest.fail("TEST_DATABASE_URL must be a valid database URL.", pytrace=False)

    if (
        url.drivername != "postgresql+psycopg"
        or not url.host
        or url.database != "booking_test"
        or url.username != "booking_test_user"
    ):
        pytest.fail(
            "Integration tests require booking_test_user on booking_test using Psycopg.",
            pytrace=False,
        )

    return url


@pytest.fixture
def database_engine(test_database_url):
    from app.core.database import create_database_engine

    engine = create_database_engine(test_database_url)
    try:
        yield engine
    finally:
        engine.dispose()


@pytest.fixture
def transaction_table(database_engine):
    table = Table(
        f"transaction_probe_{uuid4().hex}",
        MetaData(),
        Column("id", Integer, primary_key=True, autoincrement=False),
        Column("value", Text, nullable=False),
        schema="public",
    )

    with database_engine.begin() as connection:
        identity = connection.execute(text("SELECT current_database(), current_user")).one()
        assert tuple(identity) == ("booking_test", "booking_test_user")
        table.create(connection)

    try:
        yield table
    finally:
        with database_engine.begin() as connection:
            table.drop(connection)


def test_database_engine_connects_to_isolated_postgresql_database(test_database_url):
    from app.core.database import create_database_engine

    engine = create_database_engine(test_database_url)
    try:
        with engine.connect() as connection:
            identity = connection.execute(
                text("SELECT current_database(), current_user")
            ).one()

            assert tuple(identity) == ("booking_test", "booking_test_user")
            assert connection.get_isolation_level() == "READ COMMITTED"
    finally:
        engine.dispose()


def test_session_factory_creates_independent_sessions(database_engine):
    from app.core.database import create_session_factory

    session_factory = create_session_factory(database_engine)

    with session_factory() as first_session, session_factory() as second_session:
        assert first_session is not second_session
        assert first_session.get_bind() is database_engine
        assert second_session.get_bind() is database_engine

        first_backend = first_session.scalar(text("SELECT pg_backend_pid()"))
        second_backend = second_session.scalar(text("SELECT pg_backend_pid()"))

        assert first_backend != second_backend


def test_session_scope_releases_connection_after_normal_exit(database_engine):
    from app.core.database import create_session_factory

    session_factory = create_session_factory(database_engine)

    with session_factory() as session:
        connection = session.connection()
        assert session.scalar(text("SELECT 1")) == 1

    assert connection.closed
    assert not session.in_transaction()
    assert database_engine.pool.checkedout() == 0


@pytest.mark.parametrize(
    "database_error", [False, True], ids=["application-error", "database-error"]
)
def test_session_scope_releases_connection_after_exception(database_engine, database_error):
    from app.core.database import create_session_factory

    session_factory = create_session_factory(database_engine)
    expected_error = DataError if database_error else RuntimeError

    with pytest.raises(expected_error):
        with session_factory() as session:
            connection = session.connection()
            assert session.scalar(text("SELECT 1")) == 1
            if database_error:
                session.execute(text("SELECT 1 / 0"))
            else:
                raise RuntimeError("Simulated operation failure")

    assert connection.closed
    assert not session.in_transaction()
    assert database_engine.pool.checkedout() == 0

    with session_factory() as subsequent_session:
        assert subsequent_session.scalar(text("SELECT 1")) == 1


def test_transaction_commit_is_visible_to_an_independent_session(
    database_engine, transaction_table
):
    from app.core.database import create_session_factory

    session_factory = create_session_factory(database_engine)
    count_rows = select(func.count()).select_from(transaction_table)

    with session_factory() as observer:
        observer_backend = observer.scalar(text("SELECT pg_backend_pid()"))

        with session_factory.begin() as writer:
            assert writer.scalar(text("SELECT pg_backend_pid()")) != observer_backend
            writer.execute(
                transaction_table.insert(),
                [{"id": 1, "value": "first"}, {"id": 2, "value": "second"}],
            )

            assert writer.scalar(count_rows) == 2
            assert observer.scalar(count_rows) == 0

        values = observer.scalars(
            select(transaction_table.c.value).order_by(transaction_table.c.id)
        ).all()
        assert values == ["first", "second"]


def test_session_exit_without_explicit_transaction_does_not_commit(
    database_engine, transaction_table
):
    from app.core.database import create_session_factory

    session_factory = create_session_factory(database_engine)
    count_rows = select(func.count()).select_from(transaction_table)

    with session_factory() as observer:
        observer_backend = observer.scalar(text("SELECT pg_backend_pid()"))

        with session_factory() as writer:
            assert writer.scalar(text("SELECT pg_backend_pid()")) != observer_backend
            writer.execute(transaction_table.insert(), {"id": 1, "value": "uncommitted"})

            assert writer.scalar(count_rows) == 1
            assert observer.scalar(count_rows) == 0

        assert observer.scalar(count_rows) == 0


@pytest.mark.parametrize(
    "database_error", [False, True], ids=["application-error", "database-error"]
)
def test_failed_transaction_rolls_back_all_changes(
    database_engine, transaction_table, database_error
):
    from app.core.database import create_session_factory

    session_factory = create_session_factory(database_engine)
    count_rows = select(func.count()).select_from(transaction_table)
    expected_error = IntegrityError if database_error else RuntimeError

    with session_factory() as observer:
        observer_backend = observer.scalar(text("SELECT pg_backend_pid()"))

        with pytest.raises(expected_error):
            with session_factory.begin() as writer:
                assert writer.scalar(text("SELECT pg_backend_pid()")) != observer_backend
                writer.execute(transaction_table.insert(), {"id": 1, "value": "first"})
                writer.execute(transaction_table.insert(), {"id": 2, "value": "second"})
                assert writer.scalar(count_rows) == 2

                if database_error:
                    writer.execute(
                        transaction_table.insert(), {"id": 1, "value": "duplicate"}
                    )
                else:
                    raise RuntimeError("Simulated application failure")

        assert observer.scalar(count_rows) == 0
