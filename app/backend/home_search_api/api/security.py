"""API-key authentication for every ``/v1`` endpoint (design D-6)."""

import hmac
import logging
from typing import Annotated

from fastapi import Depends, Request
from fastapi.security import APIKeyHeader

from home_search_api.api.errors import ApiError
from home_search_api.config import Settings

logger = logging.getLogger("home_search_api.security")

API_KEY_HEADER = "X-API-Key"

_api_key_header = APIKeyHeader(name=API_KEY_HEADER, auto_error=False)


def is_valid_key(provided: str | None, settings: Settings) -> bool:
    """Compare against every configured key without stopping early (constant time per key)."""
    candidate = (provided or "").encode()
    valid = False
    for key in settings.api_keys:
        valid |= hmac.compare_digest(candidate, key.get_secret_value().encode())
    return valid


def require_api_key(
    request: Request, api_key: Annotated[str | None, Depends(_api_key_header)]
) -> None:
    if not is_valid_key(api_key, request.app.state.settings):
        # Same response for a missing and a wrong key; the key itself is never logged.
        logger.warning(
            "rejected request: missing or invalid API key path=%s request_id=%s",
            request.url.path,
            getattr(request.state, "request_id", "-"),
        )
        raise ApiError(
            401,
            "unauthorized",
            "A valid API key is required.",
            headers={"WWW-Authenticate": "ApiKey"},
        )
