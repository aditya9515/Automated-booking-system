import logging
import unicodedata

import pytest


def test_hash_password_returns_argon2id_hash_distinct_from_plaintext():
    from app.core.security import hash_password

    password = "Synthetic-password-for-hashing!"
    password_hash = hash_password(password)

    assert isinstance(password_hash, str)
    assert password_hash
    assert password_hash.startswith("$argon2id$")
    assert password_hash != password


def test_hashing_same_password_produces_distinct_verifiable_hashes():
    from app.core.security import hash_password, verify_password

    password = "Synthetic-password-for-salting!"
    first_hash = hash_password(password)
    second_hash = hash_password(password)

    assert first_hash != second_hash
    assert verify_password(password, first_hash) is True
    assert verify_password(password, second_hash) is True


def test_verify_password_accepts_correct_password():
    from app.core.security import hash_password, verify_password

    password = "Synthetic-correct-password!"
    assert verify_password(password, hash_password(password)) is True


def test_verify_password_rejects_incorrect_password():
    from app.core.security import hash_password, verify_password

    password_hash = hash_password("Synthetic-original-password!")
    assert verify_password("Synthetic-incorrect-password!", password_hash) is False


def test_password_verification_is_case_sensitive():
    from app.core.security import hash_password, verify_password

    password = "Synthetic-Case-Sensitive-Password!"
    assert verify_password(password.lower(), hash_password(password)) is False


@pytest.mark.parametrize(
    "password",
    ["  Synthetic password  ", "\tSynthetic password\t"],
    ids=["spaces", "tabs"],
)
def test_hashing_and_verification_preserve_surrounding_whitespace(password):
    from app.core.security import hash_password, verify_password

    password_hash = hash_password(password)
    assert verify_password(password, password_hash) is True
    assert verify_password(password.lstrip(), password_hash) is False
    assert verify_password(password.rstrip(), password_hash) is False
    assert verify_password(password.strip(), password_hash) is False


@pytest.mark.parametrize("form", ["NFC", "NFD"])
def test_unicode_passwords_are_not_silently_normalized(form):
    from app.core.security import hash_password, verify_password

    password = unicodedata.normalize(form, "Synthetic-café-password-🔐")
    other_form = "NFD" if form == "NFC" else "NFC"
    changed_password = unicodedata.normalize(other_form, password)
    assert changed_password != password

    password_hash = hash_password(password)
    assert verify_password(password, password_hash) is True
    assert verify_password(changed_password, password_hash) is False


@pytest.mark.parametrize(
    "password_hash",
    [
        "",
        "not-an-encoded-password-hash",
        "$argon2id$v=19$truncated",
        "$argon2id$v=19$m=invalid,t=3,p=4$c2FsdA$aGFzaA",
    ],
    ids=["empty", "unrecognized", "truncated", "invalid-parameters"],
)
def test_invalid_stored_hash_returns_false_without_leaking_details(
    password_hash, caplog, capsys
):
    from app.core.security import verify_password

    caplog.set_level(logging.DEBUG)
    password = "Synthetic-malformed-hash-password!"
    assert verify_password(password, password_hash) is False

    captured = capsys.readouterr()
    output = captured.out + captured.err + caplog.text
    assert password not in output
    if password_hash:
        assert password_hash not in output
    assert "Traceback" not in output


def test_password_operations_do_not_log_passwords_or_hashes(caplog, capsys):
    from app.core.security import hash_password, verify_password

    caplog.set_level(logging.DEBUG)
    password = "Synthetic-no-logging-password!"
    incorrect_password = "Synthetic-wrong-password!"
    password_hash = hash_password(password)
    assert verify_password(password, password_hash) is True
    assert verify_password(incorrect_password, password_hash) is False

    captured = capsys.readouterr()
    output = captured.out + captured.err + caplog.text
    for sensitive_value in (password, incorrect_password, password_hash):
        assert sensitive_value not in output


@pytest.mark.parametrize(
    "password",
    ["legacy-short", "x" * 129],
    ids=["short-existing-credential", "long-existing-credential"],
)
def test_hashing_and_verification_do_not_enforce_password_creation_policy(password):
    from app.core.security import (
        hash_password,
        validate_password_input,
        verify_password,
    )

    with pytest.raises(ValueError):
        validate_password_input(password)

    password_hash = hash_password(password)
    assert verify_password(password, password_hash) is True
    assert verify_password(password + "!", password_hash) is False


@pytest.mark.parametrize(
    "password",
    ["", "x" * 14, "x" * 128 + "!"],
    ids=["empty", "below-minimum", "above-maximum"],
)
def test_password_input_policy_rejects_invalid_lengths_without_echoing_password(
    password, caplog, capsys
):
    from app.core.security import validate_password_input

    caplog.set_level(logging.DEBUG)
    with pytest.raises(ValueError) as error:
        validate_password_input(password)

    captured = capsys.readouterr()
    output = str(error.value) + captured.out + captured.err + caplog.text
    if password:
        assert password not in output


@pytest.mark.parametrize(
    "password",
    ["x" * 15, "x" * 128, "🔐" * 15, "🔐" * 128],
    ids=[
        "15-ascii-characters",
        "128-ascii-characters",
        "15-unicode-characters",
        "128-unicode-characters",
    ],
)
def test_password_input_policy_accepts_exact_character_boundaries(password):
    from app.core.security import validate_password_input

    assert validate_password_input(password) == password


@pytest.mark.parametrize(
    "password",
    [
        " \tSynthetic password \n",
        "Synthetic-café-password-🔐",
        unicodedata.normalize("NFD", "Synthetic-café-password-🔐"),
    ],
    ids=["whitespace", "unicode-nfc", "unicode-nfd"],
)
def test_password_input_policy_preserves_valid_passwords_unchanged(password):
    from app.core.security import validate_password_input

    assert validate_password_input(password) == password
