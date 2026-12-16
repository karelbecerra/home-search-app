import hashlib
import json
from collections.abc import Callable
from datetime import date
from pathlib import Path
from typing import Any

import pytest
from sqlalchemy import Engine, select, text
from sqlalchemy.orm import Session

from home_search_api.config import Settings, get_settings
from home_search_api.ingest.seed import main
from home_search_api.models import Listing
from tests.factories import demo_item, sample_item, write_json

TODAY = date(2026, 12, 16)
MakeSettings = Callable[..., Settings]


def _real_sample() -> list[dict[str, Any]]:
    data: list[dict[str, Any]] = json.loads(get_settings().sample_path.read_text())
    return data


def _demo_fixture(tmp_path: Path) -> Path:
    return write_json(
        tmp_path / "demo.json",
        [
            demo_item(id="DT1", address="9 Demo Rd", listedDaysAgo=0),
            demo_item(id="DT2", source="MLS_B", address="9 Demo Road", listedDaysAgo=3),
            demo_item(id="DT3", address="11 Demo Ln", city="Reston", listedDaysAgo=6),
        ],
    )


def _seed(settings: Settings, *args: str, today: date = TODAY) -> int:
    return main(list(args), settings=settings, today=today)


def _rows(engine: Engine) -> list[Listing]:
    with Session(engine) as session:
        return list(session.scalars(select(Listing).order_by(Listing.source, Listing.source_id)))


def _canonical_ids(engine: Engine) -> list[str]:
    return sorted(r.source_id for r in _rows(engine) if r.is_canonical)


def _snapshot(engine: Engine) -> list[tuple[Any, ...]]:
    with engine.connect() as conn:
        return [tuple(r) for r in conn.execute(text("SELECT * FROM listings ORDER BY pk"))]


def test_sample_alone_gives_12_stored_and_8_canonical(
    make_settings: MakeSettings, engine: Engine
) -> None:
    assert _seed(make_settings(), "--no-demo") == 0
    assert len(_rows(engine)) == 12
    assert _canonical_ids(engine) == ["A1", "A2", "A3", "A4", "A5", "A6", "A7", "B10"]


def test_merged_property_reports_other_feed(make_settings: MakeSettings, engine: Engine) -> None:
    from home_search_api.ingest.merge import merge

    _seed(make_settings(), "--no-demo")
    groups = {g.canonical.source_id: g for g in merge(_rows(engine))}
    assert groups["A1"].other_sources == ["MLS_B"]
    assert groups["A4"].other_sources == []


def test_full_seed_marks_demo_rows_and_converts_dates(
    make_settings: MakeSettings, engine: Engine, tmp_path: Path
) -> None:
    assert _seed(make_settings(demo_path=_demo_fixture(tmp_path))) == 0
    rows = {r.source_id: r for r in _rows(engine)}
    assert len(rows) == 15
    assert rows["DT1"].is_demo
    assert not rows["A1"].is_demo
    assert rows["DT1"].listed_date == TODAY
    assert rows["DT3"].listed_date == date(2026, 12, 10)
    # DT1 (today) beats DT2 (3 days ago) for the same property.
    assert rows["DT1"].is_canonical
    assert not rows["DT2"].is_canonical


def test_reseed_refreshes_demo_dates(
    make_settings: MakeSettings, engine: Engine, tmp_path: Path
) -> None:
    settings = make_settings(demo_path=_demo_fixture(tmp_path))
    _seed(settings, today=date(2026, 12, 16))
    _seed(settings, today=date(2026, 12, 20))
    rows = {r.source_id: r for r in _rows(engine)}
    assert rows["DT3"].listed_date == date(2026, 12, 14)


def test_seeding_twice_is_idempotent(
    make_settings: MakeSettings, engine: Engine, tmp_path: Path
) -> None:
    settings = make_settings(demo_path=_demo_fixture(tmp_path))
    _seed(settings)
    first = _snapshot(engine)
    assert _seed(settings) == 0
    assert _snapshot(engine) == first


