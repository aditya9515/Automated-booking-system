from datetime import datetime, timezone
import logging
import secrets

import pytest


@pytest.mark.parametrize("encoding", ["hex", "urlsafe"])
def test_auth_settings_load_a_masked_secret_independently_of_database_settings(
    monkeypatch, encoding
):
    from app.core.config import load_auth_settings

    secret = secrets.token_hex(32) if encoding == "hex" else secrets.token_urlsafe(32)
    monkeypatch.setenv("JWT_SIGNING_SECRET", secret)
    monkeypatch.setenv("DATABASE_URL", "invalid-database-settings")
    settings = load_auth_settings()

    assert settings.jwt_signing_secret.get_secret_value() == secret
    assert secret not in repr(settings)
    assert secret not in settings.model_dump_json()


@pytest.mark.parametrize(
    "secret",
    [None, "", " " * 64, "synthetic-short-key"],
    ids=["missing", "empty", "blank", "undersized"],
)
def test_auth_settings_reject_invalid_secrets_without_echoing_them(
    monkeypatch, secret, caplog, capsys
):
    from app.core.config import load_auth_settings

    caplog.set_level(logging.DEBUG)
    if secret is None:
        monkeypatch.delenv("JWT_SIGNING_SECRET", raising=False)
    else:
        monkeypatch.setenv("JWT_SIGNING_SECRET", secret)

    with pytest.raises(ValueError, match="JWT_SIGNING_SECRET") as error:
        load_auth_settings()

    captured = capsys.readouterr()
    output = str(error.value) + captured.out + captured.err + caplog.text
    if secret:
        assert secret not in output


def test_access_token_uses_configured_hs256_key_user_subject_and_30_minute_expiration(
    caplog, capsys
):
    from app.core.security import create_access_token
    import jwt

    caplog.set_level(logging.DEBUG)
    secret = secrets.token_hex(32)
    before = int(datetime.now(timezone.utc).timestamp())
    token = create_access_token(123, signing_secret=secret)
    after = int(datetime.now(timezone.utc).timestamp())

    assert isinstance(token, str) and token
    assert jwt.get_unverified_header(token)["alg"] == "HS256"
    claims = jwt.decode(
        token, secret, algorithms=["HS256"], options={"require": ["sub", "exp"]}
    )
    assert set(claims) == {"sub", "exp"}
    assert claims["sub"] == "123"
    assert type(claims["exp"]) is int
    assert before + 1800 <= claims["exp"] <= after + 1800
    with pytest.raises(jwt.InvalidSignatureError):
        jwt.decode(token, secrets.token_hex(32), algorithms=["HS256"])

    captured = capsys.readouterr()
    output = captured.out + captured.err + caplog.text
    assert secret not in output + token
    assert token not in output
