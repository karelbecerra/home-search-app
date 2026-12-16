import pytest

from home_search_api.search.core import SearchCriteria, filter_listings
from tests.factories import listing

VIENNA = listing(city="Vienna", price=450000, bedrooms=2, description="Walk to Metro.")
RESTON = listing(city="Reston", price=470000, bedrooms=4, description="Two-car garage, pool.")
FAIRFAX = listing(city="Fairfax", price=520000, bedrooms=5, description="Discount: 10% off!")
ALL = [VIENNA, RESTON, FAIRFAX]


def _ids(**criteria: object) -> list[str]:
    return [r.source_id for r in filter_listings(ALL, SearchCriteria(**criteria))]  # type: ignore[arg-type]


def test_no_criteria_returns_everything() -> None:
    assert _ids() == [r.source_id for r in ALL]


@pytest.mark.parametrize("city", ["Vienna", "vienna", " VIENNA ", "  vienna"])
def test_city_ignores_case_and_surrounding_whitespace(city: str) -> None:
    assert _ids(city=city) == [VIENNA.source_id]


def test_blank_city_is_ignored() -> None:
    assert len(_ids(city="   ")) == 3


def test_price_bounds_are_inclusive() -> None:
    assert _ids(min_price=450000, max_price=470000) == [VIENNA.source_id, RESTON.source_id]
    assert _ids(min_price=450001) == [RESTON.source_id, FAIRFAX.source_id]
    assert _ids(max_price=469999) == [VIENNA.source_id]


def test_equal_bounds_match_exact_price() -> None:
    assert _ids(min_price=470000, max_price=470000) == [RESTON.source_id]


def test_min_bedrooms() -> None:
    assert _ids(min_bedrooms=4) == [RESTON.source_id, FAIRFAX.source_id]
    assert _ids(min_bedrooms=0) == _ids()
    assert _ids(min_bedrooms=6) == []


@pytest.mark.parametrize("keyword", ["metro", "METRO", "  Metro  ", "walk to"])
def test_keyword_is_trimmed_case_insensitive_substring(keyword: str) -> None:
    assert _ids(keyword=keyword) == [VIENNA.source_id]


def test_blank_keyword_is_ignored() -> None:
    assert _ids(keyword="   ") == _ids()


@pytest.mark.parametrize(("keyword", "expected"), [("%", [FAIRFAX]), ("_", []), ("10%", [FAIRFAX])])
def test_wildcard_characters_are_literal(keyword: str, expected: list[object]) -> None:
    assert _ids(keyword=keyword) == [r.source_id for r in expected]  # type: ignore[attr-defined]


def test_filters_combine() -> None:
    assert _ids(city="reston", min_bedrooms=4, keyword="pool", max_price=470000) == [
        RESTON.source_id
    ]
    assert _ids(city="reston", min_bedrooms=5) == []
