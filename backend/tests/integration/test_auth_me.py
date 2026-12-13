import pytest
from sqlalchemy import event, update
from app.core.security import create_access_token
from app.models import User
from tests.integration.test_event_creation import (
    creation_client, creation_data_cleanup, persist_user, signing_secret,
)

pytestmark = pytest.mark.usefixtures("user_migrations")


def test_me_returns_only_current_database_identity_and_reuses_authentication(
    creation_client, persist_user, signing_secret, database_engine,
):
    user = persist_user("customer")
    token = create_access_token(user["id"], signing_secret=signing_secret.get_secret_value())
    headers = {"Authorization": "Bearer " + token}
    queries = []
    # Initialize the application-owned pool without adding a production test route.
    creation_client.get("/api/events", headers=headers)
    engine = creation_client.app.state.database_engine
    def record(connection, cursor, statement, parameters, context, many):
        if statement.lstrip().upper().startswith("SELECT") and "users" in statement:
            queries.append(statement)
    event.listen(engine, "before_cursor_execute", record)
    try:
        response = creation_client.get("/api/auth/me", headers=headers)
    finally:
        event.remove(engine, "before_cursor_execute", record)
    assert response.status_code == 200
    assert response.json() == {"id": user["id"], "role": "customer"}
    assert len(queries) == 1
    with database_engine.begin() as connection:
        connection.execute(update(User).where(User.id == user["id"]).values(role="admin"))
    assert creation_client.get("/api/auth/me", headers=headers).json() == {"id": user["id"], "role": "admin"}
    assert engine.pool.checkedout() == 0


@pytest.mark.parametrize("token", [None, "synthetic-invalid-token"])
def test_me_rejects_missing_or_invalid_authentication(creation_client, token):
    headers = {} if token is None else {"Authorization": "Bearer " + token}
    response = creation_client.get("/api/auth/me", headers=headers)
    assert response.status_code == 401
    assert response.headers["www-authenticate"] == "Bearer"
    assert response.json() == {"detail": "Invalid authentication credentials."}
