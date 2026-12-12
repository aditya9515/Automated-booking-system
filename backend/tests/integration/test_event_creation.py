from datetime import datetime
from decimal import Decimal
import logging
import secrets
import time
from concurrent.futures import ThreadPoolExecutor
from threading import Barrier, Event as ThreadEvent
from uuid import uuid4

from fastapi.testclient import TestClient
import jwt
from pydantic import SecretStr
import pytest
from sqlalchemy import delete, event, func, select, text, update
from sqlalchemy.orm import Session
from sqlalchemy.sql.dml import Insert

from app import main
from app.core.database import create_session_factory
from app.core.security import create_access_token, hash_password
from app.models import Event, User
from app.repositories.users import create_user


pytestmark = pytest.mark.usefixtures("user_migrations")
MISSING = object()
PUBLIC_FIELDS = {
    "id", "event_code", "name", "venue", "category", "starts_at",
    "ticket_price", "seats_available",
}


@pytest.fixture(autouse=True)
def creation_data_cleanup(database_engine):
    # Keep preexisting rows; only this serial test module's additions are removed.
    with database_engine.connect() as connection:
        original_events = connection.scalars(select(Event.id)).all()
        original_users = connection.scalars(select(User.id)).all()
    try:
        yield
    finally:
        with database_engine.begin() as connection:
            for model, original_ids in ((Event, original_events), (User, original_users)):
                statement = delete(model)
                if original_ids:
                    statement = statement.where(model.id.not_in(original_ids))
                connection.execute(statement)


@pytest.fixture
def event_payload():
    return {
        "event_code": f"Create-{uuid4().hex}",
        "name": "Synthetic event",
        "venue": "Test auditorium",
        "category": "conference",
        "starts_at": "2027-01-15T18:30:00+05:30",
        "ticket_price": "1250.50",
        "seats_available": 50,
    }


def service_values(payload):
    return payload | {
        "starts_at": datetime.fromisoformat(payload["starts_at"]),
        "ticket_price": Decimal(str(payload["ticket_price"])),
    }


@pytest.fixture
def signing_secret():
    return SecretStr(secrets.token_hex(32))


@pytest.fixture
def persist_user(database_engine):
    def persist(role):
        with create_session_factory(database_engine).begin() as session:
            user = create_user(
                session,
                email=f"event-creation-{uuid4().hex}@example.com",
                password_hash=hash_password("Synthetic-event-creation-password!"),
                role=role,
            )
            return {"id": user.id, "email": user.email, "password_hash": user.password_hash}

    return persist


@pytest.fixture
def admin_identity(persist_user):
    return persist_user("admin")


@pytest.fixture
def admin_headers(admin_identity, signing_secret):
    token = create_access_token(
        admin_identity["id"], signing_secret=signing_secret.get_secret_value()
    )
    return {"Authorization": f"Bearer {token}"}


@pytest.fixture
def creation_client(test_database_url, signing_secret, monkeypatch):
    monkeypatch.setenv(
        "DATABASE_URL", test_database_url.render_as_string(hide_password=False)
    )
    monkeypatch.setenv("JWT_SIGNING_SECRET", signing_secret.get_secret_value())
    with TestClient(main.app, raise_server_exceptions=False) as client:
        yield client


def assert_connections_released(client):
    engine = client.app.state.database_engine
    assert engine is None or engine.pool.checkedout() == 0


@pytest.mark.parametrize(
    ("price", "seats", "starts_at"),
    [
        ("1250.50", 50, "2027-01-15T18:30:00+05:30"),
        (0, 0, "2027-01-15T13:00:00Z"),
        ("9999999999.99", 2147483647, "2000-01-15T00:00:00Z"),
        (1.25, 1, "2000-01-15T05:30:00+05:30"),
    ],
    ids=["positive-and-offset", "free-and-zero-seats", "maximums-and-past", "numeric-price"],
)
def test_admin_creation_returns_persisted_public_fields(
    creation_client, admin_headers, event_payload, database_engine,
    price, seats, starts_at, caplog, signing_secret, admin_identity,
):
    caplog.set_level(logging.DEBUG)
    canonical_code = event_payload["event_code"]
    event_payload.update(
        event_code=f" \t{canonical_code} \n", ticket_price=price,
        seats_available=seats, starts_at=starts_at,
    )
    response = creation_client.post("/api/events", json=event_payload, headers=admin_headers)

    assert response.status_code == 201
    body = response.json()
    assert set(body) == PUBLIC_FIELDS
    assert type(body["id"]) is int and body["id"] > 0
    assert body["event_code"] == canonical_code
    assert body["ticket_price"] == format(Decimal(str(price)), ".2f")
    assert type(body["seats_available"]) is int and body["seats_available"] == seats
    response_time = datetime.fromisoformat(body["starts_at"])
    assert response_time.utcoffset() is not None
    assert response_time == datetime.fromisoformat(starts_at)
    with create_session_factory(database_engine)() as observer:
        stored = observer.get(Event, body["id"])
        assert stored is not None
        assert stored.event_code == canonical_code
        for field in ("name", "venue", "category"):
            assert body[field] == event_payload[field] == getattr(stored, field)
        assert stored.starts_at == response_time
        assert stored.ticket_price == Decimal(body["ticket_price"])
        assert stored.seats_available == seats
    assert_connections_released(creation_client)
    assert not any(
        value in response.text + caplog.text
        for value in (
            admin_headers["Authorization"], admin_headers["Authorization"].split()[1],
            signing_secret.get_secret_value(), admin_identity["password_hash"],
        )
    )


