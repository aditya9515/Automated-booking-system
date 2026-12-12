from importlib import reload

import pytest
from fastapi.testclient import TestClient

from app import main


def test_load_settings_reads_database_url_from_environment(monkeypatch):
    database_url = (
        "postgresql+psycopg://booking_user:example_password@localhost:5432/booking"
    )
    monkeypatch.setenv("DATABASE_URL", database_url)

    from app.core.config import load_settings

    settings = load_settings()

    assert str(settings.database_url) == database_url


@pytest.mark.parametrize(
    "database_url",
    [None, "", "   ", "not-a-url", "sqlite:///booking.db"],
    ids=["missing", "empty", "blank", "malformed", "non-postgresql"],
)
def test_load_settings_rejects_invalid_database_url(monkeypatch, database_url):
    if database_url is None:
        monkeypatch.delenv("DATABASE_URL", raising=False)
    else:
        monkeypatch.setenv("DATABASE_URL", database_url)

    from app.core.config import load_settings

    with pytest.raises(ValueError, match="DATABASE_URL"):
        load_settings()


def test_invalid_database_url_error_does_not_expose_credentials(monkeypatch):
    password = "synthetic_password_must_not_appear"
    monkeypatch.setenv(
        "DATABASE_URL",
        f"postgresql+psycopg://booking_user:{password}@localhost:invalid-port/booking",
    )

    from app.core.config import load_settings

    with pytest.raises(ValueError, match="DATABASE_URL") as error:
        load_settings()

    assert password not in str(error.value)


@pytest.mark.parametrize("endpoint", ["/health", "/openapi.json"])
@pytest.mark.parametrize("database_url", [None, "not-a-url"], ids=["missing", "invalid"])
def test_bootstrap_endpoints_do_not_require_valid_database_configuration(
    monkeypatch, endpoint, database_url
):
    if database_url is None:
        monkeypatch.delenv("DATABASE_URL", raising=False)
    else:
        monkeypatch.setenv("DATABASE_URL", database_url)

    application = reload(main)

    with TestClient(application.app) as client:
        response = client.get(endpoint)

    assert response.status_code == 200
