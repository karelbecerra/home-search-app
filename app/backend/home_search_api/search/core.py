"""Search semantics as pure functions over ``ListingRecord`` (design D-1, D-3, D-4).

No FastAPI, no SQLAlchemy: filter -> score(today) -> sort -> paginate.
"""

import math
from collections.abc import Callable, Iterable, Sequence
from dataclasses import dataclass
from datetime import date
from typing import Literal

from home_search_api.ingest.normalize import norm_city
from home_search_api.ingest.records import ListingRecord

HALF_LIFE_DAYS = 30
BUDGET_WEIGHT = 0.7
RECENCY_WEIGHT = 0.3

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
class Scored:
    record: ListingRecord
    budget_fit: float | None  # rounded to 3 decimals; None without a target budget
    recency: float  # rounded to 3 decimals
    score: float  # 0-100, rounded to 1 decimal; sorting uses this rounded value


def recency_of(listed: date, today: date) -> float:
    age_days = max(0, (today - listed).days)  # future dates count as today
    return float(0.5 ** (age_days / HALF_LIFE_DAYS))


def budget_fit_of(price: int, target_budget: int) -> float:
    return max(0.0, 1 - abs(price - target_budget) / target_budget)


def score(record: ListingRecord, target_budget: int | None, today: date) -> Scored:
    recency = recency_of(record.listed_date, today)
    if target_budget is None:
        return Scored(record, None, round(recency, 3), round(100 * recency, 1))
    fit = budget_fit_of(record.price, target_budget)
    raw = 100 * (BUDGET_WEIGHT * fit + RECENCY_WEIGHT * recency)
    return Scored(record, round(fit, 3), round(recency, 3), round(raw, 1))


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
