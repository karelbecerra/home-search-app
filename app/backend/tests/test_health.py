from collections.abc import Iterator

from fastapi.testclient import TestClient
from sqlalchemy import Engine, create_engine
from sqlalchemy.orm import Session

from home_search_api.db import get_session, make_session_factory
from home_search_api.main import create_app


def _client_for(engine: Engine) -> TestClient:
    app = create_app()

    def _session() -> Iterator[Session]:
        with make_session_factory(engine)() as session:
            yield session

    app.dependency_overrides[get_session] = _session
    return TestClient(app)


def test_health_reports_ok_when_database_is_reachable(engine: Engine) -> None:
    response = _client_for(engine).get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_reports_unavailable_when_database_is_unreachable() -> None:
    broken = create_engine("sqlite:////nonexistent-dir/x.db")
    response = _client_for(broken).get("/health")
    assert response.status_code == 503
    assert response.json() == {"status": "unavailable"}


def test_health_needs_no_credentials_and_reveals_nothing_else(engine: Engine) -> None:
    response = _client_for(engine).get("/health")
    assert set(response.json()) == {"status"}
