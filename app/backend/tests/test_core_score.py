from datetime import date

import pytest

from home_search_api.search.core import (
    BUDGET_WEIGHT,
    HALF_LIFE_DAYS,
    RECENCY_WEIGHT,
    score,
)
from tests.factories import listing

TODAY = date(2026, 12, 16)


def test_constants() -> None:
    assert (HALF_LIFE_DAYS, BUDGET_WEIGHT, RECENCY_WEIGHT) == (30, 0.7, 0.3)


def test_score_with_target_budget_spec_example() -> None:
    s = score(listing(price=450000, listed_date=TODAY), 500000, TODAY)
    assert (s.budget_fit, s.recency, s.score) == (0.9, 1.0, 93.0)


def test_score_without_target_budget_spec_example() -> None:
    s = score(listing(listed_date=date(2026, 11, 16)), None, TODAY)
    assert (s.budget_fit, s.recency, s.score) == (None, 0.5, 50.0)


def test_budget_fit_is_clamped_to_zero() -> None:
    s = score(listing(price=1_000_000, listed_date=TODAY), 500000, TODAY)
    assert s.budget_fit == 0
    assert s.score == 30.0
    assert score(listing(price=2_000_000), 500000, TODAY).budget_fit == 0


def test_budget_fit_is_symmetric_around_target() -> None:
    below = score(listing(price=400000), 500000, TODAY)
    above = score(listing(price=600000), 500000, TODAY)
    assert below.budget_fit == above.budget_fit == 0.8


@pytest.mark.parametrize("days_ahead", [1, 30, 365])
def test_future_listed_date_has_full_recency(days_ahead: int) -> None:
    future = date.fromordinal(TODAY.toordinal() + days_ahead)
    assert score(listing(listed_date=future), None, TODAY).recency == 1.0


@pytest.mark.parametrize(("age_days", "recency"), [(0, 1.0), (30, 0.5), (60, 0.25), (90, 0.125)])
def test_recency_halves_every_30_days(age_days: int, recency: float) -> None:
    listed = date.fromordinal(TODAY.toordinal() - age_days)
    assert score(listing(listed_date=listed), None, TODAY).recency == recency


def test_values_are_rounded_and_score_is_in_range() -> None:
    s = score(listing(price=433333, listed_date=date(2026, 12, 9)), 500000, TODAY)
    assert s.budget_fit == 0.867
    assert s.recency == 0.851
    assert s.score == 86.2
    assert 0 <= s.score <= 100


def test_score_depends_on_the_injected_today() -> None:
    record = listing(listed_date=date(2026, 12, 16))
    assert score(record, None, date(2026, 12, 16)).score == 100.0
    assert score(record, None, date(2027, 1, 15)).score == 50.0
