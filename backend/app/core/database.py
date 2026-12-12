from sqlalchemy import create_engine
from sqlalchemy.engine import URL, Engine


def create_database_engine(database_url: str | URL) -> Engine:
    return create_engine(
        database_url,
        isolation_level="READ COMMITTED",
        hide_parameters=True,
    )
