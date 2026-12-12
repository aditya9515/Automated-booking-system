import logging
import time
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Event
from uuid import uuid4

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import delete, event, func, select, text, update
from sqlalchemy.orm import Session
from sqlalchemy.sql.dml import Insert

from app import main
from app.core.database import create_session_factory
from app.core.security import hash_password, verify_password
from app.models import User


pytestmark = pytest.mark.usefixtures("user_migrations")
MISSING = object()


@pytest.fixture(autouse=True)
def registration_data_cleanup(database_engine):
    # Tests exclusively use the isolated database, serially; retain preexisting rows.
    with database_engine.connect() as connection:
        original_ids = connection.scalars(select(User.id)).all()
    try:
        yield
    finally:
        with database_engine.begin() as connection:
            statement = delete(User)
            if original_ids:
                statement = statement.where(User.id.not_in(original_ids))
            connection.execute(statement)


@pytest.fixture
def registration_payload():
    return {
        "email": f"registration-{uuid4().hex}@example.com",
        "password": "Synthetic-registration-password!",
    }


@pytest.fixture
def registration_client(test_database_url, monkeypatch):
    monkeypatch.setenv(
        "DATABASE_URL", test_database_url.render_as_string(hide_password=False)
    )
    with TestClient(main.app, raise_server_exceptions=False) as client:
        yield client


def assert_validation_error(response, field, password):
    assert response.status_code == 422
    errors = response.json()["detail"]
    assert isinstance(errors, list) and errors
    assert any(error["loc"] == ["body", field] for error in errors)
    for error in errors:
        assert set(error) == {"loc", "msg", "type"}
        assert error["msg"] and error["type"]
    if isinstance(password, str) and password:
        assert password not in response.text


@pytest.mark.parametrize(
    "password",
    [
        "x" * 15,
        "🔐" * 128,
        " \tSynthetic-cafe\u0301-registration-password! \n",
    ],
    ids=["minimum-length", "unicode-maximum-length", "unchanged-whitespace-unicode"],
)
def test_public_registration_persists_a_customer_with_a_hash_and_safe_response(
    registration_client, registration_payload, database_engine, password, caplog
):
    caplog.set_level(logging.DEBUG)
    canonical_email = registration_payload["email"]
    registration_payload.update(
        email=f" \t{canonical_email.upper()} \n", password=password
    )

    response = registration_client.post("/api/auth/register", json=registration_payload)

    assert response.status_code == 201
    body = response.json()
    assert set(body) == {"id", "email", "role"}
    assert type(body["id"]) is int and body["id"] > 0
    assert body["email"] == canonical_email
    assert body["role"] == "customer"
    with create_session_factory(database_engine)() as observer:
        user = observer.get(User, body["id"])
        assert user is not None
        assert user.email == canonical_email
        assert user.role == "customer"
        assert user.password_hash.startswith("$argon2id$")
        assert user.password_hash != password
        assert verify_password(password, user.password_hash) is True
        for sensitive_value in (password, user.password_hash):
            assert sensitive_value not in response.text + caplog.text


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("email", "not-an-email"),
        ("email", " \t"),
        ("email", MISSING),
        ("email", None),
        ("email", 123),
        ("password", MISSING),
        ("password", None),
        ("password", 123456789012345),
        ("password", "x" * 14),
        ("password", "x" * 129),
    ],
    ids=[
        "invalid-email",
        "blank-email",
        "missing-email",
        "null-email",
        "numeric-email",
        "missing-password",
        "null-password",
        "numeric-password",
        "short-password",
        "long-password",
    ],
)
def test_registration_rejects_invalid_input_without_persisting_or_echoing_password(
    registration_client, registration_payload, database_engine, field, value, caplog
):
    caplog.set_level(logging.DEBUG)
    with database_engine.connect() as connection:
        initial_count = connection.scalar(select(func.count()).select_from(User))
    if value is MISSING:
        registration_payload.pop(field)
    else:
        registration_payload[field] = value

    response = registration_client.post("/api/auth/register", json=registration_payload)

    password = registration_payload.get("password")
    assert_validation_error(response, field, password)
    if isinstance(password, str) and password:
        assert password not in caplog.text
    with database_engine.connect() as connection:
        assert connection.scalar(select(func.count()).select_from(User)) == initial_count


@pytest.mark.parametrize(
    ("field", "value"),
    [
        ("role", "admin"),
        ("role", "customer"),
        ("id", 42),
        ("password_hash", "synthetic-untrusted-hash"),
    ],
    ids=["admin-role", "customer-role", "client-identity", "client-hash"],
)
def test_registration_rejects_client_controlled_identity_roles_and_hashes(
    registration_client, registration_payload, database_engine, field, value
):
    registration_payload[field] = value
    response = registration_client.post("/api/auth/register", json=registration_payload)

    assert_validation_error(response, field, registration_payload["password"])
    if field == "password_hash":
        assert value not in response.text
    with database_engine.connect() as connection:
        assert connection.scalar(
            select(User.id).where(User.email == registration_payload["email"])
        ) is None


