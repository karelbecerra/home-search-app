"""FastAPI application factory.

Change 1 exposes only the public ``GET /health``. Change 2 adds the API-key protected ``/v1``
router, docs settings and error handlers.
"""

import logging
from typing import Annotated

from fastapi import Depends, FastAPI
from fastapi.responses import JSONResponse
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from home_search_api.db import get_session

logger = logging.getLogger(__name__)


def create_app() -> FastAPI:
    app = FastAPI(title="Home Search API", version="0.1.0")

    @app.get("/health", tags=["health"])
    def health(session: Annotated[Session, Depends(get_session)]) -> JSONResponse:
        """Public liveness check: the service runs and the database answers ``SELECT 1``."""
        try:
            session.execute(text("SELECT 1"))
        except SQLAlchemyError:
            logger.exception("health check: database unreachable")
            return JSONResponse({"status": "unavailable"}, status_code=503)
        return JSONResponse({"status": "ok"})

    return app


app = create_app()
