"""Data check for the demo dataset file (design D-6). This is the only test that reads it."""

from collections import Counter
from dataclasses import dataclass
from datetime import date

import pytest

from home_search_api.config import get_settings
from home_search_api.ingest.loader import load_datasets
from home_search_api.ingest.merge import merge
from home_search_api.ingest.normalize import property_key
from home_search_api.ingest.records import ListingRecord

TODAY = date(2026, 12, 16)
CITIES = {"Springfield", "Fairfax", "Reston", "Vienna", "Manassas", "Chantilly"}


@pytest.fixture(scope="module")
def records() -> list[ListingRecord]:
    settings = get_settings()
    return load_datasets(settings.sample_path, settings.demo_path, today=TODAY)


@pytest.fixture(scope="module")
def demo(records: list[ListingRecord]) -> list[ListingRecord]:
    return [r for r in records if r.is_demo]


def test_demo_file_passes_validation(demo: list[ListingRecord]) -> None:
    assert 35 <= len(demo) <= 45


def test_ids_are_d_prefixed_and_sources_match_the_sample(demo: list[ListingRecord]) -> None:
    assert all(r.source_id.startswith("D") for r in demo)
    assert {r.source for r in demo} == {"MLS_A", "MLS_B"}


def test_shape_covers_cities_prices_and_bedrooms(demo: list[ListingRecord]) -> None:
    per_city = Counter(r.city for r in demo)
    assert set(per_city) == CITIES
    assert min(per_city.values()) >= 6
    assert all(300_000 <= r.price <= 900_000 for r in demo)
    assert {r.bedrooms for r in demo} == {1, 2, 3, 4, 5}
    assert {"pending", "sold"} <= {r.status for r in demo}


def test_has_a_listing_from_today_and_a_price_and_date_tie(demo: list[ListingRecord]) -> None:
    assert any(r.listed_date == TODAY for r in demo)
    pairs = Counter((r.price, r.listed_date) for r in demo)
    assert max(pairs.values()) >= 2


def test_descriptions_use_search_keywords(demo: list[ListingRecord]) -> None:
    text = " ".join(r.description.casefold() for r in demo)
    for keyword in ("metro", "garage", "pool", "yard"):
        assert keyword in text


def _keyed(records: list[ListingRecord]) -> list[tuple[str, ListingRecord]]:
    return [(property_key(r.address, r.city), r) for r in records]


def test_three_cross_feed_duplicate_pairs(demo: list[ListingRecord]) -> None:
    keys = Counter(key for key, _ in _keyed(demo))
    groups = [key for key, n in keys.items() if n > 1]
    assert len(groups) == 3
    assert all(keys[key] == 2 for key in groups)


def test_same_building_different_units_do_not_merge(demo: list[ListingRecord]) -> None:
    gallows = [key for key, r in _keyed(demo) if "Gallows" in r.address]
    assert len(gallows) == 2
    assert len(set(gallows)) == 2


def test_demo_addresses_do_not_collide_with_the_sample(records: list[ListingRecord]) -> None:
    sample_keys = {key for key, r in _keyed(records) if not r.is_demo}
    demo_keys = {key for key, r in _keyed(records) if r.is_demo}
    assert sample_keys.isdisjoint(demo_keys)


@dataclass(frozen=True)
class _Keyed:
    record: ListingRecord
    property_key: str

    @property
    def source(self) -> str:
        return self.record.source

    @property
    def source_id(self) -> str:
        return self.record.source_id

    @property
    def listed_date(self) -> date:
        return self.record.listed_date


def test_merged_demo_groups_pick_the_expected_canonical(demo: list[ListingRecord]) -> None:
    keyed = [_Keyed(r, key) for key, r in _keyed(demo)]
    merged = {g.canonical.source_id for g in merge(keyed) if g.others}
    # A newer MLS_A record, a date tie (MLS_A sorts first) and a newer MLS_B record.
    assert merged == {"DA102", "DA113", "DB222"}
