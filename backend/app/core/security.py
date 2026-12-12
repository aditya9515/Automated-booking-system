from datetime import datetime, timedelta, timezone

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError
import jwt


_password_hasher = PasswordHasher()


def hash_password(password: str) -> str:
    return _password_hasher.hash(password)


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return _password_hasher.verify(password_hash, password)
    except (InvalidHashError, VerificationError):
        return False


def validate_password_input(password: str) -> str:
    if not 15 <= len(password) <= 128:
        raise ValueError("Password must contain between 15 and 128 characters.")
    return password


def create_access_token(user_id: int, *, signing_secret: str) -> str:
    expires_at = datetime.now(timezone.utc) + timedelta(minutes=30)
    return jwt.encode(
        {"sub": str(user_id), "exp": expires_at}, signing_secret, algorithm="HS256"
    )
