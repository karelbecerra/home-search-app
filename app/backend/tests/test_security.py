import logging
from collections.abc import Callable

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from home_search_api.api.security import is_valid_key
from home_search_api.config import Settings
from tests.conftest import SECOND_API_KEY, TEST_API_KEY

WRONG_KEY = "wrong-key-" + "z" * 32


@pytest.mark.parametrize("path", ["/v1/listings", "/v1/cities"])
def test_missing_and_wrong_key_get_identical_401(
    make_app: Callable[..., FastAPI], path: str
) -> None:
    client = TestClient(make_app())
    missing = client.get(path)
    wrong = client.get(path, headers={"X-API-Key": WRONG_KEY})
    for response in (missing, wrong):
        assert response.status_code == 401
        assert response.headers["www-authenticate"] == "ApiKey"
        assert response.json()["error"]["code"] == "unauthorized"
        assert "items" not in response.json()
    assert missing.content == wrong.content


def test_valid_key_is_accepted(make_app: Callable[..., FastAPI]) -> None:
    response = TestClient(make_app()).get("/v1/cities", headers={"X-API-Key": TEST_API_KEY})
    assert response.status_code == 200


def test_both_rotation_keys_are_accepted(make_app: Callable[..., FastAPI]) -> None:
    client = TestClient(make_app(api_keys=f"{TEST_API_KEY},{SECOND_API_KEY}"))
    for key in (TEST_API_KEY, SECOND_API_KEY):
        assert client.get("/v1/cities", headers={"X-API-Key": key}).status_code == 200
    assert client.get("/v1/cities", headers={"X-API-Key": WRONG_KEY}).status_code == 401


def test_authentication_runs_before_parameter_validation(
    make_app: Callable[..., FastAPI],
) -> None:
    response = TestClient(make_app()).get("/v1/listings", params={"pageSize": 0, "bogus": 1})
    assert response.status_code == 401


def test_empty_or_prefix_keys_do_not_match() -> None:
    settings = Settings(api_keys=TEST_API_KEY)  # type: ignore[arg-type]
    assert is_valid_key(TEST_API_KEY, settings)
    for candidate in (None, "", TEST_API_KEY[:-1], TEST_API_KEY + "x", TEST_API_KEY.upper()):
        assert not is_valid_key(candidate, settings)


@pytest.mark.parametrize("method", ["POST", "PUT", "PATCH", "DELETE"])
def test_write_methods_are_rejected_with_405(make_app: Callable[..., FastAPI], method: str) -> None:
    client = TestClient(make_app(), headers={"X-API-Key": TEST_API_KEY})
    response = client.request(method, "/v1/listings")
    assert response.status_code == 405
    assert response.headers["allow"] == "GET"


def test_keys_never_appear_in_logs_or_responses(
    make_app: Callable[..., FastAPI], caplog: pytest.LogCaptureFixture
) -> None:
    client = TestClient(make_app())
    with caplog.at_level(logging.DEBUG):
        rejected = client.get("/v1/listings", headers={"X-API-Key": WRONG_KEY})
        accepted = client.get("/v1/listings", headers={"X-API-Key": TEST_API_KEY})
    assert any("rejected request" in r.getMessage() for r in caplog.records)
    for key in (WRONG_KEY, TEST_API_KEY):
        assert key not in caplog.text
        assert key not in rejected.text
        assert key not in accepted.text
        assert key not in str(dict(rejected.headers))
