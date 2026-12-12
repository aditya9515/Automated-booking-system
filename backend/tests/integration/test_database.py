import os

import pytest
from sqlalchemy import text
from sqlalchemy.engine import make_url
from sqlalchemy.exc import ArgumentError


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
