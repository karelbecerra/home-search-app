"""Read-only serving (change add-vercel-deployment): the bundled database on a read-only
filesystem. A read-only directory stands in for the deployment's filesystem."""

from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from sqlalchemy import Engine, text
from sqlalchemy.exc import OperationalError

from home_search_api.config import ConfigError, Settings
from home_search_api.db import make_engine
from home_search_api.main import create_app
from tests.conftest import TEST_API_KEY, migrate, sample_records, seed_records


@pytest.fixture
def read_only_db(tmp_path: Path) -> Iterator[Path]:
    """A migrated, seeded database file inside a directory that is then made read-only."""
    folder = tmp_path / "bundle"
    folder.mkdir()
    path = folder / "home_search.db"
    url = f"sqlite:///{path}"
    migrate(url)
    engine = make_engine(url)
    seed_records(engine, sample_records())
    engine.dispose()
    path.chmod(0o444)
    folder.chmod(0o555)
    yield path
    folder.chmod(0o755)
    path.chmod(0o644)


@pytest.fixture
def read_only_engine(read_only_db: Path) -> Iterator[Engine]:
    engine = make_engine(f"sqlite:///{read_only_db}", read_only=True)
    yield engine
    engine.dispose()


def test_setting_is_off_by_default_and_parsed_from_the_environment(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    assert Settings(api_keys=TEST_API_KEY).database_read_only is False  # type: ignore[arg-type]
    monkeypatch.setenv("HS_DATABASE_READ_ONLY", "true")
    assert Settings().database_read_only is True


def test_read_only_engine_reads_but_never_writes(read_only_engine: Engine) -> None:
    with read_only_engine.connect() as conn:
        assert conn.execute(text("SELECT count(*) FROM listings")).scalar_one() == 12
    with read_only_engine.connect() as conn, pytest.raises(OperationalError):
        conn.execute(text("DELETE FROM listings"))


def test_read_only_engine_refuses_writes_even_on_a_writable_file(database_url: str) -> None:
    engine = make_engine(database_url, read_only=True)
    try:
        with engine.connect() as conn, pytest.raises(OperationalError, match="readonly"):
            conn.execute(text("DELETE FROM listings"))
    finally:
        engine.dispose()


def test_read_only_engine_creates_no_files(read_only_db: Path, read_only_engine: Engine) -> None:
    before = sorted(p.name for p in read_only_db.parent.iterdir())
    with read_only_engine.connect() as conn:
        conn.execute(text("SELECT * FROM listings")).all()
    assert sorted(p.name for p in read_only_db.parent.iterdir()) == before == ["home_search.db"]


def test_app_serves_searches_and_health_from_a_read_only_database(
    read_only_db: Path, make_app: Callable[..., FastAPI]
) -> None:
    app = make_app(database_url=f"sqlite:///{read_only_db}", database_read_only=True)
    client = TestClient(app, headers={"X-API-Key": TEST_API_KEY})
    assert client.get("/health").json() == {"status": "ok"}
    response = client.get("/v1/listings", params={"city": "Vienna"})
    assert response.status_code == 200
    assert response.json()["total"] > 0


def test_missing_database_file_refuses_to_start(
    tmp_path: Path, make_settings: Callable[..., Settings]
) -> None:
    missing = tmp_path / "missing.db"
    settings = make_settings(database_url=f"sqlite:///{missing}", database_read_only=True)
    with pytest.raises(ConfigError) as exc_info:
        create_app(settings)
    message = str(exc_info.value)
    assert "HS_DATABASE_READ_ONLY" in message
    assert "missing.db" in message
    assert TEST_API_KEY not in message
    assert not missing.exists()
