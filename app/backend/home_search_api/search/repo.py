"""Database access for search: canonical listings, their other feeds, and the city list."""

from collections import Counter, defaultdict
from dataclasses import dataclass

from sqlalchemy import select
from sqlalchemy.orm import Session

from home_search_api.ingest.normalize import norm_city
from home_search_api.ingest.records import ListingRecord
from home_search_api.models import Listing

Identity = tuple[str, str]


@dataclass(frozen=True)
class CanonicalListings:
    records: list[ListingRecord]
    also_listed_on: dict[Identity, list[str]]  # other feeds per canonical (source, id)


def _to_record(row: Listing) -> ListingRecord:
    return ListingRecord(
        source=row.source,
        source_id=row.source_id,
        address=row.address,
        city=row.city,
        state=row.state,
        zip=row.zip,
        price=row.price,
        bedrooms=row.bedrooms,
        bathrooms=row.bathrooms,
        sqft=row.sqft,
        latitude=row.latitude,
        longitude=row.longitude,
        listed_date=row.listed_date,
        status=row.status,
        description=row.description,
        is_demo=row.is_demo,
    )


def load_canonical(session: Session) -> CanonicalListings:
    """Two queries: the canonical rows, then the feeds of the non-canonical duplicates."""
    rows = session.scalars(select(Listing).where(Listing.is_canonical)).all()
    other_feeds: dict[str, set[str]] = defaultdict(set)
    for key, source in session.execute(
        select(Listing.property_key, Listing.source).where(~Listing.is_canonical)
    ):
        other_feeds[key].add(source)
    also = {
        (row.source, row.source_id): sorted(other_feeds.get(row.property_key, set()) - {row.source})
        for row in rows
    }
    return CanonicalListings([_to_record(row) for row in rows], also)


def city_names(records: list[ListingRecord]) -> list[str]:
    """One display name per city (ignoring case and whitespace), sorted alphabetically.

    The display name is the most common raw spelling; ties go to the spelling that sorts first.
    """
    spellings: dict[str, Counter[str]] = defaultdict(Counter)
    for record in records:
        spellings[norm_city(record.city)][record.city.strip()] += 1
    names = [min(counts, key=lambda name: (-counts[name], name)) for counts in spellings.values()]
    return sorted(names, key=lambda name: (name.casefold(), name))
