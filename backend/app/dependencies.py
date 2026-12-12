from typing import Annotated

from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import load_auth_settings, load_settings
from app.core.database import create_database_engine, create_session_factory
from app.core.security import decode_access_token
from app.repositories.users import get_user_by_id


_bearer = HTTPBearer(auto_error=False)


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


def get_current_user(
    request: Request,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> dict[str, int | str]:
    unauthorized = HTTPException(
        status_code=401,
        detail="Invalid authentication credentials.",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is None:
        raise unauthorized

    settings = load_auth_settings()
    try:
        user_id = decode_access_token(
            credentials.credentials,
            signing_secret=settings.jwt_signing_secret.get_secret_value(),
        )
    except ValueError:
        raise unauthorized from None

    session_factory = get_session_factory(request)
    try:
        with session_factory() as session:
            user = get_user_by_id(session, user_id=user_id)
            if user is None:
                raise unauthorized
            identity = {"id": user.id, "role": user.role}
    except SQLAlchemyError:
        raise HTTPException(status_code=500, detail="Unable to authenticate user.") from None
    return identity


def require_admin(
    identity: Annotated[dict[str, int | str], Depends(get_current_user)],
) -> dict[str, int | str]:
    if identity["role"] != "admin":
        raise HTTPException(status_code=403, detail="Administrator access required.")
    return identity