@pytest.mark.parametrize("variant", ["same", "case-and-whitespace"])
def test_duplicate_registration_returns_conflict_and_keeps_the_original_account(
    registration_client, registration_payload, database_engine, variant
):
    first_response = registration_client.post(
        "/api/auth/register", json=registration_payload
    )
    assert first_response.status_code == 201
    with database_engine.connect() as connection:
        original_hash = connection.scalar(
            select(User.password_hash).where(User.email == registration_payload["email"])
        )
    duplicate = registration_payload | {"password": "Synthetic-replacement-password!"}
    if variant == "case-and-whitespace":
        duplicate["email"] = f" \t{duplicate['email'].upper()} \n"

    response = registration_client.post("/api/auth/register", json=duplicate)

    assert response.status_code == 409
    assert response.json() == {"detail": "An account with this email already exists."}
    assert original_hash not in response.text
    assert duplicate["password"] not in response.text
    with create_session_factory(database_engine)() as observer:
        users = observer.scalars(
            select(User).where(User.email == registration_payload["email"])
        ).all()
        assert len(users) == 1
        assert users[0].id == first_response.json()["id"]
        assert users[0].password_hash == original_hash
        assert users[0].role == "customer"


def test_registration_database_failure_rolls_back_and_is_not_reported_as_duplicate(
    registration_client, registration_payload, database_engine, caplog
):
    caplog.set_level(logging.DEBUG)
    written_hashes = []

    def invalidate_inserted_user(session):
        session.flush()
        user = session.scalar(
            select(User).where(User.email == registration_payload["email"])
        )
        assert user is not None
        written_hashes.append(user.password_hash)
        session.execute(
            update(User)
            .where(User.id == user.id)
            .values(role="synthetic-invalid-role")
        )

    event.listen(Session, "before_commit", invalidate_inserted_user)
    try:
        response = registration_client.post(
            "/api/auth/register", json=registration_payload
        )
    finally:
        event.remove(Session, "before_commit", invalidate_inserted_user)

    assert response.status_code == 500
    assert response.json() == {"detail": "Unable to register user."}
    assert len(written_hashes) == 1
    for sensitive_value in (registration_payload["password"], *written_hashes):
        assert sensitive_value not in response.text + caplog.text
    with database_engine.connect() as connection:
        assert connection.scalar(
            select(User.id).where(User.email == registration_payload["email"])
        ) is None


def test_user_repository_does_not_commit_the_callers_transaction(
    database_engine, registration_payload
):
    from app.repositories.users import create_user

    factory = create_session_factory(database_engine)
    with factory() as writer, factory() as observer:
        assert writer.scalar(text("SELECT pg_backend_pid()")) != observer.scalar(
            text("SELECT pg_backend_pid()")
        )
        user = create_user(
            writer,
            email=registration_payload["email"],
            password_hash=hash_password(registration_payload["password"]),
            role="customer",
        )
        writer.flush()
        assert user.id is not None
        assert observer.scalar(
            select(User.id).where(User.email == registration_payload["email"])
        ) is None
        writer.rollback()
        assert observer.scalar(
            select(User.id).where(User.email == registration_payload["email"])
        ) is None


def test_concurrent_registration_waits_on_postgresql_and_creates_one_account(
    database_engine, registration_payload
):
    from app.services.auth import DuplicateEmailError, register_user

    factory = create_session_factory(database_engine)
    rendezvous = Barrier(2)
    first_inserted = Event()
    release_insert = Event()
    backend_ids = {}
    winner_ids = []

    def is_user_insert(context):
        return (
            context.compiled is not None
            and isinstance(context.compiled.statement, Insert)
            and context.compiled.statement.table.name == "users"
        )

    def coordinate_inserts(connection, cursor, statement, parameters, context, many):
        if is_user_insert(context):
            backend_ids[connection] = connection.scalar(text("SELECT pg_backend_pid()"))
            connection.execute(text("SET LOCAL lock_timeout = '10s'"))
            rendezvous.wait(timeout=10)

    def hold_first_insert(connection, cursor, statement, parameters, context, many):
        if is_user_insert(context):
            winner_ids.append(backend_ids[connection])
            first_inserted.set()
            assert release_insert.wait(timeout=15), "Timed out releasing first insert"

    def register():
        try:
            result = register_user(
                factory,
                email=registration_payload["email"],
                password=registration_payload["password"],
            )
            return "created", result
        except DuplicateEmailError:
            return "duplicate", None

    event.listen(database_engine, "before_cursor_execute", coordinate_inserts)
    event.listen(database_engine, "after_cursor_execute", hold_first_insert)
    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = [executor.submit(register) for _ in range(2)]
            try:
                assert first_inserted.wait(timeout=10), "Neither insert reached PostgreSQL"
                assert len(set(backend_ids.values())) == 2
                winner = winner_ids[0]
                loser = next(pid for pid in backend_ids.values() if pid != winner)
                deadline = time.monotonic() + 5
                with database_engine.connect() as observer:
                    while winner not in observer.scalar(
                        text("SELECT pg_blocking_pids(:pid)"), {"pid": loser}
                    ):
                        assert time.monotonic() < deadline, (
                            "No uniqueness lock wait observed"
                        )
                        time.sleep(0.01)
            finally:
                release_insert.set()
            results = [future.result(timeout=10) for future in futures]
    finally:
        release_insert.set()
        event.remove(database_engine, "before_cursor_execute", coordinate_inserts)
        event.remove(database_engine, "after_cursor_execute", hold_first_insert)

    assert sorted(status for status, result in results) == ["created", "duplicate"]
    with factory() as observer:
        users = observer.scalars(
            select(User).where(User.email == registration_payload["email"])
        ).all()
        assert len(users) == 1
        assert users[0].role == "customer"
        assert verify_password(registration_payload["password"], users[0].password_hash)
        created = next(result for status, result in results if status == "created")
        assert created == {"id": users[0].id, "email": users[0].email, "role": "customer"}
