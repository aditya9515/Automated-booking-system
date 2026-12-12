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
from sqlalchemy import delete, select, update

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
def persisted_users(database_engine):
    created_ids = []

    def persist(role):
        with create_session_factory(database_engine).begin() as session:
            user = create_user(
                session,
                email=f"admin-authorization-{uuid4().hex}@example.com",
                password_hash=hash_password("Synthetic-authorization-password!"),
                role=role,
            )
            created_ids.append(user.id)
            return {"id": user.id, "password_hash": user.password_hash}

    try:
        yield persist
    finally:
        if created_ids:
            with database_engine.begin() as connection:
                connection.execute(delete(User).where(User.id.in_(created_ids)))


@pytest.fixture
def admin_client(test_database_url, signing_secret, monkeypatch):
    monkeypatch.setenv(
        "DATABASE_URL", test_database_url.render_as_string(hide_password=False)
    )
    monkeypatch.setenv("JWT_SIGNING_SECRET", signing_secret.get_secret_value())

    @contextmanager
    def open_client():
        # Keep missing behavior inside test execution rather than fixture setup.
        from app.dependencies import require_admin

        app = FastAPI(lifespan=main.lifespan)
        app.state.handled = []
        app.state.connections_at_handler = []

        @app.get("/_test/admin")
        def admin(identity: Annotated[dict, Depends(require_admin)]):
            app.state.handled.append(identity)
            engine = app.state.database_engine
            app.state.connections_at_handler.append(
                engine.pool.checkedout() if engine is not None else 0
            )
            return identity

        with TestClient(app, raise_server_exceptions=False) as client:
            yield client

    return open_client


def assert_authentication_rejected(response):
    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid authentication credentials."}
    assert response.headers["www-authenticate"] == "Bearer"


@pytest.mark.parametrize(
    ("role", "expected_status"), [("admin", 200), ("customer", 403)]
)
def test_administrator_access_uses_the_authenticated_database_role_and_releases_sessions(
    admin_client, persisted_users, signing_secret, role, expected_status, caplog
):
    user = persisted_users(role)
    token = create_access_token(
        user["id"], signing_secret=signing_secret.get_secret_value()
    )
    with admin_client() as client:
        response = client.get(
            "/_test/admin", headers={"Authorization": f"Bearer {token}"}
        )

        assert response.status_code == expected_status
        if role == "admin":
            assert response.json() == {"id": user["id"], "role": "admin"}
            assert client.app.state.handled == [response.json()]
            assert client.app.state.connections_at_handler == [0]
        else:
            assert response.json() == {"detail": "Administrator access required."}
            assert "www-authenticate" not in response.headers
            assert client.app.state.handled == []
        assert client.app.state.database_engine.pool.checkedout() == 0
    for sensitive_value in (token, signing_secret.get_secret_value(), user["password_hash"]):
        assert sensitive_value not in response.text + caplog.text


@pytest.mark.parametrize("invalidity", ["missing", "malformed", "wrong-key"])
def test_administrator_dependency_preserves_authentication_401_and_bearer_challenge(
    admin_client, persisted_users, signing_secret, invalidity, caplog
):
    user = persisted_users("admin")
    token = None
    if invalidity == "malformed":
        token = "synthetic-malformed-token"
    elif invalidity == "wrong-key":
        token = create_access_token(user["id"], signing_secret=secrets.token_hex(32))
    headers = {} if token is None else {"Authorization": f"Bearer {token}"}
    with admin_client() as client:
        response = client.get("/_test/admin", headers=headers)

        assert_authentication_rejected(response)
        assert client.app.state.handled == []
        assert client.app.state.database_engine is None
    for sensitive_value in (token, signing_secret.get_secret_value(), user["password_hash"]):
        if sensitive_value:
            assert sensitive_value not in response.text + caplog.text


def test_customer_cannot_gain_admin_access_through_claims_query_parameters_or_headers(
    admin_client, persisted_users, signing_secret, database_engine
):
    customer = persisted_users("customer")
    administrator = persisted_users("admin")
    token = jwt.encode(
        {
            "sub": str(customer["id"]),
            "exp": datetime.now(timezone.utc) + timedelta(minutes=30),
            "role": "admin",
            "user_id": administrator["id"],
        },
        signing_secret.get_secret_value(), algorithm="HS256",
    )
    with admin_client() as client:
        response = client.get(
            "/_test/admin",
            params={"role": "admin", "user_id": administrator["id"]},
            headers={
                "Authorization": f"Bearer {token}",
                "X-Role": "admin",
                "X-User-Id": str(administrator["id"]),
            },
        )

        assert response.status_code == 403
        assert response.json() == {"detail": "Administrator access required."}
        assert "www-authenticate" not in response.headers
        assert client.app.state.handled == []
        assert client.app.state.database_engine.pool.checkedout() == 0
    with database_engine.connect() as connection:
        assert connection.scalar(
            select(User.role).where(User.id == customer["id"])
        ) == "customer"


def test_role_changes_apply_to_administrator_access_without_reissuing_the_token(
    admin_client, persisted_users, signing_secret, database_engine
):
    user = persisted_users("admin")
    token = create_access_token(
        user["id"], signing_secret=signing_secret.get_secret_value()
    )
    with admin_client() as client:
        for role, expected_status in [("admin", 200), ("customer", 403), ("admin", 200)]:
            with database_engine.begin() as connection:
                connection.execute(
                    update(User).where(User.id == user["id"]).values(role=role)
                )

            response = client.get(
                "/_test/admin", headers={"Authorization": f"Bearer {token}"}
            )

            assert response.status_code == expected_status
            assert client.app.state.database_engine.pool.checkedout() == 0
        assert client.app.state.handled == [{"id": user["id"], "role": "admin"}] * 2
        assert client.app.state.connections_at_handler == [0, 0]


def test_deleted_administrator_is_unauthenticated_rather_than_forbidden(
    admin_client, persisted_users, signing_secret, database_engine
):
    user = persisted_users("admin")
    token = create_access_token(
        user["id"], signing_secret=signing_secret.get_secret_value()
    )
    headers = {"Authorization": f"Bearer {token}"}
    with admin_client() as client:
        assert client.get("/_test/admin", headers=headers).status_code == 200
        with database_engine.begin() as connection:
            connection.execute(delete(User).where(User.id == user["id"]))

        response = client.get("/_test/admin", headers=headers)

        assert_authentication_rejected(response)
        assert len(client.app.state.handled) == 1
        assert client.app.state.database_engine.pool.checkedout() == 0


def test_authorization_reuses_the_current_user_dependency_without_database_or_jwt_work(
    admin_client, monkeypatch
):
    from app.dependencies import get_current_user

    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("JWT_SIGNING_SECRET", raising=False)
    calls = []
    identity = {"id": 123, "role": "admin"}

    def authenticated_identity():
        calls.append(True)
        return identity

    with admin_client() as client:
        client.app.dependency_overrides[get_current_user] = authenticated_identity

        response = client.get("/_test/admin")

        assert response.status_code == 200
        assert response.json() == identity
        assert calls == [True]
        assert client.app.state.database_engine is None
