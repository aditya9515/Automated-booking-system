import os
from logging.config import fileConfig

from alembic import context
from pydantic import ValidationError
from sqlalchemy.engine import URL, make_url

from app.core.config import Settings
from app.core.database import create_database_engine
from app.models import Base

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

# Register future feature models in app.models when those features are introduced.
target_metadata = Base.metadata


def get_database_url() -> URL:
    target = context.get_x_argument(as_dictionary=True).get("database")
    variables = {"development": "DATABASE_URL", "test": "TEST_DATABASE_URL"}
    if target not in variables:
        raise ValueError(
            "Select -x database=development or -x database=test explicitly."
        )

    variable = variables[target]
    try:
        settings = Settings.model_validate({"database_url": os.environ.get(variable)})
    except ValidationError:
        raise ValueError(
            f"{variable} must be a valid postgresql+psycopg URL."
        ) from None

    url = make_url(str(settings.database_url))
    if target == "test" and (url.database, url.username) != (
        "booking_test",
        "booking_test_user",
    ):
        raise ValueError("Test migrations require booking_test_user on booking_test.")
    return url


def run_migrations_offline() -> None:
    """Generate SQL without opening a database connection."""
    context.configure(
        url=get_database_url(),
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
    )

    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    """Run migrations against the explicitly selected database."""
    engine = create_database_engine(get_database_url())
    try:
        with engine.connect() as connection:
            context.configure(connection=connection, target_metadata=target_metadata)
            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
