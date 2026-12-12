import getpass
import logging
import os
from pathlib import Path
import subprocess
import sys
import warnings

import pytest


PASSWORD = "Synthetic-cli-password!"


@pytest.fixture(autouse=True)
def isolated_cli_environment(monkeypatch, caplog):
    monkeypatch.delenv("DATABASE_URL", raising=False)
    monkeypatch.delenv("JWT_SIGNING_SECRET", raising=False)
    caplog.set_level(logging.DEBUG)


def test_cli_rejects_password_arguments_without_echoing_or_prompting(
    monkeypatch, capsys, caplog
):
    from app.create_admin import main

    prompts = []

    def prompt(*args, **kwargs):
        prompts.append(True)
        return PASSWORD

    monkeypatch.setattr(getpass, "getpass", prompt)

    with pytest.raises(SystemExit) as error:
        main(["--email", "synthetic@example.com", "--password", PASSWORD])

    assert error.value.code == 2
    assert prompts == []
    captured = capsys.readouterr()
    assert PASSWORD not in captured.out + captured.err + caplog.text
    assert "Traceback" not in captured.err


def test_cli_refuses_password_input_when_hidden_input_is_unavailable(
    monkeypatch, capsys, caplog
):
    from app.create_admin import main

    def unsafe_prompt(*args, **kwargs):
        warnings.warn("Hidden input unavailable.", getpass.GetPassWarning)
        return PASSWORD

    monkeypatch.setattr(getpass, "getpass", unsafe_prompt)

    result = main(["--email", "synthetic@example.com"])

    assert result == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.strip() == "Unable to read password securely."
    assert PASSWORD not in captured.out + captured.err + caplog.text


@pytest.mark.parametrize("interruption", [EOFError, KeyboardInterrupt])
def test_cli_handles_interrupted_password_entry_without_a_traceback(
    monkeypatch, capsys, caplog, interruption
):
    from app.create_admin import main

    def interrupted_prompt(*args, **kwargs):
        raise interruption

    monkeypatch.setattr(getpass, "getpass", interrupted_prompt)

    result = main(["--email", "synthetic@example.com"])

    assert result == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.strip() == "Administrator creation cancelled."
    assert "Traceback" not in captured.err + caplog.text


@pytest.mark.parametrize(
    "database_url",
    [None, "synthetic-invalid-url:synthetic-database-password"],
    ids=["missing-configuration", "invalid-configuration"],
)
def test_cli_reports_configuration_failure_without_password_or_url_disclosure(
    monkeypatch, capsys, caplog, database_url
):
    from app.create_admin import main

    monkeypatch.setattr(getpass, "getpass", lambda *args, **kwargs: PASSWORD)
    if database_url is not None:
        monkeypatch.setenv("DATABASE_URL", database_url)

    result = main(["--email", "synthetic@example.com"])

    assert result == 1
    captured = capsys.readouterr()
    assert captured.out == ""
    assert captured.err.strip() == "Unable to create administrator."
    output = captured.out + captured.err + caplog.text
    assert PASSWORD not in output
    if database_url:
        assert database_url not in output


def test_python_module_entrypoint_has_help_without_database_or_jwt_configuration():
    environment = os.environ.copy()
    for key in ("DATABASE_URL", "TEST_DATABASE_URL", "JWT_SIGNING_SECRET"):
        environment.pop(key, None)

    result = subprocess.run(
        [sys.executable, "-m", "app.create_admin", "--help"],
        cwd=Path(__file__).resolve().parents[2],
        env=environment,
        capture_output=True,
        text=True,
        timeout=10,
    )

    assert result.returncode == 0, result.stderr
    assert "usage:" in result.stdout.lower()
    assert "--email" in result.stdout
    assert result.stderr == ""
