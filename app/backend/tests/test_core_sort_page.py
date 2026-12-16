import random
from datetime import date

import pytest

from home_search_api.search.core import (
    SORT_KEYS,
    PageOutOfRangeError,
    Scored,
    paginate,
    score,
    sort_scored,
)
from tests.factories import listing

TODAY = date(2026, 12, 16)


def _scored(
    source_id: str, price: int, listed: date, value: float, source: str = "MLS_A"
) -> Scored:
    record = listing(source=source, source_id=source_id, price=price, listed_date=listed)
    return Scored(record, None, 0.0, value)


D1, D2, D3 = date(2026, 12, 1), date(2026, 12, 5), date(2026, 12, 10)
ITEMS = [
    _scored("A", 500000, D1, 80.0),
    _scored("B", 300000, D3, 60.0),
    _scored("C", 700000, D2, 80.0),
    _scored("D", 300000, D2, 90.0),
]


def _order(sort: str, items: list[Scored] = ITEMS) -> list[str]:
    return [s.record.source_id for s in sort_scored(items, sort)]  # type: ignore[arg-type]


def test_relevance_is_score_desc_then_newest() -> None:
    assert _order("relevance") == ["D", "C", "A", "B"]


def test_price_asc_breaks_price_ties_by_score() -> None:
    assert _order("price_asc") == ["D", "B", "A", "C"]


def test_price_desc() -> None:
    assert _order("price_desc") == ["C", "A", "D", "B"]


def test_newest_breaks_date_ties_by_score() -> None:
    assert _order("newest") == ["B", "D", "C", "A"]


def test_tied_scores_and_dates_order_by_price_then_identity() -> None:
    items = [
        _scored("X2", 500000, D2, 75.0),
        _scored("X1", 480000, D2, 75.0),
        _scored("B1", 480000, D2, 75.0, source="MLS_B"),
        _scored("A9", 480000, D2, 75.0, source="MLS_A"),
    ]
    assert _order("relevance", items) == ["A9", "X1", "B1", "X2"]


def test_exact_tie_on_every_key_except_identity() -> None:
    items = [_scored("B2", 499000, D2, 70.0, "MLS_B"), _scored("A9", 499000, D2, 70.0, "MLS_A")]
    for sort in SORT_KEYS:
        assert _order(sort, items) == ["A9", "B2"]


@pytest.mark.parametrize("sort", SORT_KEYS)
def test_order_is_independent_of_input_order(sort: str) -> None:
    shuffled = ITEMS.copy()
    random.Random(7).shuffle(shuffled)  # noqa: S311  (deterministic test shuffle)
    assert _order(sort, shuffled) == _order(sort, ITEMS)


def test_sorting_uses_the_rounded_score() -> None:
    # Raw scores 91.213 (older) and 91.152 (newer) both display as 91.2. Sorting on the
    # rounded value puts the newer listing first, following the visible tiebreak chain.
    older = score(listing(source_id="OLD", price=500000, listed_date=D1), 500000, None, TODAY)
    newer = score(listing(source_id="NEW", price=476390, listed_date=D2), 500000, None, TODAY)
    assert older.score == newer.score == 91.2
    assert _order("relevance", [older, newer]) == ["NEW", "OLD"]


def test_last_partial_page() -> None:
    page = paginate(list(range(14)), 3, 6)
    assert page.items == [12, 13]
    assert (page.page, page.page_size, page.total, page.total_pages) == (3, 6, 14, 3)


def test_full_first_page() -> None:
    page = paginate(list(range(14)), 1, 6)
    assert page.items == [0, 1, 2, 3, 4, 5]


def test_exact_multiple_has_no_extra_page() -> None:
    assert paginate(list(range(12)), 2, 6).total_pages == 2
    with pytest.raises(PageOutOfRangeError):
        paginate(list(range(12)), 3, 6)


def test_page_past_the_end() -> None:
    with pytest.raises(PageOutOfRangeError) as exc_info:
        paginate(list(range(14)), 4, 6)
    assert (exc_info.value.page, exc_info.value.total_pages) == (4, 3)


def test_first_page_of_empty_result() -> None:
    page = paginate([], 1, 6)
    assert (page.items, page.total, page.total_pages) == ([], 0, 0)


def test_second_page_of_empty_result_is_out_of_range() -> None:
    with pytest.raises(PageOutOfRangeError):
        paginate([], 2, 6)


def test_page_size_larger_than_total() -> None:
    page = paginate(list(range(3)), 1, 50)
    assert (page.items, page.total_pages) == ([0, 1, 2], 1)
