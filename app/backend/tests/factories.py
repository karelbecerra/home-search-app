"""Test fixtures built in code. Tests never use the demo dataset for logic assertions."""

import json
from pathlib import Path
from typing import Any


def sample_item(**overrides: Any) -> dict[str, Any]:
    item: dict[str, Any] = {
        "id": "T1",
        "source": "MLS_A",
        "address": "1 Test St",
        "city": "Springfield",
        "state": "VA",
        "zip": "22150",
        "price": 400000,
        "bedrooms": 3,
        "bathrooms": 2.0,
        "sqft": 1500,
        "latitude": 38.78,
        "longitude": -77.18,
        "listedDate": "2026-09-01",
        "status": "active",
        "description": "Test home.",
    }
    item.update(overrides)
    return item


def demo_item(**overrides: Any) -> dict[str, Any]:
    item = sample_item(id="DT1")
    del item["listedDate"]
    item["listedDaysAgo"] = 6
    item.update(overrides)
    return item


def write_json(path: Path, data: Any) -> Path:
    path.write_text(json.dumps(data), encoding="utf-8")
    return path
