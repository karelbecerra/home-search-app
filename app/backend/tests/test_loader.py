from datetime import date
from pathlib import Path

import pytest

from home_search_api.ingest.loader import DatasetValidationError, load_datasets
from tests.factories import demo_item, sample_item, write_json

TODAY = date(2026, 12, 16)


def _errors(sample: list[object], tmp_path: Path, demo: list[object] | None = None) -> list[str]:
    sample_path = write_json(tmp_path / "sample.json", sample)
    demo_path = write_json(tmp_path / "demo.json", demo) if demo is not None else None
    with pytest.raises(DatasetValidationError) as exc_info:
        load_datasets(sample_path, demo_path, today=TODAY)
    return [str(e) for e in exc_info.value.errors]


def test_valid_sample_is_loaded(tmp_path: Path) -> None:
    path = write_json(tmp_path / "sample.json", [sample_item()])
    (record,) = load_datasets(path, None, today=TODAY)
    assert record.identity == ("MLS_A", "T1")
    assert record.listed_date == date(2026, 9, 1)
    assert record.bathrooms == 2.0
    assert record.is_demo is False


def test_negative_price_names_record_and_field(tmp_path: Path) -> None:
    errors = _errors([sample_item(), sample_item(id="T2", price=-1)], tmp_path)
    assert errors == [
        "sample.json[1] (MLS_A, T2) field 'price': Input should be greater than or equal to 0"
    ]


def test_unknown_status_is_rejected(tmp_path: Path) -> None:
    (error,) = _errors([sample_item(status="archived")], tmp_path)
    assert "(MLS_A, T1) field 'status'" in error


@pytest.mark.parametrize("bad_date", ["2026-13-01", "09/01/2026", "", 20260901])
def test_bad_date_is_rejected(tmp_path: Path, bad_date: object) -> None:
    (error,) = _errors([sample_item(listedDate=bad_date)], tmp_path)
    assert "field 'listedDate'" in error


@pytest.mark.parametrize(
    ("field", "value"),
    [("price", "450000"), ("bedrooms", 2.5), ("bedrooms", True), ("city", 5)],
)
def test_wrong_types_are_not_coerced(tmp_path: Path, field: str, value: object) -> None:
    (error,) = _errors([sample_item(**{field: value})], tmp_path)
    assert f"field '{field}'" in error


def test_missing_and_unknown_fields_are_rejected(tmp_path: Path) -> None:
    item = sample_item(extra="x")
    del item["city"]
    errors = _errors([item], tmp_path)
    assert any("field 'city': Field required" in e for e in errors)
    assert any("field 'extra'" in e for e in errors)


def test_all_errors_across_files_are_collected(tmp_path: Path) -> None:
    errors = _errors(
        [sample_item(price=-1), sample_item(id="T2", sqft=-5)],
        tmp_path,
        demo=[demo_item(bedrooms=-1)],
    )
    assert len(errors) == 3
    assert errors[2].startswith("demo.json[0] (MLS_A, DT1) field 'bedrooms'")


def test_demo_listed_days_ago_is_converted_from_today(tmp_path: Path) -> None:
    sample_path = write_json(tmp_path / "sample.json", [])
    demo_path = write_json(tmp_path / "demo.json", [demo_item(listedDaysAgo=6)])
    (record,) = load_datasets(sample_path, demo_path, today=date(2026, 12, 16))
    assert record.listed_date == date(2026, 12, 10)
    assert record.is_demo is True
    (later,) = load_datasets(sample_path, demo_path, today=date(2026, 12, 20))
    assert later.listed_date == date(2026, 12, 14)


def test_demo_listed_days_ago_zero_is_today(tmp_path: Path) -> None:
    sample_path = write_json(tmp_path / "sample.json", [])
    demo_path = write_json(tmp_path / "demo.json", [demo_item(listedDaysAgo=0)])
    (record,) = load_datasets(sample_path, demo_path, today=TODAY)
    assert record.listed_date == TODAY


def test_demo_record_with_both_date_fields_is_rejected(tmp_path: Path) -> None:
    (error,) = _errors([], tmp_path, demo=[demo_item(listedDate="2026-12-01")])
    assert error.startswith("demo.json[0] (MLS_A, DT1)")
    assert "not both" in error


def test_demo_record_with_neither_date_field_is_rejected(tmp_path: Path) -> None:
    item = demo_item()
    del item["listedDaysAgo"]
    (error,) = _errors([], tmp_path, demo=[item])
    assert "field 'listedDaysAgo': Field required" in error


def test_demo_record_with_only_listed_date_is_rejected(tmp_path: Path) -> None:
    item = demo_item(listedDate="2026-12-01")
    del item["listedDaysAgo"]
    (error,) = _errors([], tmp_path, demo=[item])
    assert "instead of listedDate" in error


def test_negative_listed_days_ago_is_rejected(tmp_path: Path) -> None:
    (error,) = _errors([], tmp_path, demo=[demo_item(listedDaysAgo=-1)])
    assert "field 'listedDaysAgo'" in error


def test_duplicate_identity_within_a_run_is_rejected(tmp_path: Path) -> None:
    (error,) = _errors([sample_item(), sample_item(price=1)], tmp_path)
    assert "(MLS_A, T1)" in error
    assert "duplicate (source, id)" in error


def test_same_id_in_two_sources_is_allowed(tmp_path: Path) -> None:
    path = write_json(
        tmp_path / "s.json", [sample_item(id="X1"), sample_item(source="MLS_B", id="X1")]
    )
    assert len(load_datasets(path, None, today=TODAY)) == 2


def test_missing_file_and_non_array_are_reported(tmp_path: Path) -> None:
    sample_path = write_json(tmp_path / "sample.json", {"not": "an array"})
    with pytest.raises(DatasetValidationError) as exc_info:
        load_datasets(sample_path, tmp_path / "missing.json", today=TODAY)
    messages = [str(e) for e in exc_info.value.errors]
    assert messages[0] == "sample.json: top level must be a JSON array"
    assert messages[1].startswith("missing.json: file not found")


def test_invalid_json_is_reported(tmp_path: Path) -> None:
    path = tmp_path / "sample.json"
    path.write_text("[{", encoding="utf-8")
    with pytest.raises(DatasetValidationError) as exc_info:
        load_datasets(path, None, today=TODAY)
    assert "cannot read JSON" in str(exc_info.value.errors[0])
