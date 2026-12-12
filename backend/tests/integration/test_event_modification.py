import pytest
from sqlalchemy import event, select, text
from sqlalchemy.orm import Session

from app.core.database import create_session_factory
from app.core.security import create_access_token
from app.models import Event
from tests.integration.event_concurrency import run_contending_updates
from tests.integration.test_event_listing import (
    admin_headers, admin_identity, assert_connections_released, creation_client,
    creation_data_cleanup, event_payload, persist_event, persist_user, signing_secret,
)
from tests.integration.test_event_creation import service_values


pytestmark = pytest.mark.usefixtures("user_migrations")


@pytest.fixture
def metadata_payload(event_payload):
    return {key: value for key, value in event_payload.items() if key != "seats_available"}


def test_admin_can_replace_metadata_without_changing_seats(
    creation_client, admin_headers, persist_event, metadata_payload, database_engine,
):
    stored = persist_event(seats_available=13)
    metadata_payload.update(
        event_code=f" \t{metadata_payload['event_code']} \n", name="Changed name",
        venue="Changed venue", category="sports", starts_at="2000-01-15T00:00:00Z",
        ticket_price="0.00",
    )
    response = creation_client.put(
        f"/api/events/{stored['id']}", json=metadata_payload, headers=admin_headers
    )
    assert response.status_code == 200
    body = response.json()
    assert body["id"] == stored["id"] and body["seats_available"] == 13
    assert body["event_code"] == metadata_payload["event_code"].strip()
    assert body["ticket_price"] == "0.00"
    with create_session_factory(database_engine)() as observer:
        updated = observer.get(Event, stored["id"])
        for field in ("name", "venue", "category"):
            assert body[field] == metadata_payload[field] == getattr(updated, field)
        assert updated.seats_available == 13
        assert updated.starts_at.year == 2000
    assert_connections_released(creation_client)


@pytest.mark.parametrize("change", [
    {"seats_available": 0}, {"id": 42}, {"ticket_price": "1.001"},
    {"starts_at": "2027-01-15T00:00:00"}, {"name": " \t"},
])
def test_update_rejects_seat_replacement_and_invalid_metadata(
    creation_client, admin_headers, persist_event, metadata_payload, change, database_engine,
):
    stored = persist_event()
    response = creation_client.put(
        f"/api/events/{stored['id']}", json=metadata_payload | change, headers=admin_headers
    )
    assert response.status_code == 422
    with create_session_factory(database_engine)() as observer:
        unchanged = observer.get(Event, stored["id"])
        for field, value in stored.items():
            assert getattr(unchanged, field) == value
    assert_connections_released(creation_client)


def test_put_requires_complete_metadata(creation_client, admin_headers, persist_event, metadata_payload):
    stored = persist_event()
    metadata_payload.pop("venue")
    response = creation_client.put(
        f"/api/events/{stored['id']}", json=metadata_payload, headers=admin_headers
    )
    assert response.status_code == 422


def test_update_missing_event_returns_404(creation_client, admin_headers, metadata_payload):
    response = creation_client.put("/api/events/999999999", json=metadata_payload, headers=admin_headers)
    assert response.status_code == 404
    assert response.json() == {"detail": "Event not found."}


@pytest.mark.parametrize("access", ["customer", "missing"])
def test_update_is_administrator_only(
    creation_client, persist_user, signing_secret, persist_event, metadata_payload, access,
):
    stored = persist_event()
    headers = {}
    if access == "customer":
        user = persist_user("customer")
        token = create_access_token(user["id"], signing_secret=signing_secret.get_secret_value())
        headers = {"Authorization": f"Bearer {token}"}
    response = creation_client.put(f"/api/events/{stored['id']}", json=metadata_payload, headers=headers)
    assert response.status_code == (403 if access == "customer" else 401)
    assert_connections_released(creation_client)


def test_update_duplicate_code_rolls_back_all_metadata(
    creation_client, admin_headers, persist_event, metadata_payload, database_engine,
):
    first, second = persist_event(), persist_event()
    response = creation_client.put(
        f"/api/events/{first['id']}",
        json=metadata_payload | {"event_code": f" {second['event_code']} "}, headers=admin_headers,
    )
    assert response.status_code == 409
    assert response.json() == {"detail": "An event with this code already exists."}
    with create_session_factory(database_engine)() as observer:
        for original in (first, second):
            stored = observer.get(Event, original["id"])
            assert all(getattr(stored, field) == value for field, value in original.items())
    assert_connections_released(creation_client)


def test_update_failure_rolls_back_and_releases_connections(
    creation_client, admin_headers, persist_event, metadata_payload, database_engine,
):
    original = persist_event()
    observed = []

    def fail_commit(session):
        changed = session.get(Event, original["id"])
        observed.append(changed.name)
        session.execute(text("SELECT 1 / 0"))

    event.listen(Session, "before_commit", fail_commit)
    try:
        response = creation_client.put(
            f"/api/events/{original['id']}", json=metadata_payload | {"name": "New value"},
            headers=admin_headers,
        )
    finally:
        event.remove(Session, "before_commit", fail_commit)
    assert response.status_code == 500
    assert response.json() == {"detail": "Unable to update event."}
    assert observed == ["New value"]
    with create_session_factory(database_engine)() as observer:
        stored = observer.get(Event, original["id"])
        assert all(getattr(stored, field) == value for field, value in original.items())
    assert_connections_released(creation_client)


def test_concurrent_updates_preserve_unique_event_codes(database_engine, persist_event, event_payload):
    from app.services.events import DuplicateEventCodeError, update_event

    first, second = persist_event(), persist_event()
    factory = create_session_factory(database_engine)
    values = service_values(event_payload)
    values.pop("seats_available")

    def change(identifier):
        try:
            return "updated", update_event(factory, identifier, **values)
        except DuplicateEventCodeError:
            return "duplicate", None

    outcomes = run_contending_updates(
        database_engine, lambda: change(first["id"]), lambda: change(second["id"])
    )
    assert sorted(status for status, result in outcomes) == ["duplicate", "updated"]
    with factory() as observer:
        matching = observer.scalars(select(Event).where(Event.event_code == values["event_code"])).all()
        assert len(matching) == 1
        assert matching[0].id == next(result["id"] for status, result in outcomes if status == "updated")
    assert database_engine.pool.checkedout() == 0
