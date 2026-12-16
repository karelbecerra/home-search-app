import os

# Isolate tests from the developer's environment and .env before any app module is imported
# (``home_search_api.main`` builds an app at import time and requires an API key).
for _name in [n for n in os.environ if n.startswith("HS_")]:
    del os.environ[_name]
TEST_API_KEY = "test-key-" + "x" * 32
SECOND_API_KEY = "rotated-key-" + "y" * 32
os.environ["HS_API_KEYS"] = TEST_API_KEY

from collections.abc import Callable, Iterator, Sequence  # noqa: E402
from datetime import date  # noqa: E402
from pathlib import Path  # noqa: E402
from typing import Any  # noqa: E402

import pytest  # noqa: E402
from alembic import command  # noqa: E402
from alembic.config import Config  # noqa: E402
from fastapi import FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import Engine  # noqa: E402

from home_search_api.api.routes import get_today  # noqa: E402
from home_search_api.config import BACKEND_DIR, Settings, get_settings  # noqa: E402
from home_search_api.db import make_engine, make_session_factory  # noqa: E402
from home_search_api.ingest.loader import load_datasets  # noqa: E402
from home_search_api.ingest.records import ListingRecord  # noqa: E402
from home_search_api.ingest.seed import apply_seed  # noqa: E402
from home_search_api.main import create_app  # noqa: E402

Settings.model_config["env_file"] = None
get_settings.cache_clear()

TODAY = date(2026, 12, 16)


def migrate(url: str) -> None:
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("sqlalchemy.url", url)
    config.attributes["configure_logger"] = False
    command.upgrade(config, "head")


@pytest.fixture
def database_url(tmp_path: Path) -> str:
    """A fresh SQLite file migrated to head with the real Alembic migrations."""
    url = f"sqlite:///{tmp_path / 'test.db'}"
    migrate(url)
    return url


@pytest.fixture
def engine(database_url: str) -> Iterator[Engine]:
    engine = make_engine(database_url)
    yield engine
    engine.dispose()


@pytest.fixture
def make_settings(database_url: str, tmp_path: Path) -> Callable[..., Settings]:
    """Settings pointing at the test database. Defaults to the real sample file and a
    missing demo file; tests pass their own fixture paths."""

    def _make(
        sample_path: Path | None = None, demo_path: Path | None = None, **overrides: Any
    ) -> Settings:
        values: dict[str, Any] = {
            "database_url": database_url,
            "sample_path": sample_path or get_settings().sample_path,
            "demo_path": demo_path or tmp_path / "no-demo.json",
            "api_keys": TEST_API_KEY,
            **overrides,
        }
        return Settings(**values)

    return _make


def seed_records(engine: Engine, records: Sequence[ListingRecord]) -> None:
    with make_session_factory(engine).begin() as session:
        apply_seed(session, records, remove_demo=False)


def sample_records() -> list[ListingRecord]:
    return load_datasets(get_settings().sample_path, None, today=TODAY)


@pytest.fixture
def make_app(make_settings: Callable[..., Settings]) -> Iterator[Callable[..., FastAPI]]:
    """An app on the test database with "today" frozen at TODAY."""
    apps: list[FastAPI] = []

    def _make(today: date = TODAY, **overrides: Any) -> FastAPI:
        app = create_app(make_settings(**overrides))
        app.dependency_overrides[get_today] = lambda: today
        apps.append(app)
        return app

    yield _make
    for app in apps:
        app.state.engine.dispose()


@pytest.fixture
def client(make_app: Callable[..., FastAPI]) -> TestClient:
    """Authenticated client (sends the test API key) on an empty, migrated database."""
    return TestClient(make_app(), headers={"X-API-Key": TEST_API_KEY})
