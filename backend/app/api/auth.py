from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from jwt import InvalidKeyError
from sqlalchemy.orm import Session, sessionmaker

from app.dependencies import get_current_user, get_session_factory
from app.core.config import load_auth_settings
from app.core.security import create_access_token
from app.schemas.auth import (
    LoginRequest,
    LoginResponse,
    RegistrationRequest,
    RegistrationResponse,
)
from app.services.auth import (
    AuthenticationError,
    DuplicateEmailError,
    InvalidCredentialsError,
    RegistrationError,
    authenticate_user,
    register_user,
)


class AuthRoute(APIRoute):
    def get_route_handler(self):
        handler = super().get_route_handler()

        async def handle_auth_request(request: Request) -> Response:
            try:
                return await handler(request)
            except RequestValidationError as error:
                details = [
                    {key: item[key] for key in ("loc", "msg", "type")}
                    for item in error.errors()
                ]
                return JSONResponse(status_code=422, content={"detail": details})

        return handle_auth_request


router = APIRouter(prefix="/api/auth", route_class=AuthRoute)


@router.post("/register", status_code=201, response_model=RegistrationResponse)
def register(
    payload: RegistrationRequest,
    session_factory: Annotated[sessionmaker[Session], Depends(get_session_factory)],
) -> dict[str, int | str]:
    try:
        return register_user(
            session_factory, email=str(payload.email), password=payload.password
        )
    except DuplicateEmailError:
        raise HTTPException(
            status_code=409, detail="An account with this email already exists."
        ) from None
    except RegistrationError:
        raise HTTPException(status_code=500, detail="Unable to register user.") from None


@router.post("/login", response_model=LoginResponse)
def login(
    payload: LoginRequest,
    session_factory: Annotated[sessionmaker[Session], Depends(get_session_factory)],
) -> dict[str, str]:
    try:
        user_id = authenticate_user(
            session_factory, email=str(payload.email), password=payload.password
        )
        settings = load_auth_settings()
        token = create_access_token(
            user_id, signing_secret=settings.jwt_signing_secret.get_secret_value()
        )
    except InvalidCredentialsError:
        raise HTTPException(
            status_code=401,
            detail="Invalid email or password.",
            headers={"WWW-Authenticate": "Bearer"},
        ) from None
    except (AuthenticationError, ValueError, InvalidKeyError):
        raise HTTPException(status_code=500, detail="Unable to log in.") from None
    return {"access_token": token, "token_type": "bearer"}


@router.get("/me")
def current_user(
    identity: Annotated[dict[str, int | str], Depends(get_current_user)],
) -> dict[str, int | str]:
    return identity
