"""Location anchor, distance and proximity (TODO.md D9), as pure functions."""

import math
from datetime import date

import pytest

from home_search_api.search.core import (
    EARTH_RADIUS_MILES,
    PROXIMITY_HALF_DISTANCE_MILES,
    Anchor,
    distance_miles,
    proximity_of,
    resolve_anchor,
    score,
    sort_scored,
)
from tests.factories import listing

TODAY = date(2026, 12, 16)
MILES_PER_DEGREE_LAT = 2 * math.pi * EARTH_RADIUS_MILES / 360  # about 69.09


def _north(anchor: Anchor, miles: float) -> dict[str, float]:
    """Coordinates the given number of miles due north of the anchor."""
    return {
        "latitude": anchor.latitude + miles / MILES_PER_DEGREE_LAT,
        "longitude": anchor.longitude,
    }


RECORDS = [
    listing(city="Vienna", zip="22180", latitude=38.90, longitude=-77.26),
    listing(city="Vienna", zip="22180", latitude=38.92, longitude=-77.28),
    listing(city="Vienna", zip="22182", latitude=38.94, longitude=-77.24),
    listing(city="Fairfax", zip="22030", latitude=38.85, longitude=-77.30),
]


def test_constants() -> None:
    assert PROXIMITY_HALF_DISTANCE_MILES == 5
    assert EARTH_RADIUS_MILES == 3958.8


def test_zip_anchor_is_the_mean_of_that_zip() -> None:
    anchor = resolve_anchor(RECORDS, "22180")
    assert anchor is not None
    assert anchor.latitude == pytest.approx(38.91)
    assert anchor.longitude == pytest.approx(-77.27)


def test_city_anchor_ignores_case_and_whitespace() -> None:
    anchor = resolve_anchor(RECORDS, "  vIENNA ")
    assert anchor is not None
    assert anchor.latitude == pytest.approx(38.92)
    assert anchor.longitude == pytest.approx(-77.26)


def test_zip_with_spaces_is_still_a_zip() -> None:
    assert resolve_anchor(RECORDS, " 22030 ") == resolve_anchor(RECORDS, "22030")


@pytest.mark.parametrize("near", ["Atlantis", "99999", "2218", "221800"])
def test_no_match_gives_no_anchor(near: str) -> None:
    assert resolve_anchor(RECORDS, near) is None


def test_distance_of_one_degree_of_latitude() -> None:
    assert distance_miles(0.0, 0.0, 1.0, 0.0) == pytest.approx(69.09, abs=0.01)


def test_distance_is_symmetric_and_zero_at_the_same_point() -> None:
    assert distance_miles(38.9, -77.26, 38.9, -77.26) == 0.0
    assert distance_miles(38.9, -77.26, 38.85, -77.3) == pytest.approx(
        distance_miles(38.85, -77.3, 38.9, -77.26)
    )


@pytest.mark.parametrize(("miles", "proximity"), [(0, 1.0), (5, 0.5), (10, 0.25), (15, 0.125)])
def test_proximity_halves_every_5_miles(miles: float, proximity: float) -> None:
    assert proximity_of(miles) == pytest.approx(proximity)


ANCHOR = Anchor(38.9, -77.26)


def test_listing_at_the_anchor() -> None:
    s = score(listing(latitude=38.9, longitude=-77.26), None, ANCHOR, TODAY)
    assert (s.distance_miles, s.proximity) == (0.0, 1.0)


def test_listing_5_miles_away_has_half_proximity() -> None:
    s = score(listing(**_north(ANCHOR, 5)), None, ANCHOR, TODAY)
    assert (s.distance_miles, s.proximity) == (5.0, 0.5)


def test_score_with_location_only_spec_example() -> None:
    record = listing(latitude=38.9, longitude=-77.26, listed_date=date(2026, 11, 16))
    s = score(record, None, ANCHOR, TODAY)
    assert (s.proximity, s.recency, s.score) == (1.0, 0.5, 85.0)
    assert (s.budget_fit, s.budget_delta) == (None, None)


def test_score_with_target_and_location_spec_example() -> None:
    record = listing(price=500000, listed_date=date(2026, 11, 16), **_north(ANCHOR, 5))
    s = score(record, 500000, ANCHOR, TODAY)
    assert (s.budget_fit, s.proximity, s.recency, s.score) == (1.0, 0.5, 0.5, 75.0)


def test_without_anchor_location_parts_are_none() -> None:
    s = score(listing(), None, None, TODAY)
    assert (s.proximity, s.distance_miles) == (None, None)


def test_closer_listing_ranks_higher() -> None:
    near = score(listing(source_id="NEAR", **_north(ANCHOR, 1)), None, ANCHOR, TODAY)
    far = score(listing(source_id="FAR", **_north(ANCHOR, 8)), None, ANCHOR, TODAY)
    ordered = sort_scored([far, near], "relevance")
    assert [s.record.source_id for s in ordered] == ["NEAR", "FAR"]
