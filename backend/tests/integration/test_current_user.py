from contextlib import contextmanager
from datetime import datetime, timedelta, timezone
import logging
import secrets
from typing import Annotated
from uuid import uuid4

from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
import jwt
from pydantic import SecretStr
import pytest
from sqlalchemy import delete, event, select, text, update

from app import main
from app.core.database import create_session_factory
from app.core.security import create_access_token, hash_password
from app.models import User
from app.repositories.users import create_user


pytestmark = pytest.mark.usefixtures("user_migrations")


@pytest.fixture
def signing_secret(caplog):
    caplog.set_level(logging.DEBUG)
    return SecretStr(secrets.token_hex(32))


@pytest.fixture
def persisted_user(database_engine):
    with create_session_factory(database_engine).begin() as session:
        user = create_user(
            session,
            email=f"current-user-{uuid4().hex}@example.com",
            password_hash=hash_password("Synthetic-current-user-password!"),
            role="customer",
        )
        result = {"id": user.id, "password_hash": user.password_hash}
    try:
        yield result
    finally:
        with database_engine.begin() as connection:
            connection.execute(delete(User).where(User.id == result["id"]))


@pytest.fixture
def protected_client(test_database_url, signing_secret, monkeypatch):
    monkeypatch.setenv(
        "DATABASE_URL", test_database_url.render_as_string(hide_password=False)
    )
    monkeypatch.setenv("JWT_SIGNING_SECRET", signing_secret.get_secret_value())

    @contextmanager
    def open_client():
        # Import at test invocation so missing behavior fails in RED, not collection.
        from app.dependencies import get_current_user

        app = FastAPI(lifespan=main.lifespan)

        @app.get("/_test/protected")
        def protected(identity: Annotated[dict, Depends(get_current_user)]):
            return identity

        with TestClient(app, raise_server_exceptions=False) as client:
            yield client

    return open_client


def assert_unauthenticated(response, signing_secret, caplog, token=None):
    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid authentication credentials."}
    assert response.headers["www-authenticate"] == "Bearer"
    output = response.text + caplog.text
    assert signing_secret.get_secret_value() not in output
    if token:
        assert token not in output


@pytest.mark.parametrize("scheme", ["Bearer", "bearer"])
def test_bearer_authentication_returns_only_persisted_identity_and_role(
    protected_client, persisted_user, signing_secret, scheme, caplog
):
    token = create_access_token(
        persisted_user["id"], signing_secret=signing_secret.get_secret_value()
    )
    with protected_client() as client:
        response = client.get(
            "/_test/protected", headers={"Authorization": f"{scheme} {token}"}
        )

        assert response.status_code == 200
        assert response.json() == {"id": persisted_user["id"], "role": "customer"}
        assert client.app.state.database_engine.pool.checkedout() == 0
    for sensitive_value in (
        token, signing_secret.get_secret_value(), persisted_user["password_hash"]
    ):
        assert sensitive_value not in response.text + caplog.text


@pytest.mark.parametrize(
    "header",
    [None, "", "Basic synthetic-credentials", "Bearer", "Bearer ", "Bearer a b"],
    ids=["missing", "empty", "wrong-scheme", "missing-token", "blank-token", "extra-value"],
)
def test_missing_or_invalid_authorization_headers_return_the_same_bearer_401(
    protected_client, signing_secret, header, caplog
):
    headers = {} if header is None else {"Authorization": header}
    with protected_client() as client:
        response = client.get("/_test/protected", headers=headers)

    assert_unauthenticated(response, signing_secret, caplog)


@pytest.mark.parametrize(
    "invalidity", ["expired", "malformed", "wrong-key", "invalid-subject"]
)
def test_token_validation_failures_are_generic_http_401_responses(
    protected_client, persisted_user, signing_secret, invalidity, caplog
):
    claims = {
        "sub": str(persisted_user["id"]),
        "exp": datetime.now(timezone.utc) + timedelta(minutes=30),
    }
    key = signing_secret.get_secret_value()
    if invalidity == "expired":
        claims["exp"] = datetime.now(timezone.utc) - timedelta(minutes=1)
    elif invalidity == "wrong-key":
        key = secrets.token_hex(32)
    elif invalidity == "invalid-subject":
        claims["sub"] = "not-a-user-id"
    token = (
        "synthetic-malformed-token" if invalidity == "malformed"
        else jwt.encode(claims, key, algorithm="HS256")
    )
    with protected_client() as client:
        response = client.get(
            "/_test/protected", headers={"Authorization": f"Bearer {token}"}
        )

    assert_unauthenticated(response, signing_secret, caplog, token)


