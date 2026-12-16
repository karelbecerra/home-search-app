"""Search semantics as pure functions over ``ListingRecord`` (design D-1, D-3, D-4).

No FastAPI, no SQLAlchemy: filter -> score(target, anchor, today) -> sort -> paginate.
"""

import math
import re
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from datetime import date
from typing import Literal

from home_search_api.ingest.normalize import norm_city
from home_search_api.ingest.records import ListingRecord

HALF_LIFE_DAYS = 30

# Budget fit (TODO.md D9): a band just under the target is a perfect fit; going over the
# target costs twice as much as going under it.
BUDGET_BAND_PERCENT = 3  # prices 0-3% under the target count as a perfect fit
BUDGET_BAND = BUDGET_BAND_PERCENT / 100
OVER_TOLERANCE = 0.30  # fit reaches 0 at 30% over the target
UNDER_TOLERANCE = 0.60  # fit reaches 0 at 60% under the target

# Location (TODO.md D9): proximity halves every 5 miles from the anchor point.
PROXIMITY_HALF_DISTANCE_MILES = 5
EARTH_RADIUS_MILES = 3958.8
_ZIP = re.compile(r"\d{5}")


@dataclass(frozen=True)
class Weights:
    budget: float
    proximity: float
    recency: float


# Weights per active signal, keyed by (has target budget, has location). Each row sums to 1.
WEIGHTS: dict[tuple[bool, bool], Weights] = {
    (False, False): Weights(budget=0.0, proximity=0.0, recency=1.0),
    (True, False): Weights(budget=0.7, proximity=0.0, recency=0.3),
    (False, True): Weights(budget=0.0, proximity=0.7, recency=0.3),
    (True, True): Weights(budget=0.5, proximity=0.3, recency=0.2),
}

SortKey = Literal["relevance", "price_asc", "price_desc", "newest"]
SORT_KEYS: tuple[SortKey, ...] = ("relevance", "price_asc", "price_desc", "newest")


@dataclass(frozen=True)
class SearchCriteria:
    city: str | None = None
    min_price: int | None = None
    max_price: int | None = None
    min_bedrooms: int | None = None
    keyword: str | None = None


def clean_text(value: str | None) -> str | None:
    """Trim; a blank string counts as absent."""
    if value is None:
        return None
    value = value.strip()
    return value or None


def filter_listings(
    records: Iterable[ListingRecord], criteria: SearchCriteria
) -> list[ListingRecord]:
    city = clean_text(criteria.city)
    city_key = norm_city(city) if city else None
    keyword = clean_text(criteria.keyword)
    needle = keyword.casefold() if keyword else None

    def keep(r: ListingRecord) -> bool:
        return (
            (city_key is None or norm_city(r.city) == city_key)
            and (criteria.min_price is None or r.price >= criteria.min_price)
            and (criteria.max_price is None or r.price <= criteria.max_price)
            and (criteria.min_bedrooms is None or r.bedrooms >= criteria.min_bedrooms)
            # Plain substring test: '%' and '_' match only themselves.
            and (needle is None or needle in r.description.casefold())
        )

    return [r for r in records if keep(r)]


@dataclass(frozen=True)
class Anchor:
    """The point a location search measures distance from."""

    latitude: float
    longitude: float


@dataclass(frozen=True)
class Scored:
    record: ListingRecord
    budget_fit: float | None  # rounded to 3 decimals; None without a target budget
    recency: float  # rounded to 3 decimals
    score: float  # 0-100, rounded to 1 decimal; sorting uses this rounded value
    budget_delta: float | None = None  # (price - target) / target, 3 decimals; None without one
    proximity: float | None = None  # rounded to 3 decimals; None without a location
    distance_miles: float | None = None  # rounded to 1 decimal; None without a location


def resolve_anchor(records: Iterable[ListingRecord], near: str) -> Anchor | None:
    """Mean coordinates of the listings in that zip (five digits) or city; None if none match.

    Callers pass all canonical listings, so the anchor does not move with the other filters.
    """
    text = near.strip()
    if _ZIP.fullmatch(text):
        matches = [r for r in records if r.zip.strip() == text]
    else:
        key = norm_city(text)
        matches = [r for r in records if norm_city(r.city) == key]
    if not matches:
        return None
    return Anchor(
        latitude=sum(r.latitude for r in matches) / len(matches),
        longitude=sum(r.longitude for r in matches) / len(matches),
    )


