from secrets import token_urlsafe

from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.core.security import hash_password, verify_password
from app.repositories.users import create_user, get_user_by_email


_DUMMY_PASSWORD_HASH = hash_password(token_urlsafe(32))


class RegistrationError(Exception):
    pass


class DuplicateEmailError(RegistrationError):
    pass


class AuthenticationError(Exception):
    pass


class InvalidCredentialsError(AuthenticationError):
    pass


def register_user(
    session_factory: sessionmaker[Session], *, email: str, password: str
) -> dict[str, int | str]:
    password_hash = hash_password(password)
    try:
        with session_factory.begin() as session:
            user = create_user(
                session, email=email, password_hash=password_hash, role="customer"
            )
            result = {"id": user.id, "email": user.email, "role": user.role}
    except IntegrityError as error:
        if (
            error.orig.sqlstate == "23505"
            and error.orig.diag.constraint_name == "uq_users_email"
        ):
            raise DuplicateEmailError from None
        raise RegistrationError from None
    except SQLAlchemyError:
        raise RegistrationError from None
    return result


def authenticate_user(
    session_factory: sessionmaker[Session], *, email: str, password: str
) -> int:
    try:
        with session_factory() as session:
            user = get_user_by_email(session, email=email)
            user_id = user.id if user is not None else None
            password_hash = (
                user.password_hash if user is not None else _DUMMY_PASSWORD_HASH
            )
    except SQLAlchemyError:
        raise AuthenticationError from None

    verified = verify_password(password, password_hash)
    if user_id is None or not verified:
        raise InvalidCredentialsError
    return user_id


def provision_admin(
    session_factory: sessionmaker[Session], *, email: str, password: str
) -> None:
    password_hash = hash_password(password)
    try:
        with session_factory.begin() as session:
            create_user(session, email=email, password_hash=password_hash, role="admin")
    except IntegrityError as error:
        if (
            error.orig.sqlstate == "23505"
            and error.orig.diag.constraint_name == "uq_users_email"
        ):
            raise DuplicateEmailError from None
        raise RegistrationError from None
    except SQLAlchemyError:
        raise RegistrationError from None
