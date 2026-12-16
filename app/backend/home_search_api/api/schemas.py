"""Request and response models. JSON is camelCase; Python stays snake_case."""

from datetime import date

from pydantic import BaseModel, ConfigDict, Field
from pydantic.alias_generators import to_camel

from home_search_api.search.core import SortKey

MAX_PRICE = 100_000_000


class ListingQuery(BaseModel):
    """Query parameters of ``GET /v1/listings``. Unknown parameters are rejected."""

    model_config = ConfigDict(extra="forbid", alias_generator=to_camel, populate_by_name=False)

    city: str | None = Field(default=None, max_length=100)
    min_price: int | None = Field(default=None, ge=0, le=MAX_PRICE)
    max_price: int | None = Field(default=None, ge=0, le=MAX_PRICE)
    min_bedrooms: int | None = Field(default=None, ge=0, le=20)
    keyword: str | None = Field(default=None, max_length=100)
    target_budget: int | None = Field(default=None, ge=1, le=MAX_PRICE)
    near: str | None = Field(default=None, max_length=100)
    sort: SortKey = "relevance"
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=6, ge=1, le=50)


class _Camel(BaseModel):
    model_config = ConfigDict(alias_generator=to_camel, populate_by_name=True)


class ListingOut(_Camel):
    source: str
    id: str
    address: str
    city: str
    state: str
    zip: str
    price: int
    bedrooms: int
    bathrooms: float
    sqft: int
    listed_date: date
    status: str
    description: str
    score: float
    budget_fit: float | None
    budget_delta: float | None
    recency: float
    proximity: float | None
    distance_miles: float | None
    also_listed_on: list[str]


class ListingsPage(_Camel):
    items: list[ListingOut]
    page: int
    page_size: int
    total: int
    total_pages: int
    sort: SortKey


class CitiesOut(_Camel):
    items: list[str]
