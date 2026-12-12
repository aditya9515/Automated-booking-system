import pytest
from sqlalchemy import event, text
from sqlalchemy.orm import Session

from app.core.database import create_session_factory
from app.core.security import create_access_token
from app.models import Event
from tests.integration.test_event_listing import (
    admin_headers, admin_identity, assert_connections_released, creation_client,
    creation_data_cleanup, event_payload, persist_event, persist_user, signing_secret,
)


pytestmark = pytest.mark.usefixtures("user_migrations")


def test_admin_deletes_an_event_and_repeat_delete_returns_404(
    creation_client, admin_headers, persist_event, database_engine,
):
    original = persist_event()
    response = creation_client.delete(f"/api/events/{original['id']}", headers=admin_headers)
    assert response.status_code == 204 and response.content == b""
    with create_session_factory(database_engine)() as observer:
        assert observer.get(Event, original["id"]) is None
    repeated = creation_client.delete(f"/api/events/{original['id']}", headers=admin_headers)
    assert repeated.status_code == 404
    assert repeated.json() == {"detail": "Event not found."}
    assert_connections_released(creation_client)


@pytest.mark.parametrize("access", ["customer", "missing"])
def test_deletion_is_administrator_only(
    creation_client, persist_user, signing_secret, persist_event, database_engine, access,
):
    original = persist_event()
    headers = {}
    if access == "customer":
        user = persist_user("customer")
        token = create_access_token(user["id"], signing_secret=signing_secret.get_secret_value())
        headers = {"Authorization": f"Bearer {token}"}
    response = creation_client.delete(f"/api/events/{original['id']}", headers=headers)
    assert response.status_code == (403 if access == "customer" else 401)
    with create_session_factory(database_engine)() as observer:
        assert observer.get(Event, original["id"]) is not None
    assert_connections_released(creation_client)


def test_deletion_failure_restores_the_event_and_releases_connections(
    creation_client, admin_headers, persist_event, database_engine,
):
    original = persist_event()
    deleted_before_failure = []

    def fail_commit(session):
        deleted_before_failure.append(session.get(Event, original["id"]) is None)
        session.execute(text("SELECT 1 / 0"))

    event.listen(Session, "before_commit", fail_commit)
    try:
        response = creation_client.delete(f"/api/events/{original['id']}", headers=admin_headers)
    finally:
        event.remove(Session, "before_commit", fail_commit)
    assert response.status_code == 500
    assert response.json() == {"detail": "Unable to delete event."}
    assert deleted_before_failure == [True]
    with create_session_factory(database_engine)() as observer:
        stored = observer.get(Event, original["id"])
        assert all(getattr(stored, field) == value for field, value in original.items())
    assert_connections_released(creation_client)
