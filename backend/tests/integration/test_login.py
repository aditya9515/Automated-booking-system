from datetime import datetime, timezone
import logging
import secrets
import unicodedata
from uuid import uuid4

from fastapi.testclient import TestClient
from pydantic import SecretStr
import pytest
from sqlalchemy import delete, event, select, text

from app import main
from app.core.database import create_session_factory
from app.core.security import hash_password
from app.models import User
from app.repositories.users import create_user


pytestmark = pytest.mark.usefixtures("user_migrations")
MISSING = object()


@pytest.fixture
def signing_secret():
    return SecretStr(secrets.token_hex(32))


@pytest.fixture
def login_client(test_database_url, signing_secret, monkeypatch):
    monkeypatch.setenv(
        "DATABASE_URL", test_database_url.render_as_string(hide_password=False)
    )
    monkeypatch.setenv("JWT_SIGNING_SECRET", signing_secret.get_secret_value())
    with TestClient(main.app, raise_server_exceptions=False) as client:
        yield client


@pytest.fixture
def persisted_users(database_engine):
    created_ids = []

    def persist(password, *, stored_hash=None):
        email = f"login-{uuid4().hex}@example.com"
        password_hash = stored_hash if stored_hash is not None else hash_password(password)
        with create_session_factory(database_engine).begin() as session:
            user = create_user(
                session, email=email, password_hash=password_hash, role="customer"
            )
            user_id = user.id
            created_ids.append(user_id)
        return {"id": user_id, "email": email, "password_hash": password_hash}

    try:
        yield persist
    finally:
        if created_ids:
            with database_engine.begin() as connection:
                connection.execute(delete(User).where(User.id.in_(created_ids)))


def decode_issued_token(token, secret):
    import jwt

    assert jwt.get_unverified_header(token)["alg"] == "HS256"
    return jwt.decode(
        token, secret, algorithms=["HS256"], options={"require": ["sub", "exp"]}
    )


@pytest.mark.parametrize(
    "password",
    [
        "Synthetic-login-password!",
        " \tSynthetic-cafe\u0301-login-password! \n",
        "legacy-short",
        "x" * 129,
    ],
    ids=[
        "registered-credential",
        "unchanged-whitespace-unicode",
        "legacy-short",
        "legacy-long",
    ],
)
def test_login_issues_a_safe_token_for_the_persisted_user_without_creation_policy(
    login_client, persisted_users, signing_secret, password, database_engine, caplog
):
    caplog.set_level(logging.DEBUG)
    user = persisted_users(password)
    before = int(datetime.now(timezone.utc).timestamp())
    response = login_client.post(
        "/api/auth/login",
        json={"email": f" \t{user['email'].upper()} \n", "password": password},
    )
    after = int(datetime.now(timezone.utc).timestamp())

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"access_token", "token_type"}
    assert body["token_type"] == "bearer"
    claims = decode_issued_token(body["access_token"], signing_secret.get_secret_value())
    assert set(claims) == {"sub", "exp"}
    assert claims["sub"] == str(user["id"])
    assert type(claims["exp"]) is int
    assert before + 1800 <= claims["exp"] <= after + 1800
    for sensitive_value in (
        password, user["password_hash"], signing_secret.get_secret_value()
    ):
        assert sensitive_value not in response.text + caplog.text
    assert body["access_token"] not in caplog.text
    with database_engine.connect() as connection:
        assert connection.scalar(
            select(User.password_hash).where(User.id == user["id"])
        ) == user["password_hash"]


