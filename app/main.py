from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from sqlmodel import Session

from app.core.config import settings
from app.core.database import engine
from app.core.seed import seed_default_roles
from app.routers.events import router as events_router
from app.routers.meetings import router as meetings_router
from app.routers.members import router as members_router
from app.routers.roles import router as roles_router
from app.routers.tasks import router as tasks_router


@asynccontextmanager
async def lifespan(_app: FastAPI) -> AsyncIterator[None]:
    with Session(engine) as session:
        seed_default_roles(session)
    yield


app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    description="API para gerenciamento do Grêmio Estudantil (v1).",
    lifespan=lifespan,
)

app.include_router(roles_router)
app.include_router(members_router)
app.include_router(meetings_router)
app.include_router(tasks_router)
app.include_router(events_router)


@app.get("/health", tags=["Health"])
def health_check() -> dict[str, str]:
    return {
        "status": "ok",
        "environment": settings.environment,
    }
