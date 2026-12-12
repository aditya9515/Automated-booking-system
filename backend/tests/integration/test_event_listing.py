from datetime import timedelta
from uuid import uuid4

import pytest
from sqlalchemy import event, text
from sqlalchemy.engine import Engine

from app.core.database import create_session_factory
from app.core.security import create_access_token
from app.models import Event
from tests.integration.test_event_creation import (
    PUBLIC_FIELDS, admin_headers, admin_identity, assert_connections_released,
    creation_client, creation_data_cleanup, event_payload, persist_user,
    service_values, signing_secret,
)


pytestmark = pytest.mark.usefixtures("user_migrations")


@pytest.fixture
def persist_event(database_engine, event_payload):
    def persist(**changes):
        values = service_values(event_payload) | {
            "event_code": f"Discovery-{uuid4().hex}", **changes,
        }
        with create_session_factory(database_engine).begin() as session:
            stored = Event(**values)
            session.add(stored)
            session.flush()
            return values | {"id": stored.id}

    return persist


@pytest.fixture
def database_now(database_engine):
    with database_engine.connect() as connection:
        return connection.scalar(text("SELECT clock_timestamp()"))


def test_listing_returns_only_upcoming_events_in_stable_order_including_sold_out(
    creation_client, admin_headers, persist_event, database_now,
):
    persist_event(starts_at=database_now - timedelta(days=1))
    persist_event(starts_at=database_now)
    sold_out = persist_event(starts_at=database_now + timedelta(days=1), seats_available=0)
    same_time = persist_event(starts_at=sold_out["starts_at"])
    earlier = persist_event(starts_at=database_now + timedelta(hours=1))

    response = creation_client.get("/api/events", headers=admin_headers)

    assert response.status_code == 200
    body = response.json()
    assert [item["id"] for item in body] == [earlier["id"], sold_out["id"], same_time["id"]]
    assert all(set(item) == PUBLIC_FIELDS for item in body)
    assert body[1]["seats_available"] == 0
    assert body[0]["ticket_price"] == "1250.50"
    assert_connections_released(creation_client)


def test_listing_returns_an_empty_array(creation_client, admin_headers):
    response = creation_client.get("/api/events", headers=admin_headers)
    assert response.status_code == 200
    assert response.json() == []
    assert_connections_released(creation_client)


def test_customer_can_list_events(
    creation_client, persist_user, signing_secret, persist_event, database_now,
):
    stored = persist_event(starts_at=database_now + timedelta(days=1))
    user = persist_user("customer")
    token = create_access_token(user["id"], signing_secret=signing_secret.get_secret_value())
    response = creation_client.get("/api/events", headers={"Authorization": f"Bearer {token}"})
    assert response.status_code == 200
    assert [item["id"] for item in response.json()] == [stored["id"]]
    assert_connections_released(creation_client)


def test_listing_requires_authentication(creation_client):
    response = creation_client.get("/api/events")
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    assert_connections_released(creation_client)


def test_listing_database_error_is_safe_and_releases_its_read_session(
    creation_client, admin_headers,
):
    def fail_event_read(connection, cursor, statement, parameters, context, many):
        compiled = context.compiled
        if compiled is not None and compiled.statement.is_select and any(
            getattr(table, "name", None) == "events"
            for table in compiled.statement.get_final_froms()
        ):
            connection.exec_driver_sql("SELECT 1 / 0")

    event.listen(Engine, "before_cursor_execute", fail_event_read)
    try:
        response = creation_client.get("/api/events", headers=admin_headers)
    finally:
        event.remove(Engine, "before_cursor_execute", fail_event_read)
    assert response.status_code == 500
    assert response.json() == {"detail": "Unable to retrieve events."}
    assert_connections_released(creation_client)
