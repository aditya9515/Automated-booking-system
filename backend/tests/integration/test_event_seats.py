from datetime import datetime, timezone

import pytest
from sqlalchemy import event, text
from sqlalchemy.orm import Session

from app.core.database import create_session_factory
from app.core.security import create_access_token
from app.models import Event
from tests.integration.event_concurrency import run_contending_updates
from tests.integration.test_event_creation import service_values
from tests.integration.test_event_listing import (
    admin_headers, admin_identity, assert_connections_released, creation_client,
    creation_data_cleanup, event_payload, persist_event, persist_user, signing_secret,
)


pytestmark = pytest.mark.usefixtures("user_migrations")


@pytest.mark.parametrize(("initial", "quantity"), [(5, 3), (0, 2147483647)])
def test_admin_adds_seats_atomically_even_for_a_past_event(
    creation_client, admin_headers, persist_event, database_engine, initial, quantity,
):
    original = persist_event(
        seats_available=initial, starts_at=datetime(2000, 1, 1, tzinfo=timezone.utc)
    )
    response = creation_client.post(
        f"/api/events/{original['id']}/add-seats", json={"seats": quantity}, headers=admin_headers
    )
    assert response.status_code == 200
    assert response.json()["seats_available"] == initial + quantity
    with create_session_factory(database_engine)() as observer:
        stored = observer.get(Event, original["id"])
        assert stored.seats_available == initial + quantity
        for field, value in original.items():
            if field != "seats_available":
                assert getattr(stored, field) == value
    assert_connections_released(creation_client)


@pytest.mark.parametrize("payload", [
    {}, {"seats": -1}, {"seats": 0}, {"seats": True}, {"seats": 1.5},
    {"seats": 2147483648}, {"seats": "2"}, {"seats": 1, "seats_available": 0},
])
def test_addition_rejects_invalid_quantities_without_changing_availability(
    creation_client, admin_headers, persist_event, database_engine, payload,
):
    original = persist_event(seats_available=5)
    response = creation_client.post(
        f"/api/events/{original['id']}/add-seats", json=payload, headers=admin_headers
    )
    assert response.status_code == 422
    with create_session_factory(database_engine)() as observer:
        assert observer.get(Event, original["id"]).seats_available == 5
    assert_connections_released(creation_client)


def test_addition_prevents_integer_overflow(creation_client, admin_headers, persist_event, database_engine):
    original = persist_event(seats_available=2147483647)
    response = creation_client.post(
        f"/api/events/{original['id']}/add-seats", json={"seats": 1}, headers=admin_headers
    )
    assert response.status_code == 409
    assert response.json() == {"detail": "Seat availability exceeds the supported limit."}
    with create_session_factory(database_engine)() as observer:
        assert observer.get(Event, original["id"]).seats_available == 2147483647
    assert_connections_released(creation_client)


def test_addition_to_missing_event_returns_404(creation_client, admin_headers):
    response = creation_client.post(
        "/api/events/999999999/add-seats", json={"seats": 1}, headers=admin_headers
    )
    assert response.status_code == 404
    assert response.json() == {"detail": "Event not found."}


@pytest.mark.parametrize("access", ["customer", "missing"])
def test_seat_addition_is_administrator_only(
    creation_client, persist_user, signing_secret, persist_event, database_engine, access,
):
    original = persist_event()
    headers = {}
    if access == "customer":
        user = persist_user("customer")
        token = create_access_token(user["id"], signing_secret=signing_secret.get_secret_value())
        headers = {"Authorization": f"Bearer {token}"}
    response = creation_client.post(
        f"/api/events/{original['id']}/add-seats", json={"seats": 2}, headers=headers
    )
    assert response.status_code == (403 if access == "customer" else 401)
    with create_session_factory(database_engine)() as observer:
        assert observer.get(Event, original["id"]).seats_available == original["seats_available"]
    assert_connections_released(creation_client)


def test_addition_failure_rolls_back_and_releases_connections(
    creation_client, admin_headers, persist_event, database_engine,
):
    original = persist_event(seats_available=5)
    observed = []

    def fail_commit(session):
        observed.append(session.get(Event, original["id"]).seats_available)
        session.execute(text("SELECT 1 / 0"))

    event.listen(Session, "before_commit", fail_commit)
    try:
        response = creation_client.post(
            f"/api/events/{original['id']}/add-seats", json={"seats": 3}, headers=admin_headers
        )
    finally:
        event.remove(Session, "before_commit", fail_commit)
    assert response.status_code == 500
    assert response.json() == {"detail": "Unable to add seats."}
    assert observed == [8]
    with create_session_factory(database_engine)() as observer:
        assert observer.get(Event, original["id"]).seats_available == 5
    assert_connections_released(creation_client)


@pytest.mark.parametrize("other_operation", ["addition", "metadata"])
def test_seat_addition_preserves_concurrent_increments_and_metadata_changes(
    database_engine, persist_event, event_payload, other_operation,
):
    from app.services.events import add_seats, update_event

    original = persist_event(seats_available=10)
    factory = create_session_factory(database_engine)

    def first():
        return add_seats(factory, original["id"], seats=2)

    def second():
        if other_operation == "addition":
            return add_seats(factory, original["id"], seats=3)
        values = service_values(event_payload)
        values.pop("seats_available")
        return update_event(factory, original["id"], **(values | {"name": "Concurrent metadata"}))

    results = run_contending_updates(database_engine, first, second)
    assert all(result["id"] == original["id"] for result in results)
    with factory() as observer:
        stored = observer.get(Event, original["id"])
        assert stored.seats_available == (15 if other_operation == "addition" else 12)
        if other_operation == "metadata":
            assert stored.name == "Concurrent metadata"
    assert database_engine.pool.checkedout() == 0
