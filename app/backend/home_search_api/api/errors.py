"""The single error envelope: ``{"error": {"code", "message", "field", "details"}}``.

Every error the API returns goes through one of the handlers installed here, including 404 and
405 from routing and unexpected exceptions (generic 500, details only in the server log).
"""

import logging
from typing import Any

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException as StarletteHTTPException

logger = logging.getLogger("home_search_api.errors")

NO_STORE_HEADERS = {"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"}


class ApiError(Exception):
    """A domain error with a known status and code (for example ``unknown_city``)."""

    def __init__(
        self,
        status_code: int,
        code: str,
        message: str,
        field: str | None = None,
        headers: dict[str, str] | None = None,
    ) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.code = code
        self.message = message
        self.field = field
        self.headers = headers or {}


def error_response(
    status_code: int,
    code: str,
    message: str,
    field: str | None = None,
    details: list[dict[str, Any]] | None = None,
    headers: dict[str, str] | None = None,
) -> JSONResponse:
    body = {"error": {"code": code, "message": message, "field": field, "details": details or []}}
    return JSONResponse(
        body, status_code=status_code, headers={**NO_STORE_HEADERS, **(headers or {})}
    )


async def _api_error(_: Request, exc: Exception) -> JSONResponse:
    if not isinstance(exc, ApiError):  # pragma: no cover - registered for this type only
        raise exc
    return error_response(exc.status_code, exc.code, exc.message, exc.field, headers=exc.headers)


def _field_of(loc: tuple[int | str, ...]) -> str | None:
    # FastAPI locations look like ("query", "minPrice"); the first part is the source.
    parts = [str(part) for part in loc[1:]]
    return ".".join(parts) if parts else None


async def _validation_error(_: Request, exc: Exception) -> JSONResponse:
    if not isinstance(
        exc, RequestValidationError
    ):  # pragma: no cover - registered for this type only
        raise exc
    details: list[dict[str, Any]] = []
    for err in exc.errors():
        field = _field_of(tuple(err.get("loc", ())))
        if err.get("type") == "extra_forbidden":
            code, message = "unknown_parameter", f"Unknown parameter '{field}'."
        else:
            code, message = "invalid_parameter", f"{field}: {err['msg']}."
        details.append({"field": field, "code": code, "message": message})
    if not details:  # pragma: no cover - FastAPI always reports at least one error
        return error_response(422, "invalid_parameter", "Invalid request.")
    first = details[0]
    summary = first["message"] if len(details) == 1 else f"{len(details)} invalid parameters."
    return error_response(422, first["code"], summary, first["field"], details)


_HTTP_CODES = {404: ("not_found", "Not found."), 405: ("method_not_allowed", "Method not allowed.")}


async def _http_error(_: Request, exc: Exception) -> JSONResponse:
    if not isinstance(
        exc, StarletteHTTPException
    ):  # pragma: no cover - registered for this type only
        raise exc
    code, message = _HTTP_CODES.get(exc.status_code, ("http_error", "Request failed."))
    return error_response(exc.status_code, code, message, headers=dict(exc.headers or {}))


async def _unexpected_error(request: Request, exc: Exception) -> JSONResponse:
    request_id = getattr(request.state, "request_id", "-")
    logger.error(
        "unhandled error request_id=%s method=%s path=%s",
        request_id,
        request.method,
        request.url.path,
        exc_info=exc,
    )
    return error_response(500, "internal_error", "Internal server error.")


def install_error_handlers(app: FastAPI) -> None:
    app.add_exception_handler(ApiError, _api_error)
    app.add_exception_handler(RequestValidationError, _validation_error)
    app.add_exception_handler(StarletteHTTPException, _http_error)
    app.add_exception_handler(Exception, _unexpected_error)
