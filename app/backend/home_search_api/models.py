"""ORM models. Raw feed values are stored as received; only ``property_key`` is derived."""

from datetime import UTC, date, datetime

from sqlalchemy import CheckConstraint, Index, String, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column

from home_search_api.db import Base


def _utcnow() -> datetime:
    return datetime.now(UTC)


class Listing(Base):
    __tablename__ = "listings"
    __table_args__ = (
        UniqueConstraint("source", "source_id", name="uq_listings_source_source_id"),
        CheckConstraint("price >= 0", name="ck_listings_price_non_negative"),
        CheckConstraint("bedrooms >= 0", name="ck_listings_bedrooms_non_negative"),
        CheckConstraint("bathrooms >= 0", name="ck_listings_bathrooms_non_negative"),
        CheckConstraint("sqft >= 0", name="ck_listings_sqft_non_negative"),
        CheckConstraint("status IN ('active', 'pending', 'sold')", name="ck_listings_status_valid"),
        Index("ix_listings_property_key", "property_key"),
        Index("ix_listings_is_canonical_city", "is_canonical", "city"),
    )

    pk: Mapped[int] = mapped_column(primary_key=True)
    source: Mapped[str] = mapped_column(String(32))
    source_id: Mapped[str] = mapped_column(String(64))
    address: Mapped[str] = mapped_column(String(255))
    city: Mapped[str] = mapped_column(String(128))
    state: Mapped[str] = mapped_column(String(32))
    zip: Mapped[str] = mapped_column(String(16))
    price: Mapped[int]
    bedrooms: Mapped[int]
    bathrooms: Mapped[float]
    sqft: Mapped[int]
    latitude: Mapped[float]
    longitude: Mapped[float]
    listed_date: Mapped[date]
    status: Mapped[str] = mapped_column(String(16))
    description: Mapped[str]
    property_key: Mapped[str] = mapped_column(String(400))
    is_canonical: Mapped[bool] = mapped_column(default=False)
    is_demo: Mapped[bool] = mapped_column(default=False)
    updated_at: Mapped[datetime] = mapped_column(default=_utcnow, onupdate=_utcnow)

    def __repr__(self) -> str:
        return f"Listing({self.source}:{self.source_id})"
