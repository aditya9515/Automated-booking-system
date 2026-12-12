import base64
from datetime import datetime, timedelta, timezone
import json
import logging
import secrets

import jwt
from pydantic import SecretStr
import pytest

from app.core.security import create_access_token


@pytest.fixture
def signing_secret():
    return SecretStr(secrets.token_hex(32))


def test_valid_access_token_returns_the_verified_user_id_without_disclosure(
    signing_secret, caplog, capsys
):
    from app.core.security import decode_access_token

    caplog.set_level(logging.DEBUG)
    token = create_access_token(
        123, signing_secret=signing_secret.get_secret_value()
    )

    user_id = decode_access_token(
        token, signing_secret=signing_secret.get_secret_value()
    )

    assert type(user_id) is int and user_id == 123
    captured = capsys.readouterr()
    output = caplog.text + captured.out + captured.err
    assert token not in output
    assert signing_secret.get_secret_value() not in output


@pytest.mark.parametrize(
    "invalidity",
    [
        "expired", "malformed", "tampered", "wrong-key", "wrong-algorithm",
        "unsigned", "missing-subject", "missing-expiration", "null-expiration",
        "invalid-expiration", "numeric-subject", "null-subject", "empty-subject",
        "nonnumeric-subject", "zero-subject", "negative-subject",
        "out-of-range-subject",
    ],
)
def test_invalid_access_tokens_raise_the_same_safe_error(
    signing_secret, invalidity, caplog, capsys
):
    from app.core.security import decode_access_token

    caplog.set_level(logging.DEBUG)
    claims = {
        "sub": "123",
        "exp": datetime.now(timezone.utc) + timedelta(minutes=30),
    }
    key = signing_secret.get_secret_value()
    algorithm = "HS256"
    if invalidity == "expired":
        claims["exp"] = datetime.now(timezone.utc) - timedelta(minutes=1)
    elif invalidity == "wrong-key":
        key = secrets.token_hex(32)
    elif invalidity == "wrong-algorithm":
        algorithm = "HS384"
    elif invalidity == "unsigned":
        algorithm, key = "none", ""
    elif invalidity == "missing-subject":
        claims.pop("sub")
    elif invalidity == "missing-expiration":
        claims.pop("exp")
    elif invalidity == "null-expiration":
        claims["exp"] = None
    elif invalidity == "invalid-expiration":
        claims["exp"] = "not-a-timestamp"
    elif invalidity.endswith("subject"):
        claims["sub"] = {
            "numeric-subject": 123,
            "null-subject": None,
            "empty-subject": "",
            "nonnumeric-subject": "not-a-user-id",
            "zero-subject": "0",
            "negative-subject": "-1",
            "out-of-range-subject": str(2**63),
        }[invalidity]

    token = jwt.encode(claims, key, algorithm=algorithm)
    if invalidity == "malformed":
        token = "synthetic-malformed-token"
    elif invalidity == "tampered":
        header, payload, signature = token.split(".")
        changed_claims = json.loads(base64.urlsafe_b64decode(payload + "=="))
        changed_claims["sub"] = "456"
        changed_payload = base64.urlsafe_b64encode(
            json.dumps(changed_claims).encode()
        ).rstrip(b"=").decode()
        token = f"{header}.{changed_payload}.{signature}"

    with pytest.raises(ValueError) as error:
        decode_access_token(token, signing_secret=signing_secret.get_secret_value())

    assert str(error.value) == "Invalid authentication credentials."
    captured = capsys.readouterr()
    output = str(error.value) + caplog.text + captured.out + captured.err
    assert token not in output
    assert signing_secret.get_secret_value() not in output
