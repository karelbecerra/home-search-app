"""Feed record shapes.

``SampleRecord`` and ``DemoRecord`` validate raw JSON (strict types, no silent coercion,
unknown fields rejected). ``ListingRecord`` is the plain, validated record the rest of the
backend works with (seed now, the search core in change 2).
"""

from dataclasses import dataclass
from datetime import date
from typing import Annotated, Any, Literal

from pydantic import BaseModel, BeforeValidator, ConfigDict, Field, model_validator

Status = Literal["active", "pending", "sold"]


def _iso_date_string(value: Any) -> Any:
    if not isinstance(value, str):
        raise ValueError("must be an ISO date string (YYYY-MM-DD)")
    return value


IsoDate = Annotated[date, BeforeValidator(_iso_date_string), Field(strict=False)]
NonEmpty = Annotated[str, Field(min_length=1)]


class _FeedFields(BaseModel):
    model_config = ConfigDict(strict=True, extra="forbid", frozen=True)

    id: NonEmpty
    source: NonEmpty
    address: NonEmpty
    city: NonEmpty
    state: str
    zip: str
    price: int = Field(ge=0)
    bedrooms: int = Field(ge=0)
    bathrooms: float = Field(ge=0)
    sqft: int = Field(ge=0)
    latitude: float = Field(ge=-90, le=90)
    longitude: float = Field(ge=-180, le=180)
    status: Status
    description: str


class SampleRecord(_FeedFields):
    """A record in ``sample_listings.json``."""

    listedDate: IsoDate  # noqa: N815  (feed field name)


class DemoRecord(_FeedFields):
    """A record in the demo dataset: ``listedDaysAgo`` replaces ``listedDate``."""

    listedDaysAgo: int = Field(ge=0)  # noqa: N815  (feed field name)

    @model_validator(mode="before")
    @classmethod
    def _exactly_one_date_field(cls, data: Any) -> Any:
        if isinstance(data, dict) and "listedDate" in data:
            if "listedDaysAgo" in data:
                raise ValueError("give either listedDaysAgo or listedDate, not both")
            raise ValueError("demo records use listedDaysAgo instead of listedDate")
        return data


@dataclass(frozen=True, slots=True)
class ListingRecord:
    """A validated listing, independent of the file it came from."""

    source: str
    source_id: str
    address: str
    city: str
    state: str
    zip: str
    price: int
    bedrooms: int
    bathrooms: float
    sqft: int
    latitude: float
    longitude: float
    listed_date: date
    status: str
    description: str
    is_demo: bool

    @property
    def identity(self) -> tuple[str, str]:
        return (self.source, self.source_id)
