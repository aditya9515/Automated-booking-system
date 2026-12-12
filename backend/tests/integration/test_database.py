import os

import pytest
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError, DataError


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
