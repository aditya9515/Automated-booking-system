from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.routing import APIRoute
from sqlalchemy.orm import Session, sessionmaker

from app.dependencies import get_session_factory
from app.schemas.auth import RegistrationRequest, RegistrationResponse
from app.services.auth import DuplicateEmailError, RegistrationError, register_user


class RegistrationRoute(APIRoute):
    def get_route_handler(self):
        handler = super().get_route_handler()

        async def handle_registration(request: Request) -> Response:
            try:
                return await handler(request)
            except RequestValidationError as error:
                details = [
                    {key: item[key] for key in ("loc", "msg", "type")}
                    for item in error.errors()
                ]
                return JSONResponse(status_code=422, content={"detail": details})

        return handle_registration


router = APIRouter(prefix="/api/auth", route_class=RegistrationRoute)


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
