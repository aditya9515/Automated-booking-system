from datetime import timedelta
from decimal import Decimal

import pytest
from sqlalchemy import event
from sqlalchemy.engine import Engine

from app.core.security import create_access_token
from tests.integration.test_event_listing import (
    admin_headers, admin_identity, assert_connections_released, creation_client,
    creation_data_cleanup, database_now, event_payload, persist_event, persist_user,
    signing_secret,
)


pytestmark = pytest.mark.usefixtures("user_migrations")


@pytest.fixture
def searchable_events(persist_event, database_now):
    first = persist_event(
        name="Jazz 100%_Night", venue="Blue Hall", category="Concert",
        starts_at=database_now + timedelta(days=1), ticket_price=Decimal("100.00"),
    )
    second = persist_event(
        name="JAZZ gathering", venue="Blue hall", category="conference",
        starts_at=database_now + timedelta(days=2), ticket_price=Decimal("200.00"),
    )
    third = persist_event(
        name="Sports", venue="Green Park", category="sports",
        starts_at=database_now + timedelta(days=3), ticket_price=Decimal("0.00"),
    )
    wildcard_imposter = persist_event(
        name="Jazz 100abNight", venue="Other", category="theatre",
        starts_at=database_now + timedelta(days=4), ticket_price=Decimal("400.00"),
    )
    persist_event(
        name="Jazz past", venue="Blue Hall", category="Concert",
        starts_at=database_now - timedelta(days=1), ticket_price=Decimal("100.00"),
    )
    return first, second, third, wildcard_imposter


@pytest.mark.parametrize(
    "filter_name", ["none", "name", "venue", "category", "price", "date", "combined", "literal", "absent"]
)
def test_search_filters_upcoming_events_in_postgresql(
    creation_client, admin_headers, searchable_events, filter_name,
):
    first, second, third, imposter = searchable_events
    start, end = first["starts_at"].isoformat(), second["starts_at"].isoformat()
    cases = {
        "none": ({}, [first, second, third, imposter]),
        "name": ({"name": "jazz"}, [first, second, imposter]),
        "venue": ({"venue": "BLUE"}, [first, second]),
        "category": ({"category": "concert"}, [first]),
        "price": ({"min_price": "100.00", "max_price": "200.00"}, [first, second]),
        "date": ({"date_from": start, "date_to": end}, [first]),
        "combined": ({
            "name": "jazz", "venue": "HALL", "category": "CONCERT",
            "min_price": "100", "max_price": "100", "date_from": start, "date_to": end,
        }, [first]),
        "literal": ({"name": "100%_"}, [first]),
        "absent": ({"name": "%' OR 1=1 --"}, []),
    }
    params, expected = cases[filter_name]
    event_queries = []

    def capture_event_query(connection, cursor, statement, parameters, context, many):
        compiled = context.compiled
        if compiled is not None and compiled.statement.is_select and any(
            getattr(table, "name", None) == "events"
            for table in compiled.statement.get_final_froms()
        ):
            event_queries.append(statement)

    event.listen(Engine, "before_cursor_execute", capture_event_query)
    try:
        response = creation_client.get("/api/events/search", params=params, headers=admin_headers)
    finally:
        event.remove(Engine, "before_cursor_execute", capture_event_query)
    assert response.status_code == 200
    assert [item["id"] for item in response.json()] == [item["id"] for item in expected]
    if filter_name == "combined":
        assert event_queries
        where = event_queries[-1].upper().split("WHERE", 1)[1]
        assert all(column in where for column in ("NAME", "VENUE", "CATEGORY", "STARTS_AT", "TICKET_PRICE"))
    assert_connections_released(creation_client)


@pytest.mark.parametrize("params", [
    {"min_price": "2", "max_price": "1"},
    {"min_price": "-0.01"},
    {"max_price": "NaN"},
    {"max_price": "1.001"},
    {"date_from": "2027-01-16T00:00:00Z", "date_to": "2027-01-15T00:00:00Z"},
    {"date_from": "2027-01-15T00:00:00"},
])
def test_search_rejects_invalid_ranges_and_boundaries(creation_client, admin_headers, params):
    response = creation_client.get("/api/events/search", params=params, headers=admin_headers)
    assert response.status_code == 422
    assert response.json()["detail"]
    assert_connections_released(creation_client)


def test_customer_can_search(creation_client, persist_user, signing_secret):
    user = persist_user("customer")
    token = create_access_token(user["id"], signing_secret=signing_secret.get_secret_value())
    response = creation_client.get(
        "/api/events/search", headers={"Authorization": f"Bearer {token}"}
    )
    assert response.status_code == 200 and response.json() == []
    assert_connections_released(creation_client)


def test_search_requires_authentication(creation_client):
    response = creation_client.get("/api/events/search")
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
