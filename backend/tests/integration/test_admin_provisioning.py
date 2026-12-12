import getpass
import logging
import secrets
from uuid import uuid4

from fastapi.testclient import TestClient
from pydantic import SecretStr
import pytest
from sqlalchemy import delete, event, func, select, update
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session

from app import main as application
from app.core.database import create_session_factory
from app.core.security import decode_access_token, hash_password, verify_password
from app.models import User
from app.repositories.users import create_user


pytestmark = pytest.mark.usefixtures("user_migrations")


@pytest.fixture(autouse=True)
def provisioning_environment(test_database_url, monkeypatch, caplog):
    monkeypatch.setenv(
        "DATABASE_URL", test_database_url.render_as_string(hide_password=False)
    )
    monkeypatch.delenv("JWT_SIGNING_SECRET", raising=False)
    caplog.set_level(logging.DEBUG)


@pytest.fixture(autouse=True)
def provisioning_data_cleanup(database_engine):
    # Serial isolated-database tests retain any rows present before each case.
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
def credentials():
    return {
        "email": f"admin-cli-{uuid4().hex}@example.com",
        "password": "Synthetic-provisioning-password!",
    }


@pytest.fixture
def disposed_engines(database_engine):
    disposed = []

    def record_disposal(engine):
        disposed.append(engine)

    event.listen(Engine, "engine_disposed", record_disposal)
    try:
        yield disposed
    finally:
        event.remove(Engine, "engine_disposed", record_disposal)


@pytest.mark.parametrize(
    "password",
    ["x" * 15, "\U0001f510" * 128, " \tSynthetic-cafe\u0301-admin-password! "],
    ids=["minimum-length", "unicode-maximum-length", "unchanged-whitespace-unicode"],
)
def test_cli_creates_a_canonical_administrator_with_a_verifiable_argon2id_hash(
    credentials, password, database_engine, disposed_engines, monkeypatch, capsys, caplog
):
    from app.create_admin import main

    prompts = []

    def hidden_prompt(*args, **kwargs):
        prompts.append(True)
        return password

    monkeypatch.setattr(getpass, "getpass", hidden_prompt)

    result = main(["--email", f" \t{credentials['email'].upper()} \n"])

    assert result == 0
    assert prompts == [True]
    captured = capsys.readouterr()
    assert captured.out.strip() == "Administrator created."
    assert captured.err == ""
    with create_session_factory(database_engine)() as observer:
        user = observer.scalar(select(User).where(User.email == credentials["email"]))
        assert user is not None and user.id > 0
        assert user.email == credentials["email"]
        assert user.role == "admin"
        assert user.password_hash.startswith("$argon2id$")
        assert user.password_hash != password
        assert verify_password(password, user.password_hash)
        assert password not in captured.out + captured.err + caplog.text
        assert user.password_hash not in captured.out + captured.err + caplog.text
    assert len(disposed_engines) == 1
    assert disposed_engines[0].pool.checkedout() == 0


@pytest.mark.parametrize(
    ("field", "value"),
    [("email", "not-an-email"), ("email", " \t"), ("password", "x" * 14), ("password", "x" * 129)],
    ids=["invalid-email", "blank-email", "short-password", "long-password"],
)
def test_cli_rejects_invalid_creation_inputs_without_persisting_or_echoing_credentials(
    credentials, field, value, database_engine, monkeypatch, capsys, caplog
):
    from app.create_admin import main

    credentials[field] = value
    monkeypatch.setattr(getpass, "getpass", lambda *args, **kwargs: credentials["password"])
    with database_engine.connect() as connection:
        initial_count = connection.scalar(select(func.count()).select_from(User))

    result = main(["--email", credentials["email"]])

    assert result == 2
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.strip() == "Invalid email or password."
    assert credentials["password"] not in captured.out + captured.err + caplog.text
    assert credentials["email"] not in captured.out + captured.err + caplog.text
    with database_engine.connect() as connection:
        assert connection.scalar(select(func.count()).select_from(User)) == initial_count


