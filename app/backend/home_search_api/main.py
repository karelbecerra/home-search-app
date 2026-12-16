"""FastAPI application factory.

Public: ``GET /health``. Everything under ``/v1`` requires an API key (see ``api/security.py``).
Hardening (design D-6): docs off unless enabled, no CORS unless explicit origins are set,
``nosniff`` everywhere and ``no-store`` on ``/v1``, a request log without headers or query
values, and one error envelope for every failure.
"""

import logging
import time
import uuid
from collections.abc import AsyncIterator, Awaitable, Callable
from contextlib import asynccontextmanager
from typing import Annotated

from fastapi import Depends, FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from home_search_api.api.errors import install_error_handlers
from home_search_api.api.routes import router as v1_router
from home_search_api.config import Settings, check_serving_config, get_settings
from home_search_api.db import get_session, make_engine, make_session_factory

logger = logging.getLogger("home_search_api")
access_logger = logging.getLogger("home_search_api.access")


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or get_settings()
    check_serving_config(settings)  # refuse to start with missing or weak keys

    engine = make_engine(settings.database_url, read_only=settings.database_read_only)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncIterator[None]:
        yield
        engine.dispose()

    docs = settings.enable_docs
    app = FastAPI(
        lifespan=lifespan,
        title="Home Search API",
        version="0.1.0",
        docs_url="/docs" if docs else None,
        redoc_url="/redoc" if docs else None,
        openapi_url="/openapi.json" if docs else None,
    )
    app.state.settings = settings
    app.state.engine = engine
    app.state.session_factory = make_session_factory(engine)

    install_error_handlers(app)

    @app.middleware("http")
    async def request_context(
        request: Request, call_next: Callable[[Request], Awaitable[Response]]
    ) -> Response:
        request.state.request_id = uuid.uuid4().hex[:12]
        started = time.perf_counter()
        status = 500
        try:
            response = await call_next(request)
            status = response.status_code
        finally:
            # Path only: never headers (X-API-Key) or query values.
            access_logger.info(
                "%s %s %s %.1fms request_id=%s",
                request.method,
                request.url.path,
                status,
                (time.perf_counter() - started) * 1000,
                request.state.request_id,
            )
        response.headers["X-Content-Type-Options"] = "nosniff"
        if request.url.path.startswith("/v1"):
            response.headers["Cache-Control"] = "no-store"
        return response

    if settings.cors_origins:
        app.add_middleware(
            CORSMiddleware,
            allow_origins=settings.cors_origins,
            allow_methods=["GET"],
            allow_headers=["X-API-Key"],
            allow_credentials=False,
        )

    @app.get("/health", tags=["health"])
    def health(session: Annotated[Session, Depends(get_session)]) -> JSONResponse:
        """Public liveness check: the service runs and the database answers ``SELECT 1``."""
        try:
            session.execute(text("SELECT 1"))
        except SQLAlchemyError:
            logger.exception("health check: database unreachable")
            return JSONResponse({"status": "unavailable"}, status_code=503)
        return JSONResponse({"status": "ok"})

    app.include_router(v1_router)
    return app


app = create_app()
