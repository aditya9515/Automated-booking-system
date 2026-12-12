import argparse
import getpass
import sys
import warnings

from pydantic import ValidationError
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import load_settings
from app.core.database import create_database_engine, create_session_factory
from app.schemas.auth import RegistrationRequest
from app.services.auth import DuplicateEmailError, RegistrationError, provision_admin


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Create an administrator account.",
        allow_abbrev=False,
        exit_on_error=False,
    )
    parser.add_argument("--email", required=True)
    try:
        arguments, unknown = parser.parse_known_args(argv)
    except argparse.ArgumentError:
        parser.error("Invalid arguments.")
    if unknown:
        parser.error("Unsupported arguments.")

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", getpass.GetPassWarning)
            password = getpass.getpass()
    except getpass.GetPassWarning:
        print("Unable to read password securely.", file=sys.stderr)
        return 1
    except (EOFError, KeyboardInterrupt):
        print("Administrator creation cancelled.", file=sys.stderr)
        return 1

    try:
        credentials = RegistrationRequest(email=arguments.email, password=password)
    except ValidationError:
        print("Invalid email or password.", file=sys.stderr)
        return 2

    engine = None
    try:
        settings = load_settings()
        engine = create_database_engine(str(settings.database_url))
        session_factory = create_session_factory(engine)
        provision_admin(
            session_factory, email=str(credentials.email), password=credentials.password
        )
    except DuplicateEmailError:
        print("An account with this email already exists.", file=sys.stderr)
        return 1
    except (RegistrationError, ValueError, SQLAlchemyError):
        print("Unable to create administrator.", file=sys.stderr)
        return 1
    finally:
        if engine is not None:
            engine.dispose()

    print("Administrator created.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