def test_a_valid_token_is_rejected_after_its_user_is_deleted(
    protected_client, persisted_user, signing_secret, database_engine, caplog
):
    token = create_access_token(
        persisted_user["id"], signing_secret=signing_secret.get_secret_value()
    )
    headers = {"Authorization": f"Bearer {token}"}
    with protected_client() as client:
        assert client.get("/_test/protected", headers=headers).status_code == 200
        with database_engine.begin() as connection:
            connection.execute(delete(User).where(User.id == persisted_user["id"]))

        response = client.get("/_test/protected", headers=headers)

        assert_unauthenticated(response, signing_secret, caplog, token)
        assert client.app.state.database_engine.pool.checkedout() == 0


def test_identity_ignores_token_role_and_uses_current_postgresql_role_each_time(
    protected_client, persisted_user, signing_secret, database_engine
):
    token = jwt.encode(
        {
            "sub": str(persisted_user["id"]),
            "exp": datetime.now(timezone.utc) + timedelta(minutes=30),
            "role": "admin",
            "user_id": persisted_user["id"] + 1,
        },
        signing_secret.get_secret_value(), algorithm="HS256",
    )
    with protected_client() as client:
        for role in ["customer", "admin", "customer"]:
            with database_engine.begin() as connection:
                connection.execute(
                    update(User).where(User.id == persisted_user["id"]).values(role=role)
                )

            response = client.get(
                "/_test/protected", headers={"Authorization": f"Bearer {token}"}
            )

            assert response.status_code == 200
            assert response.json() == {"id": persisted_user["id"], "role": role}


def test_user_repository_looks_up_identity_by_primary_key_and_handles_missing_users(
    database_engine, persisted_user
):
    from app.repositories.users import get_user_by_id

    with create_session_factory(database_engine)() as session:
        found = get_user_by_id(session, user_id=persisted_user["id"])
        assert found.id == persisted_user["id"]
        assert found.role == "customer"
        assert get_user_by_id(session, user_id=-1) is None


def test_authentication_reads_are_independent_and_do_not_commit_service_writes(
    protected_client, persisted_user, signing_secret, database_engine
):
    token = create_access_token(
        persisted_user["id"], signing_secret=signing_secret.get_secret_value()
    )
    headers = {"Authorization": f"Bearer {token}"}
    with protected_client() as client:
        assert client.get("/_test/protected", headers=headers).status_code == 200
        engine = client.app.state.database_engine
        factory = client.app.state.session_factory
        commits, read_backend_ids = [], []

        def record_commit(session):
            commits.append(True)

        def record_read(connection, cursor, statement, parameters, context, executemany):
            if "from users" in statement.lower():
                read_backend_ids.append(
                    connection.connection.driver_connection.info.backend_pid
                )

        event.listen(factory, "after_commit", record_commit)
        event.listen(engine, "before_cursor_execute", record_read)
        try:
            with pytest.raises(RuntimeError, match="Synthetic service rollback"):
                with factory.begin() as write_session:
                    write_session.execute(
                        update(User).where(User.id == persisted_user["id"]).values(role="admin")
                    )
                    write_backend_id = write_session.scalar(text("SELECT pg_backend_pid()"))

                    response = client.get("/_test/protected", headers=headers)

                    assert response.status_code == 200
                    assert response.json() == {"id": persisted_user["id"], "role": "customer"}
                    assert read_backend_ids and set(read_backend_ids) != {write_backend_id}
                    assert write_backend_id not in read_backend_ids
                    assert write_session.in_transaction()
                    assert engine.pool.checkedout() == 1
                    assert commits == []
                    raise RuntimeError("Synthetic service rollback")
            assert engine.pool.checkedout() == 0
        finally:
            event.remove(factory, "after_commit", record_commit)
            event.remove(engine, "before_cursor_execute", record_read)
    with database_engine.connect() as connection:
        assert connection.scalar(
            select(User.role).where(User.id == persisted_user["id"])
        ) == "customer"


def test_database_lookup_errors_release_authentication_resources_and_do_not_leak_details(
    protected_client, persisted_user, signing_secret, caplog
):
    token = create_access_token(
        persisted_user["id"], signing_secret=signing_secret.get_secret_value()
    )
    headers = {"Authorization": f"Bearer {token}"}
    with protected_client() as client:
        assert client.get("/_test/protected", headers=headers).status_code == 200
        engine = client.app.state.database_engine

        def fail_lookup(connection, cursor, statement, parameters, context, executemany):
            if "from users" in statement.lower():
                cursor.execute("SELECT 1 / 0")

        event.listen(engine, "before_cursor_execute", fail_lookup)
        try:
            response = client.get("/_test/protected", headers=headers)
            assert response.status_code == 500
            assert "division by zero" not in response.text
            assert "SELECT" not in response.text
            assert engine.pool.checkedout() == 0
            for sensitive_value in (
                token, signing_secret.get_secret_value(), persisted_user["password_hash"]
            ):
                assert sensitive_value not in response.text + caplog.text
        finally:
            event.remove(engine, "before_cursor_execute", fail_lookup)
        assert client.get("/_test/protected", headers=headers).status_code == 200
