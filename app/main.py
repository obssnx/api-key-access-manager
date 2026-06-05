from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse

from app.api.routers import access, api_keys, audit, auth, services, users
from app.core.config import settings
from app.core.exceptions import DomainError
from app.db.session import Base, engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    if settings.AUTO_CREATE_TABLES:
        import app.db.base  # noqa: F401

        Base.metadata.create_all(bind=engine)
    yield


app = FastAPI(
    title=settings.APP_NAME,
    version="1.0.0",
    description="Management of API keys, scopes, service access, audit logs, and fixed-window rate limits.",
    lifespan=lifespan,
)


@app.exception_handler(DomainError)
async def domain_error_handler(request: Request, exc: DomainError):
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.detail},
        headers=exc.headers,
    )


@app.get("/health", tags=["health"])
def health_check():
    return {"status": "ok", "environment": settings.ENV}


app.include_router(auth.router)
app.include_router(users.router)
app.include_router(services.router)
app.include_router(api_keys.router)
app.include_router(access.router)
app.include_router(audit.router)