@pytest.mark.parametrize(
    "failure",
    [
        "incorrect", "nonexistent", "case-changed", "whitespace-stripped",
        "unicode-normalized", "malformed-stored-hash",
    ],
)
def test_failed_login_returns_the_same_generic_error_without_credential_exposure(
    login_client, persisted_users, signing_secret, database_engine, failure, caplog
):
    caplog.set_level(logging.DEBUG)
    password = " \tSynthetic-cafe\u0301-login-password! \n"
    user = persisted_users(
        password,
        stored_hash=(
            "synthetic-invalid-stored-hash"
            if failure == "malformed-stored-hash" else None
        ),
    )
    email, candidate = user["email"], password
    if failure == "incorrect":
        candidate = "Synthetic-wrong-login-password!"
    elif failure == "nonexistent":
        email = f"absent-{uuid4().hex}@example.com"
    elif failure == "case-changed":
        candidate = password.lower()
    elif failure == "whitespace-stripped":
        candidate = password.strip()
    elif failure == "unicode-normalized":
        candidate = unicodedata.normalize("NFC", password)

    response = login_client.post(
        "/api/auth/login", json={"email": email, "password": candidate}
    )

    assert response.status_code == 401
    assert response.json() == {"detail": "Invalid email or password."}
    assert response.headers["www-authenticate"] == "Bearer"
    for sensitive_value in (
        candidate, user["password_hash"], signing_secret.get_secret_value()
    ):
        assert sensitive_value not in response.text + caplog.text
    with database_engine.connect() as connection:
        assert connection.scalar(
            select(User.password_hash).where(User.id == user["id"])
        ) == user["password_hash"]


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("email", MISSING), ("email", "not-an-email"), ("password", MISSING),
        ("password", None), ("password", 123456789012345), ("user_id", 123),
        ("role", "admin"), ("exp", 9999999999),
    ],
    ids=[
        "missing-email", "invalid-email", "missing-password", "null-password",
        "numeric-password", "client-identity", "client-role", "client-expiration",
    ],
)
def test_login_validation_errors_are_redacted_and_client_claims_are_rejected(
    login_client, signing_secret, field, value, caplog
):
    caplog.set_level(logging.DEBUG)
    password = "Synthetic-validation-password!"
    payload = {"email": "synthetic@example.com", "password": password}
    if value is MISSING:
        payload.pop(field)
    else:
        payload[field] = value
    response = login_client.post("/api/auth/login", json=payload)

    assert response.status_code == 422
    errors = response.json()["detail"]
    assert isinstance(errors, list) and errors
    assert any(item["loc"] == ["body", field] for item in errors)
    assert all(set(item) == {"loc", "msg", "type"} for item in errors)
    assert password not in response.text + caplog.text
    assert signing_secret.get_secret_value() not in response.text + caplog.text


@pytest.mark.parametrize(
    "secret", [None, "synthetic-short-key"], ids=["missing", "undersized"]
)
def test_login_fails_safely_when_signing_configuration_is_invalid(
    login_client, persisted_users, monkeypatch, secret, caplog
):
    caplog.set_level(logging.DEBUG)
    password = "Synthetic-configuration-password!"
    user = persisted_users(password)
    if secret is None:
        monkeypatch.delenv("JWT_SIGNING_SECRET", raising=False)
    else:
        monkeypatch.setenv("JWT_SIGNING_SECRET", secret)

    response = login_client.post(
        "/api/auth/login", json={"email": user["email"], "password": password}
    )

    assert response.status_code == 500
    assert response.json() == {"detail": "Unable to log in."}
    for sensitive_value in (password, user["password_hash"], secret):
        if sensitive_value:
            assert sensitive_value not in response.text + caplog.text


def test_user_repository_reads_by_email_and_returns_none_for_missing_accounts(
    database_engine, persisted_users
):
    from app.repositories.users import get_user_by_email

    user = persisted_users("Synthetic-repository-password!")
    with create_session_factory(database_engine)() as session:
        found = get_user_by_email(session, email=user["email"])
        assert found.id == user["id"]
        assert found.password_hash == user["password_hash"]
        assert get_user_by_email(session, email=f"absent-{uuid4().hex}@example.com") is None


def test_authentication_returns_identity_without_committing_or_retaining_a_session(
    database_engine, persisted_users
):
    from app.services.auth import authenticate_user

    password = "Synthetic-read-scope-password!"
    user = persisted_users(password)
    factory = create_session_factory(database_engine)
    commits = []

    def record_commit(session):
        commits.append(True)

    event.listen(factory, "after_commit", record_commit)
    try:
        assert authenticate_user(
            factory, email=user["email"], password=password
        ) == user["id"]
        assert commits == []
        assert database_engine.pool.checkedout() == 0
    finally:
        event.remove(factory, "after_commit", record_commit)
    with factory.begin() as session:
        assert session.scalar(text("SELECT 1")) == 1


def test_login_returns_documented_json_error_for_unsupported_signing_key(
    login_client, persisted_users, monkeypatch, caplog
):
    caplog.set_level(logging.DEBUG)
    password = "Synthetic-unsupported-key-password!"
    user = persisted_users(password)
    unsupported_key = SecretStr(
        "-----BEGIN PUBLIC KEY-----\n"
        "synthetic-invalid-key-material\n"
        "-----END PUBLIC KEY-----"
    )
    monkeypatch.setenv("JWT_SIGNING_SECRET", unsupported_key.get_secret_value())

    response = login_client.post(
        "/api/auth/login", json={"email": user["email"], "password": password}
    )

    assert response.status_code == 500
    assert "www-authenticate" not in response.headers
    assert login_client.app.state.database_engine.pool.checkedout() == 0
    for sensitive_value in (password, user["password_hash"], unsupported_key.get_secret_value()):
        assert sensitive_value not in response.text + caplog.text
    assert response.headers["content-type"].split(";", 1)[0] == "application/json"
    assert response.json() == {"detail": "Unable to log in."}