@pytest.mark.parametrize("access", ["customer", "missing", "malformed", "forged-admin-claim"])
def test_creation_requires_a_current_database_administrator(
    creation_client, persist_user, signing_secret, event_payload, database_engine, access,
):
    headers = {}
    if access in {"customer", "forged-admin-claim"}:
        user = persist_user("customer")
        token = create_access_token(user["id"], signing_secret=signing_secret.get_secret_value())
        if access == "forged-admin-claim":
            claims = jwt.decode(token, signing_secret.get_secret_value(), algorithms=["HS256"])
            token = jwt.encode(
                claims | {"role": "admin"}, signing_secret.get_secret_value(), algorithm="HS256"
            )
        headers = {"Authorization": f"Bearer {token}"}
    elif access == "malformed":
        headers = {"Authorization": "Bearer synthetic-malformed-token"}

    response = creation_client.post("/api/events", json=event_payload, headers=headers)

    if access in {"customer", "forged-admin-claim"}:
        assert response.status_code == 403
        assert response.json() == {"detail": "Administrator access required."}
        assert "www-authenticate" not in response.headers
    else:
        assert response.status_code == 401
        assert response.json() == {"detail": "Invalid authentication credentials."}
        assert response.headers["www-authenticate"] == "Bearer"
    with database_engine.connect() as connection:
        assert connection.scalar(
            select(Event.id).where(Event.event_code == event_payload["event_code"])
        ) is None
    assert_connections_released(creation_client)


REQUIRED_FIELDS = [
    "event_code", "name", "venue", "category", "starts_at", "ticket_price", "seats_available",
]
INVALID_INPUTS = (
    [(field, value) for field in REQUIRED_FIELDS for value in (MISSING, None)]
    + [(field, " \t\n") for field in ("event_code", "name", "venue", "category")]
    + [(field, 42) for field in ("event_code", "name", "venue", "category")]
    + [("ticket_price", value) for value in (
        "-0.01", "NaN", "Infinity", "-Infinity", "1.001", "10000000000.00", True, "not-a-price",
    )]
    + [("seats_available", value) for value in (-1, True, False, 1.5, 2147483648, "1")]
    + [("starts_at", value) for value in (
        "2027-01-15T18:30:00", "2027-01-15", "not-a-date", 1800000000, "1800000000",
    )]
    + [("id", 42), ("role", "admin"), ("currency", "USD")]
)


@pytest.mark.parametrize(("field", "value"), INVALID_INPUTS)
def test_creation_rejects_invalid_or_missing_fields_without_persisting(
    creation_client, admin_headers, event_payload, database_engine, field, value,
):
    with database_engine.connect() as connection:
        before = connection.scalar(select(func.count()).select_from(Event))
    if value is MISSING:
        event_payload.pop(field)
    else:
        event_payload[field] = value

    response = creation_client.post("/api/events", json=event_payload, headers=admin_headers)

    assert response.status_code == 422
    errors = response.json()["detail"]
    assert isinstance(errors, list) and errors
    assert any(error["loc"] == ["body", field] and error["msg"] for error in errors)
    with database_engine.connect() as connection:
        assert connection.scalar(select(func.count()).select_from(Event)) == before
    assert_connections_released(creation_client)


def test_creation_preserves_case_sensitive_event_code_uniqueness(
    creation_client, admin_headers, event_payload, database_engine,
):
    codes = [event_payload["event_code"], event_payload["event_code"].upper()]
    responses = [
        creation_client.post(
            "/api/events", json=event_payload | {"event_code": code}, headers=admin_headers
        )
        for code in codes
    ]
    assert [response.status_code for response in responses] == [201, 201]
    assert responses[0].json()["id"] != responses[1].json()["id"]
    with database_engine.connect() as connection:
        assert set(connection.scalars(
            select(Event.event_code).where(Event.event_code.in_(codes))
        )) == set(codes)
    assert_connections_released(creation_client)


@pytest.mark.parametrize("variant", ["same", "surrounding-whitespace"])
def test_duplicate_creation_returns_conflict_without_modifying_the_event(
    creation_client, admin_headers, event_payload, database_engine, variant,
):
    first = creation_client.post("/api/events", json=event_payload, headers=admin_headers)
    assert first.status_code == 201
    with database_engine.connect() as connection:
        original = connection.execute(
            select(Event.__table__).where(Event.event_code == event_payload["event_code"])
        ).one()
    duplicate = event_payload | {"name": "Must not replace original", "seats_available": 0}
    if variant == "surrounding-whitespace":
        duplicate["event_code"] = f" \t{duplicate['event_code']} \n"

    response = creation_client.post("/api/events", json=duplicate, headers=admin_headers)

    assert response.status_code == 409
    assert response.json() == {"detail": "An event with this code already exists."}
    with database_engine.connect() as connection:
        assert connection.execute(
            select(Event.__table__).where(Event.event_code == event_payload["event_code"])
        ).all() == [original]
    assert_connections_released(creation_client)


