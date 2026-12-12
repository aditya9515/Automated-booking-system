from sqlalchemy.exc import IntegrityError, SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.core.security import hash_password
from app.repositories.users import create_user


class RegistrationError(Exception):
    pass


class DuplicateEmailError(RegistrationError):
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
