from contextlib import asynccontextmanager
from threading import Lock

from fastapi import FastAPI

from app.api.auth import router as auth_router
from app.api.events import router as events_router


@asynccontextmanager
async def lifespan(application: FastAPI):
    application.state.database_lock = Lock()
    application.state.database_engine = None
    application.state.session_factory = None
    try:
        yield
    finally:
        engine = application.state.database_engine
        application.state.database_engine = None
        application.state.session_factory = None
        if engine is not None:
            engine.dispose()


app = FastAPI(lifespan=lifespan)
app.include_router(auth_router)
app.include_router(events_router)


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}

from app.api.bookings import router as bookings_router
app.include_router(bookings_router)
