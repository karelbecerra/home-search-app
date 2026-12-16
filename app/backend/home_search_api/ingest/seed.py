"""Seed the database from the sample dataset and (by default) the demo dataset.

Usage: ``python -m home_search_api.ingest.seed [--no-demo]``

Design D-5: validate every file first and stop without touching the database on any error.
Otherwise, in one transaction: upsert by (source, source_id), remove demo rows when
``--no-demo`` is given, then recompute ``property_key`` and ``is_canonical`` for all rows.
"""

import argparse
import sys
from collections.abc import Sequence
from dataclasses import dataclass, fields
from datetime import UTC, date, datetime

from sqlalchemy import delete, select
from sqlalchemy.exc import OperationalError
from sqlalchemy.orm import Session

from home_search_api.config import Settings, get_settings
from home_search_api.db import make_engine, make_session_factory
from home_search_api.ingest.loader import DatasetValidationError, load_datasets
from home_search_api.ingest.merge import merge
from home_search_api.ingest.normalize import property_key
from home_search_api.ingest.records import ListingRecord
from home_search_api.models import Listing

# ListingRecord fields copied verbatim onto Listing columns.
_COPIED_FIELDS = tuple(f.name for f in fields(ListingRecord))


@dataclass(frozen=True)
class SeedSummary:
    inserted: int
    updated: int
    removed_demo: int
    stored: int
    stored_demo: int
    canonical: int
    canonical_demo: int
    merged_groups: int

    def __str__(self) -> str:
        sample, canonical_sample = (
            self.stored - self.stored_demo,
            self.canonical - self.canonical_demo,
        )
        return (
            f"Stored {self.stored} listings ({sample} sample, {self.stored_demo} demo): "
            f"{self.inserted} inserted, {self.updated} updated, "
            f"{self.removed_demo} demo removed.\n"
            f"Canonical {self.canonical} ({canonical_sample} sample, {self.canonical_demo} demo); "
            f"{self.merged_groups} merged duplicate groups."
        )


def recompute_canonical(session: Session) -> None:
    """Recompute ``property_key`` and ``is_canonical`` for every row (design D-4)."""
    rows = session.scalars(select(Listing)).all()
    for row in rows:
        key = property_key(row.address, row.city)
        if row.property_key != key:
            row.property_key = key
    for group in merge(rows):
        if not group.canonical.is_canonical:
            group.canonical.is_canonical = True
        for other in group.others:
            if other.is_canonical:
                other.is_canonical = False


def apply_seed(
    session: Session, records: Sequence[ListingRecord], *, remove_demo: bool
) -> SeedSummary:
    """Write validated records. The caller owns the transaction."""
    existing = {(row.source, row.source_id): row for row in session.scalars(select(Listing))}
    inserted = updated = 0
    for record in records:
        row = existing.get(record.identity)
        if row is None:
            row = Listing(**{name: getattr(record, name) for name in _COPIED_FIELDS})
            row.property_key = property_key(record.address, record.city)
            row.is_canonical = False
            session.add(row)
            inserted += 1
            continue
        changed = False
        for name in _COPIED_FIELDS:
            value = getattr(record, name)
            if getattr(row, name) != value:
                setattr(row, name, value)
                changed = True
        updated += changed

    removed_demo = 0
    if remove_demo:
        removed_demo = len(
            session.execute(delete(Listing).where(Listing.is_demo).returning(Listing.pk)).all()
        )

    session.flush()
    recompute_canonical(session)
    session.flush()

    rows = session.scalars(select(Listing)).all()
    return SeedSummary(
        inserted=inserted,
        updated=updated,
        removed_demo=removed_demo,
        stored=len(rows),
        stored_demo=sum(r.is_demo for r in rows),
        canonical=sum(r.is_canonical for r in rows),
        canonical_demo=sum(r.is_canonical and r.is_demo for r in rows),
        merged_groups=len({r.property_key for r in rows if not r.is_canonical}),
    )


def main(
    argv: Sequence[str] | None = None,
    *,
    settings: Settings | None = None,
    today: date | None = None,
) -> int:
    parser = argparse.ArgumentParser(
        prog="python -m home_search_api.ingest.seed",
        description="Load sample_listings.json and the demo dataset into the database.",
    )
    parser.add_argument(
        "--no-demo",
        action="store_true",
        help="load only the sample dataset and remove previously seeded demo rows",
    )
    args = parser.parse_args(argv)
    settings = settings or get_settings()
    today = today or datetime.now(UTC).date()

    try:
        records = load_datasets(
            settings.sample_path, None if args.no_demo else settings.demo_path, today=today
        )
    except DatasetValidationError as exc:
        print(f"Seed aborted, nothing was written. {exc}:", file=sys.stderr)
        for error in exc.errors:
            print(f"  - {error}", file=sys.stderr)
        return 1

    engine = make_engine(settings.database_url)
    try:
        with make_session_factory(engine).begin() as session:
            summary = apply_seed(session, records, remove_demo=args.no_demo)
    except OperationalError as exc:
        print(f"Seed failed, nothing was written: {exc.orig}", file=sys.stderr)
        print("Is the schema migrated? Run: uv run alembic upgrade head", file=sys.stderr)
        return 1
    finally:
        engine.dispose()

    print(summary)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
