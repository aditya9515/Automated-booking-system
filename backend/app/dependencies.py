from collections.abc import Iterator

from sqlalchemy.orm import Session, sessionmaker

from app.core.config import load_settings
from app.core.database import create_database_engine, create_session_factory


def get_session_factory() -> Iterator[sessionmaker[Session]]:
    settings = load_settings()
    engine = create_database_engine(str(settings.database_url))
    try:
        yield create_session_factory(engine)
    finally:
        engine.dispose()
