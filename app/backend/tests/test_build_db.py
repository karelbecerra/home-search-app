"""One-step database build (migrate + seed), the deploy-time build of change
add-vercel-deployment."""

from collections.abc import Callable
from datetime import date, timedelta
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import Session

from home_search_api.config import Settings
from home_search_api.db import make_engine
from home_search_api.ingest.build_db import main
from home_search_api.models import Listing
from tests.factories import demo_item, sample_item, write_json

TODAY = date(2026, 12, 16)


def _rows(url: str) -> list[Listing]:
    engine = make_engine(url)
    try:
        with Session(engine) as session:
            return list(session.scalars(select(Listing)))
    finally:
        engine.dispose()


def _build(settings: Settings) -> int:
    return main(settings=settings, today=TODAY, configure_logging=False)


def test_builds_a_fresh_database_with_demo_dates_relative_to_today(
    tmp_path: Path, make_settings: Callable[..., Settings]
) -> None:
    url = f"sqlite:///{tmp_path / 'fresh.db'}"
    demo = write_json(tmp_path / "demo.json", [demo_item(id="DT1", listedDaysAgo=3)])
    settings = make_settings(database_url=url, demo_path=demo)

    assert _build(settings) == 0

    rows = {r.source_id: r for r in _rows(url)}
    assert len(rows) == 13  # 12 sample records + 1 demo record
    assert sum(r.is_canonical for r in rows.values()) == 9
    assert rows["DT1"].listed_date == TODAY - timedelta(days=3)


def test_rebuilding_is_idempotent(tmp_path: Path, make_settings: Callable[..., Settings]) -> None:
    url = f"sqlite:///{tmp_path / 'fresh.db'}"
    demo = write_json(tmp_path / "demo.json", [demo_item(id="DT1")])
    settings = make_settings(database_url=url, demo_path=demo)
    assert _build(settings) == 0
    assert _build(settings) == 0
    assert len(_rows(url)) == 13


def test_invalid_dataset_fails_the_build_and_stores_nothing(
    tmp_path: Path, make_settings: Callable[..., Settings]
) -> None:
    url = f"sqlite:///{tmp_path / 'fresh.db'}"
    sample = write_json(tmp_path / "sample.json", [sample_item(price=-1)])
    settings = make_settings(database_url=url, sample_path=sample)

    assert _build(settings) == 1
    assert _rows(url) == []