def distance_miles(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """Great-circle (haversine) distance in miles."""
    p1, p2 = math.radians(lat1), math.radians(lat2)
    dp, dl = p2 - p1, math.radians(lon2 - lon1)
    a = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * EARTH_RADIUS_MILES * math.asin(min(1.0, math.sqrt(a)))


def proximity_of(distance: float) -> float:
    return float(0.5 ** (distance / PROXIMITY_HALF_DISTANCE_MILES))


def recency_of(listed: date, today: date) -> float:
    age_days = max(0, (today - listed).days)  # future dates count as today
    return float(0.5 ** (age_days / HALF_LIFE_DAYS))


def budget_delta_of(price: int, target_budget: int) -> float:
    """Signed share of the target the price is off by: -0.1 is 10% under, 0.12 is 12% over."""
    return (price - target_budget) / target_budget


def budget_fit_of(price: int, target_budget: int) -> float:
    # The band check uses integers, so a price exactly 3% under the target is always inside.
    under = target_budget - price
    if under >= 0 and 100 * under <= BUDGET_BAND_PERCENT * target_budget:
        return 1.0
    delta = budget_delta_of(price, target_budget)
    if delta > 0:
        return max(0.0, 1 - delta / OVER_TOLERANCE)
    return max(0.0, 1 - (-delta - BUDGET_BAND) / (UNDER_TOLERANCE - BUDGET_BAND))


def score(
    record: ListingRecord, target_budget: int | None, anchor: Anchor | None, today: date
) -> Scored:
    """Weighted sum of the active signals (TODO.md D9). Uses unrounded parts; returns rounded."""
    recency = recency_of(record.listed_date, today)
    fit: float | None = None
    delta: float | None = None
    if target_budget is not None:
        fit = budget_fit_of(record.price, target_budget)
        delta = budget_delta_of(record.price, target_budget)
    proximity: float | None = None
    distance: float | None = None
    if anchor is not None:
        distance = distance_miles(
            record.latitude, record.longitude, anchor.latitude, anchor.longitude
        )
        proximity = proximity_of(distance)
    w = WEIGHTS[(fit is not None, proximity is not None)]
    raw = 100 * (w.budget * (fit or 0.0) + w.proximity * (proximity or 0.0) + w.recency * recency)
    return Scored(
        record,
        budget_fit=None if fit is None else round(fit, 3),
        recency=round(recency, 3),
        score=round(raw, 1),
        budget_delta=None if delta is None else round(delta, 3),
        proximity=None if proximity is None else round(proximity, 3),
        distance_miles=None if distance is None else round(distance, 1),
    )


SortTuple = tuple[float | int | str, ...]


def _sort_key(sort: SortKey) -> Callable[[Scored], SortTuple]:
    def key(s: Scored) -> SortTuple:
        r = s.record
        newest = -r.listed_date.toordinal()
        identity = (r.source, r.source_id)
        match sort:
            case "relevance":
                return (-s.score, newest, r.price, *identity)
            case "price_asc":
                return (r.price, -s.score, newest, *identity)
            case "price_desc":
                return (-r.price, -s.score, newest, *identity)
            case "newest":
                return (newest, -s.score, r.price, *identity)

    return key


def sort_scored(items: Iterable[Scored], sort: SortKey) -> list[Scored]:
    """Fully deterministic order: the chosen key, then the rest of the tiebreak chain."""
    return sorted(items, key=_sort_key(sort))


class PageOutOfRangeError(Exception):
    def __init__(self, page: int, total_pages: int) -> None:
        super().__init__(f"page {page} is past the last page ({total_pages})")
        self.page = page
        self.total_pages = total_pages


@dataclass(frozen=True)
class Page[T]:
    items: list[T]
    page: int
    page_size: int
    total: int
    total_pages: int


def paginate[T](items: Sequence[T], page: int, page_size: int) -> Page[T]:
    """Slice one page. Page 1 of an empty result is valid; any other page past the end is not."""
    total = len(items)
    total_pages = math.ceil(total / page_size)
    if page > max(total_pages, 1):
        raise PageOutOfRangeError(page, total_pages)
    start = (page - 1) * page_size
    return Page(list(items[start : start + page_size]), page, page_size, total, total_pages)
