from fastapi import Request
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import load_settings
from app.core.database import create_database_engine, create_session_factory


def get_session_factory(request: Request) -> sessionmaker[Session]:
    state = request.app.state
    with state.database_lock:
        if state.session_factory is None:
            settings = load_settings()
            engine = create_database_engine(str(settings.database_url))
            try:
                factory = create_session_factory(engine)
            except Exception:
                engine.dispose()
                raise
            state.database_engine = engine
            state.session_factory = factory
        return state.session_factory