@pytest.mark.parametrize("failure", ["check", "unrelated-unique"])
def test_creation_persistence_failure_rolls_back_and_returns_a_safe_server_error(
    creation_client, admin_headers, admin_identity, signing_secret, event_payload,
    database_engine, test_database_url, caplog, failure,
):
    caplog.set_level(logging.DEBUG)
    flushed_ids = []

    def fail_after_insert(session):
        session.flush()
        identifier = session.scalar(
            select(Event.id).where(Event.event_code == event_payload["event_code"])
        )
        assert identifier is not None
        flushed_ids.append(identifier)
        if failure == "check":
            session.execute(update(Event).where(Event.id == identifier).values(seats_available=-1))
        else:
            session.execute(User.__table__.insert().values(
                email=admin_identity["email"], password_hash=admin_identity["password_hash"],
                role="customer",
            ))

    event.listen(Session, "before_commit", fail_after_insert)
    try:
        response = creation_client.post("/api/events", json=event_payload, headers=admin_headers)
    finally:
        event.remove(Session, "before_commit", fail_after_insert)

    assert response.status_code == 500
    assert response.json() == {"detail": "Unable to create event."}
    assert response.headers["content-type"].startswith("application/json")
    assert len(flushed_ids) == 1
    assert not any(
        value and value in response.text + caplog.text
        for value in (
            signing_secret.get_secret_value(), admin_headers["Authorization"].split()[1],
            admin_identity["password_hash"], test_database_url.password,
        )
    )
    assert "23514" not in response.text and "23505" not in response.text
    assert "ck_events" not in response.text and "uq_users_email" not in response.text
    with database_engine.connect() as connection:
        assert connection.scalar(
            select(Event.id).where(Event.event_code == event_payload["event_code"])
        ) is None
        assert connection.scalar(
            select(User.role).where(User.id == admin_identity["id"])
        ) == "admin"
    assert_connections_released(creation_client)
    with creation_client.app.state.session_factory() as recovered:
        assert recovered.scalar(text("SELECT 1")) == 1
    assert_connections_released(creation_client)


def test_event_repository_flushes_without_committing_the_callers_transaction(
    database_engine, event_payload,
):
    from app.repositories.events import create_event

    factory = create_session_factory(database_engine)
    with factory() as writer, factory() as observer:
        assert writer.scalar(text("SELECT pg_backend_pid()")) != observer.scalar(
            text("SELECT pg_backend_pid()")
        )
        created = create_event(writer, **service_values(event_payload))
        assert isinstance(created, Event)
        assert isinstance(created.id, int) and created.id > 0
        assert writer.in_transaction()
        assert observer.get(Event, created.id) is None
        identifier = created.id
        writer.rollback()
        assert observer.get(Event, identifier) is None


def test_concurrent_event_creation_waits_on_postgresql_and_persists_one_event(
    database_engine, event_payload,
):
    from app.services.events import DuplicateEventCodeError, create_event

    factory = create_session_factory(database_engine)
    rendezvous = Barrier(2)
    first_inserted = ThreadEvent()
    release_insert = ThreadEvent()
    backend_ids = {}
    winner_ids = []

    def is_event_insert(context):
        return (
            context.compiled is not None
            and isinstance(context.compiled.statement, Insert)
            and context.compiled.statement.table.name == "events"
        )

    def coordinate_inserts(connection, cursor, statement, parameters, context, many):
        if is_event_insert(context):
            backend_ids[connection] = connection.scalar(text("SELECT pg_backend_pid()"))
            connection.execute(text("SET LOCAL lock_timeout = '10s'"))
            rendezvous.wait(timeout=10)

    def hold_first_insert(connection, cursor, statement, parameters, context, many):
        if is_event_insert(context):
            winner_ids.append(backend_ids[connection])
            first_inserted.set()
            assert release_insert.wait(timeout=15), "Timed out releasing first insert"

    def create():
        try:
            return "created", create_event(factory, **service_values(event_payload))
        except DuplicateEventCodeError:
            return "duplicate", None

    event.listen(database_engine, "before_cursor_execute", coordinate_inserts)
    event.listen(database_engine, "after_cursor_execute", hold_first_insert)
    try:
        with ThreadPoolExecutor(max_workers=2) as executor:
            futures = [executor.submit(create) for _ in range(2)]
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
                        assert time.monotonic() < deadline, "No uniqueness lock wait observed"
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
        stored = observer.scalars(
            select(Event).where(Event.event_code == event_payload["event_code"])
        ).all()
        assert len(stored) == 1
        created = next(result for status, result in results if status == "created")
        assert set(created) == PUBLIC_FIELDS
        assert created["id"] == stored[0].id
        for field, value in service_values(event_payload).items():
            assert getattr(stored[0], field) == value
            assert created[field] == value
    assert database_engine.pool.checkedout() == 0