def test_no_demo_after_full_seed_removes_demo_rows(
    make_settings: MakeSettings, engine: Engine, tmp_path: Path
) -> None:
    settings = make_settings(demo_path=_demo_fixture(tmp_path))
    _seed(settings)
    assert len(_rows(engine)) == 15
    assert _seed(settings, "--no-demo") == 0
    rows = _rows(engine)
    assert len(rows) == 12
    assert not any(r.is_demo for r in rows)
    assert _canonical_ids(engine) == ["A1", "A2", "A3", "A4", "A5", "A6", "A7", "B10"]


def test_invalid_record_leaves_database_unchanged(
    make_settings: MakeSettings, engine: Engine, tmp_path: Path, capsys: pytest.CaptureFixture[str]
) -> None:
    _seed(make_settings(), "--no-demo")
    before = _snapshot(engine)

    records = _real_sample()[:11]
    records[0] = {**records[0], "price": 1}  # a valid change that must not be applied
    records.append(sample_item(id="BAD", price=-1))
    bad_sample = write_json(tmp_path / "bad.json", records)

    assert _seed(make_settings(sample_path=bad_sample), "--no-demo") == 1
    assert _snapshot(engine) == before
    assert "bad.json[11] (MLS_A, BAD) field 'price'" in capsys.readouterr().err


def test_invalid_demo_file_aborts_the_whole_run(
    make_settings: MakeSettings, engine: Engine, tmp_path: Path
) -> None:
    bad_demo = write_json(tmp_path / "demo.json", [demo_item(listedDate="2026-12-01")])
    assert _seed(make_settings(demo_path=bad_demo)) == 1
    assert _rows(engine) == []


def test_newer_duplicate_becomes_canonical(
    make_settings: MakeSettings, engine: Engine, tmp_path: Path
) -> None:
    _seed(make_settings(), "--no-demo")
    newer = sample_item(
        id="B99", source="MLS_B", address="123 Main St., Apt 4B", listedDate="2026-09-10"
    )
    sample_plus = write_json(tmp_path / "sample.json", [*_real_sample(), newer])
    assert _seed(make_settings(sample_path=sample_plus), "--no-demo") == 0
    canonical = _canonical_ids(engine)
    assert "B99" in canonical
    assert "A1" not in canonical
    assert len(canonical) == 8


def test_reingesting_a_record_updates_it_in_place(
    make_settings: MakeSettings, engine: Engine, tmp_path: Path
) -> None:
    _seed(make_settings(), "--no-demo")
    pk_before = {r.source_id: r.pk for r in _rows(engine)}
    changed = [{**r, "price": 455000} if r["id"] == "A1" else r for r in _real_sample()]
    _seed(make_settings(sample_path=write_json(tmp_path / "s.json", changed)), "--no-demo")
    rows = {r.source_id: r for r in _rows(engine)}
    assert len(rows) == 12
    assert rows["A1"].price == 455000
    assert {k: r.pk for k, r in rows.items()} == pk_before


def test_same_id_in_two_sources_is_stored_twice(
    make_settings: MakeSettings, engine: Engine, tmp_path: Path
) -> None:
    sample = write_json(
        tmp_path / "s.json",
        [sample_item(id="X1"), sample_item(id="X1", source="MLS_B", address="2 Other St")],
    )
    assert _seed(make_settings(sample_path=sample), "--no-demo") == 0
    assert [(r.source, r.source_id) for r in _rows(engine)] == [("MLS_A", "X1"), ("MLS_B", "X1")]


def test_sample_file_is_not_modified(make_settings: MakeSettings, tmp_path: Path) -> None:
    path = get_settings().sample_path
    before = hashlib.sha256(path.read_bytes()).hexdigest()
    _seed(make_settings(demo_path=_demo_fixture(tmp_path)))
    _seed(make_settings(), "--no-demo")
    assert hashlib.sha256(path.read_bytes()).hexdigest() == before


def test_unmigrated_database_fails_cleanly(tmp_path: Path) -> None:
    settings = Settings(
        database_url=f"sqlite:///{tmp_path / 'empty.db'}",
        sample_path=get_settings().sample_path,
    )
    assert main(["--no-demo"], settings=settings, today=TODAY) == 1
