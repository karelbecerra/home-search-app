from collections.abc import Callable, Iterator
from pathlib import Path

import pytest
from alembic import command
from alembic.config import Config
from sqlalchemy import Engine

from home_search_api.config import BACKEND_DIR, Settings, get_settings
from home_search_api.db import make_engine


@pytest.fixture
def database_url(tmp_path: Path) -> str:
    """A fresh SQLite file migrated to head with the real Alembic migrations."""
    url = f"sqlite:///{tmp_path / 'test.db'}"
    config = Config(str(BACKEND_DIR / "alembic.ini"))
    config.set_main_option("sqlalchemy.url", url)
    config.attributes["configure_logger"] = False
    command.upgrade(config, "head")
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

    def _make(sample_path: Path | None = None, demo_path: Path | None = None) -> Settings:
        return Settings(
            database_url=database_url,
            sample_path=sample_path or get_settings().sample_path,
            demo_path=demo_path or tmp_path / "no-demo.json",
        )

    return _make
