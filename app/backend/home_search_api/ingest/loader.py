"""Read and validate the seed datasets.

Every problem in every file is collected before anything is reported, so one run shows all
errors. Nothing here touches the database.
"""

import json
from collections.abc import Sequence
from dataclasses import dataclass
from datetime import date, timedelta
from pathlib import Path
from typing import Any

from pydantic import BaseModel, ValidationError

from home_search_api.ingest.records import DemoRecord, ListingRecord, SampleRecord


@dataclass(frozen=True)
class RecordError:
    file: str
    position: int | None  # index in the file's top-level array; None for file-level errors
    identity: tuple[str, str] | None  # (source, id) when the record provides them
    field: str | None
    message: str

    def __str__(self) -> str:
        where = self.file if self.position is None else f"{self.file}[{self.position}]"
        if self.identity:
            where += f" ({self.identity[0]}, {self.identity[1]})"
        if self.field:
            where += f" field '{self.field}'"
        return f"{where}: {self.message}"


class DatasetValidationError(Exception):
    def __init__(self, errors: Sequence[RecordError]) -> None:
        self.errors = list(errors)
        super().__init__(f"{len(self.errors)} validation error(s)")


def _read_array(path: Path, errors: list[RecordError]) -> list[Any] | None:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except FileNotFoundError:
        errors.append(RecordError(path.name, None, None, None, f"file not found: {path}"))
        return None
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        errors.append(RecordError(path.name, None, None, None, f"cannot read JSON: {exc}"))
        return None
    if not isinstance(data, list):
        errors.append(RecordError(path.name, None, None, None, "top level must be a JSON array"))
        return None
    return data


def _identity_of(item: Any) -> tuple[str, str] | None:
    if isinstance(item, dict):
        source, ident = item.get("source"), item.get("id")
        if isinstance(source, str) and isinstance(ident, str):
            return (source, ident)
    return None


def _validate_items[M: BaseModel](
    path: Path, items: list[Any], model: type[M], errors: list[RecordError]
) -> list[M]:
    valid = []
    for position, item in enumerate(items):
        try:
            valid.append(model.model_validate(item))
        except ValidationError as exc:
            identity = _identity_of(item)
            for err in exc.errors():
                field = ".".join(str(part) for part in err["loc"]) or None
                errors.append(RecordError(path.name, position, identity, field, err["msg"]))
    return valid


def _to_listing(record: SampleRecord | DemoRecord, listed: date, is_demo: bool) -> ListingRecord:
    return ListingRecord(
        source=record.source,
        source_id=record.id,
        address=record.address,
        city=record.city,
        state=record.state,
        zip=record.zip,
        price=record.price,
        bedrooms=record.bedrooms,
        bathrooms=record.bathrooms,
        sqft=record.sqft,
        latitude=record.latitude,
        longitude=record.longitude,
        listed_date=listed,
        status=record.status,
        description=record.description,
        is_demo=is_demo,
    )


def load_datasets(sample_path: Path, demo_path: Path | None, *, today: date) -> list[ListingRecord]:
    """Load the sample dataset and, unless ``demo_path`` is None, the demo dataset.

    Demo ``listedDaysAgo`` becomes ``listed_date = today - listedDaysAgo``.
    Raises ``DatasetValidationError`` with every problem found, across all files.
    """
    errors: list[RecordError] = []
    records: list[ListingRecord] = []

    items = _read_array(sample_path, errors)
    if items is not None:
        for s in _validate_items(sample_path, items, SampleRecord, errors):
            records.append(_to_listing(s, s.listedDate, is_demo=False))

    if demo_path is not None:
        items = _read_array(demo_path, errors)
        if items is not None:
            for d in _validate_items(demo_path, items, DemoRecord, errors):
                listed = today - timedelta(days=d.listedDaysAgo)
                records.append(_to_listing(d, listed, is_demo=True))

    seen: set[tuple[str, str]] = set()
    for record in records:
        if record.identity in seen:
            errors.append(
                RecordError("datasets", None, record.identity, "id", "duplicate (source, id)")
            )
        seen.add(record.identity)

    if errors:
        raise DatasetValidationError(errors)
    return records
