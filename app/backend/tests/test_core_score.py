from datetime import date

import pytest

from home_search_api.search.core import (
    BUDGET_BAND,
    HALF_LIFE_DAYS,
    OVER_TOLERANCE,
    UNDER_TOLERANCE,
    WEIGHTS,
    budget_delta_of,
    budget_fit_of,
    score,
)
from tests.factories import listing

TODAY = date(2026, 12, 16)


def test_constants() -> None:
    assert HALF_LIFE_DAYS == 30
    assert (BUDGET_BAND, OVER_TOLERANCE, UNDER_TOLERANCE) == (0.03, 0.30, 0.60)


@pytest.mark.parametrize("key", list(WEIGHTS))
def test_every_weights_row_sums_to_one(key: tuple[bool, bool]) -> None:
    w = WEIGHTS[key]
    assert w.budget + w.proximity + w.recency == pytest.approx(1.0)


def test_weights_table() -> None:
    assert {k: (w.budget, w.proximity, w.recency) for k, w in WEIGHTS.items()} == {
        (False, False): (0.0, 0.0, 1.0),
        (True, False): (0.7, 0.0, 0.3),
        (False, True): (0.0, 0.7, 0.3),
        (True, True): (0.5, 0.3, 0.2),
    }


def test_score_with_target_budget_spec_example() -> None:
    s = score(listing(price=450000, listed_date=TODAY), 500000, None, TODAY)
    assert (s.budget_fit, s.budget_delta, s.recency, s.score) == (0.877, -0.1, 1.0, 91.4)
    assert (s.proximity, s.distance_miles) == (None, None)


def test_score_without_target_budget_spec_example() -> None:
    s = score(listing(listed_date=date(2026, 11, 16)), None, None, TODAY)
    assert (s.budget_fit, s.budget_delta, s.recency, s.score) == (None, None, 0.5, 50.0)
    assert (s.proximity, s.distance_miles) == (None, None)


@pytest.mark.parametrize(
    ("price", "fit", "delta"),
    [
        (500000, 1.0, 0.0),
        (490000, 1.0, -0.02),
        (485000, 1.0, -0.03),  # band edge is inclusive
        (450000, 0.877, -0.1),
        (400000, 0.702, -0.2),
        (200000, 0.0, -0.6),
        (100000, 0.0, -0.8),
        (550000, 0.667, 0.1),
        (600000, 0.333, 0.2),
        (650000, 0.0, 0.3),
        (1_000_000, 0.0, 1.0),
    ],
)
def test_budget_fit_curve(price: int, fit: float, delta: float) -> None:
    s = score(listing(price=price), 500000, None, TODAY)
    assert (s.budget_fit, s.budget_delta) == (fit, delta)


def test_over_target_costs_more_than_under() -> None:
    assert budget_fit_of(450000, 500000) > budget_fit_of(550000, 500000)
    under = score(listing(price=450000, listed_date=TODAY), 500000, None, TODAY)
    over = score(listing(price=550000, listed_date=TODAY), 500000, None, TODAY)
    assert (under.score, over.score) == (91.4, 76.7)


def test_band_edge_uses_exact_arithmetic() -> None:
    # 3% of 333,333 is 9,999.99: 323,334 is inside the band, 323,333 is just outside.
    assert budget_fit_of(323_334, 333_333) == 1.0
    assert budget_fit_of(323_333, 333_333) < 1.0


def test_budget_curve_is_continuous_at_the_band_edge() -> None:
    assert budget_fit_of(484_999, 500000) == pytest.approx(1.0, abs=1e-5)


def test_budget_delta_sign() -> None:
    assert budget_delta_of(440000, 400000) == pytest.approx(0.1)
    assert budget_delta_of(360000, 400000) == pytest.approx(-0.1)


def test_far_off_price_scores_only_its_recency() -> None:
    s = score(listing(price=1_000_000, listed_date=TODAY), 500000, None, TODAY)
    assert s.budget_fit == 0
    assert s.score == 30.0
    assert score(listing(price=2_000_000), 500000, None, TODAY).budget_fit == 0


@pytest.mark.parametrize("days_ahead", [1, 30, 365])
def test_future_listed_date_has_full_recency(days_ahead: int) -> None:
    future = date.fromordinal(TODAY.toordinal() + days_ahead)
    assert score(listing(listed_date=future), None, None, TODAY).recency == 1.0


@pytest.mark.parametrize(("age_days", "recency"), [(0, 1.0), (30, 0.5), (60, 0.25), (90, 0.125)])
def test_recency_halves_every_30_days(age_days: int, recency: float) -> None:
    listed = date.fromordinal(TODAY.toordinal() - age_days)
    assert score(listing(listed_date=listed), None, None, TODAY).recency == recency


def test_values_are_rounded_and_score_is_in_range() -> None:
    s = score(listing(price=433333, listed_date=date(2026, 12, 9)), 500000, None, TODAY)
    assert s.budget_fit == 0.819
    assert s.budget_delta == -0.133
    assert s.recency == 0.851
    # From the unrounded parts (0.8187, 0.8507): 82.8. The rounded parts would give 82.9.
    assert s.score == 82.8
    assert 0 <= s.score <= 100


def test_score_depends_on_the_injected_today() -> None:
    record = listing(listed_date=date(2026, 12, 16))
    assert score(record, None, None, date(2026, 12, 16)).score == 100.0
    assert score(record, None, None, date(2027, 1, 15)).score == 50.0