@pytest.mark.parametrize("existing_role", ["customer", "admin"])
def test_duplicate_cli_email_does_not_modify_or_promote_an_existing_account(
    credentials, existing_role, database_engine, disposed_engines, monkeypatch, capsys, caplog
):
    from app.create_admin import main

    original_hash = hash_password("Synthetic-existing-account-password!")
    with create_session_factory(database_engine).begin() as session:
        user = create_user(
            session, email=credentials["email"], password_hash=original_hash, role=existing_role
        )
        original = (user.id, user.email, user.role, user.password_hash, user.created_at)
    monkeypatch.setattr(getpass, "getpass", lambda *args, **kwargs: credentials["password"])

    result = main(["--email", f" \t{credentials['email'].upper()} \n"])

    assert result == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.strip() == "An account with this email already exists."
    for sensitive_value in (credentials["password"], original_hash, credentials["email"]):
        assert sensitive_value not in captured.out + captured.err + caplog.text
    with create_session_factory(database_engine)() as observer:
        users = observer.scalars(select(User).where(User.email == credentials["email"])).all()
        assert len(users) == 1
        user = users[0]
        assert (user.id, user.email, user.role, user.password_hash, user.created_at) == original
    assert len(disposed_engines) == 1
    assert disposed_engines[0].pool.checkedout() == 0


def test_cli_persistence_error_rolls_back_a_flushed_admin_and_reports_safe_failure(
    credentials, database_engine, disposed_engines, monkeypatch, capsys, caplog
):
    from app.create_admin import main

    monkeypatch.setattr(getpass, "getpass", lambda *args, **kwargs: credentials["password"])
    written_hashes = []

    def fail_after_insert(session):
        session.flush()
        user = session.scalar(select(User).where(User.email == credentials["email"]))
        assert user is not None and user.role == "admin"
        written_hashes.append(user.password_hash)
        session.execute(
            update(User).where(User.id == user.id).values(role="synthetic-invalid-role")
        )

    event.listen(Session, "before_commit", fail_after_insert)
    try:
        result = main(["--email", credentials["email"]])
    finally:
        event.remove(Session, "before_commit", fail_after_insert)

    assert result == 1
    assert len(written_hashes) == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.strip() == "Unable to create administrator."
    for sensitive_value in (credentials["password"], credentials["email"], *written_hashes):
        assert sensitive_value not in captured.out + captured.err + caplog.text
    with database_engine.connect() as connection:
        assert connection.scalar(select(User.id).where(User.email == credentials["email"])) is None
    assert len(disposed_engines) == 1
    assert disposed_engines[0].pool.checkedout() == 0


def test_provisioned_administrator_can_authenticate_through_existing_login(
    credentials, database_engine, monkeypatch, capsys, caplog
):
    from app.create_admin import main

    monkeypatch.setattr(getpass, "getpass", lambda *args, **kwargs: credentials["password"])
    assert main(["--email", credentials["email"]]) == 0
    captured = capsys.readouterr()
    signing_secret = SecretStr(secrets.token_hex(32))
    monkeypatch.setenv("JWT_SIGNING_SECRET", signing_secret.get_secret_value())

    with TestClient(application.app) as client:
        response = client.post("/api/auth/login", json=credentials)

    assert response.status_code == 200
    body = response.json()
    assert set(body) == {"access_token", "token_type"}
    assert body["token_type"] == "bearer"
    user_id = decode_access_token(
        body["access_token"], signing_secret=signing_secret.get_secret_value()
    )
    with create_session_factory(database_engine)() as observer:
        user = observer.get(User, user_id)
        assert user.email == credentials["email"] and user.role == "admin"
        assert user.password_hash not in response.text + caplog.text
    output = captured.out + captured.err + response.text + caplog.text
    assert credentials["password"] not in output
    assert signing_secret.get_secret_value() not in output
    assert body["access_token"] not in caplog.text
