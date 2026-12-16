import logging
from collections.abc import Callable

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from tests.conftest import TEST_API_KEY


@pytest.mark.parametrize("path", ["/docs", "/redoc", "/openapi.json"])
def test_docs_are_off_by_default(make_app: Callable[..., FastAPI], path: str) -> None:
    assert TestClient(make_app()).get(path).status_code == 404


@pytest.mark.parametrize("path", ["/docs", "/redoc", "/openapi.json"])
def test_docs_can_be_enabled(make_app: Callable[..., FastAPI], path: str) -> None:
    assert TestClient(make_app(enable_docs=True)).get(path).status_code == 200


def test_openapi_documents_the_api_key_scheme(make_app: Callable[..., FastAPI]) -> None:
    schema = TestClient(make_app(enable_docs=True)).get("/openapi.json").json()
    assert schema["components"]["securitySchemes"]["APIKeyHeader"]["name"] == "X-API-Key"


def test_no_cors_headers_by_default(make_app: Callable[..., FastAPI]) -> None:
    client = TestClient(make_app(), headers={"X-API-Key": TEST_API_KEY})
    response = client.get("/v1/cities", headers={"Origin": "http://evil.example"})
    assert "access-control-allow-origin" not in response.headers
    preflight = client.options(
        "/v1/cities",
        headers={"Origin": "http://evil.example", "Access-Control-Request-Method": "GET"},
    )
    assert "access-control-allow-origin" not in preflight.headers


def test_cors_only_for_explicit_origins(make_app: Callable[..., FastAPI]) -> None:
    app = make_app(cors_origins="http://localhost:3000")
    client = TestClient(app, headers={"X-API-Key": TEST_API_KEY})
    allowed = client.get("/v1/cities", headers={"Origin": "http://localhost:3000"})
    assert allowed.headers["access-control-allow-origin"] == "http://localhost:3000"
    assert "access-control-allow-credentials" not in allowed.headers
    foreign = client.get("/v1/cities", headers={"Origin": "http://evil.example"})
    assert "access-control-allow-origin" not in foreign.headers


def test_health_is_public_and_minimal(make_app: Callable[..., FastAPI]) -> None:
    response = TestClient(make_app()).get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
    assert response.headers["x-content-type-options"] == "nosniff"


def test_v1_responses_are_not_cached_and_not_sniffed(make_app: Callable[..., FastAPI]) -> None:
    client = TestClient(make_app(), headers={"X-API-Key": TEST_API_KEY})
    for response in (client.get("/v1/cities"), TestClient(make_app()).get("/v1/cities")):
        assert response.headers["cache-control"] == "no-store"
        assert response.headers["x-content-type-options"] == "nosniff"


def test_request_log_has_path_and_status_but_no_query_or_headers(
    make_app: Callable[..., FastAPI], caplog: pytest.LogCaptureFixture
) -> None:
    client = TestClient(make_app(), headers={"X-API-Key": TEST_API_KEY})
    with caplog.at_level(logging.INFO, logger="home_search_api.access"):
        client.get("/v1/listings", params={"keyword": "private-search-term"})
    (line,) = [r.getMessage() for r in caplog.records if r.name == "home_search_api.access"]
    assert line.startswith("GET /v1/listings 200 ")
    assert "private-search-term" not in line
    assert TEST_API_KEY not in line


def test_app_refuses_to_start_without_a_key(make_app: Callable[..., FastAPI]) -> None:
    from home_search_api.config import ConfigError

    with pytest.raises(ConfigError, match="HS_API_KEYS"):
        make_app(api_keys="")
