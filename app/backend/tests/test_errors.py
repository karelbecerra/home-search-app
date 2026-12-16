import logging
from collections.abc import Callable

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from home_search_api.api.errors import ApiError
from tests.conftest import TEST_API_KEY

ENVELOPE_KEYS = {"code", "message", "field", "details"}


def _authed(app: FastAPI, **kwargs: bool) -> TestClient:
    return TestClient(app, headers={"X-API-Key": TEST_API_KEY}, **kwargs)


def test_api_error_uses_the_envelope(client: TestClient) -> None:
    response = client.get("/v1/listings", params={"minPrice": 600000, "maxPrice": 400000})
    assert response.status_code == 400
    error = response.json()["error"]
    assert set(error) == ENVELOPE_KEYS
    assert error["code"] == "invalid_price_range"
    assert error["field"] == "minPrice"
    assert error["details"] == []


def test_single_invalid_parameter(client: TestClient) -> None:
    response = client.get("/v1/listings", params={"minPrice": "abc"})
    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "invalid_parameter"
    assert error["field"] == "minPrice"
    assert error["message"].startswith("minPrice:")
    assert "abc" not in error["message"]
    assert [d["field"] for d in error["details"]] == ["minPrice"]


def test_several_invalid_parameters_are_all_listed(client: TestClient) -> None:
    response = client.get("/v1/listings", params={"minPrice": "abc", "pageSize": 0})
    assert response.status_code == 422
    error = response.json()["error"]
    assert error["message"] == "2 invalid parameters."
    assert error["field"] == "minPrice"
    assert {d["field"]: d["code"] for d in error["details"]} == {
        "minPrice": "invalid_parameter",
        "pageSize": "invalid_parameter",
    }


def test_unknown_parameter(client: TestClient) -> None:
    response = client.get("/v1/listings", params={"minprice": 100000})
    assert response.status_code == 422
    error = response.json()["error"]
    assert error["code"] == "unknown_parameter"
    assert error["field"] == "minprice"


def test_not_found_and_method_not_allowed_use_the_envelope(client: TestClient) -> None:
    missing = client.get("/v1/nope")
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "not_found"
    post = client.post("/v1/listings")
    assert post.status_code == 405
    assert post.json()["error"]["code"] == "method_not_allowed"
    assert post.headers["allow"] == "GET"


def test_unexpected_error_is_generic_and_logged(
    make_app: Callable[..., FastAPI], caplog: pytest.LogCaptureFixture
) -> None:
    app = make_app()

    @app.get("/v1/boom")
    def boom() -> None:
        raise RuntimeError("secret internals: SELECT * FROM listings at /srv/app.py")

    with caplog.at_level(logging.ERROR, logger="home_search_api.errors"):
        response = _authed(app, raise_server_exceptions=False).get("/v1/boom")

    assert response.status_code == 500
    assert response.json() == {
        "error": {
            "code": "internal_error",
            "message": "Internal server error.",
            "field": None,
            "details": [],
        }
    }
    assert "secret internals" not in response.text
    assert response.headers["cache-control"] == "no-store"
    record = next(r for r in caplog.records if "unhandled error" in r.getMessage())
    assert "request_id=" in record.getMessage()
    assert record.exc_info is not None


def test_domain_error_type_carries_headers() -> None:
    error = ApiError(401, "unauthorized", "nope", headers={"WWW-Authenticate": "ApiKey"})
    assert error.headers == {"WWW-Authenticate": "ApiKey"}
