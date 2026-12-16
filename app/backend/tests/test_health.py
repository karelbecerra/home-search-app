from collections.abc import Callable

from fastapi import FastAPI
from fastapi.testclient import TestClient


def test_health_reports_ok_when_database_is_reachable(make_app: Callable[..., FastAPI]) -> None:
    response = TestClient(make_app()).get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_reports_unavailable_when_database_is_unreachable(
    make_app: Callable[..., FastAPI],
) -> None:
    app = make_app(database_url="sqlite:////nonexistent-dir/x.db")
    response = TestClient(app).get("/health")
    assert response.status_code == 503
    assert response.json() == {"status": "unavailable"}
