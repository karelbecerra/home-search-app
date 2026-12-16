"""Choosing one canonical record per property (design D-4). Pure: works on any objects that
expose ``source``, ``source_id``, ``listed_date`` and ``property_key``, so it serves both
plain records and ORM rows.

Rule: the newest ``listed_date`` wins; on a tie, the ``(source, source_id)`` that sorts first
wins. Non-canonical records are kept by callers; this module only decides.
"""

from collections import defaultdict
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date
from typing import Protocol


class Mergeable(Protocol):
    @property
    def source(self) -> str: ...
    @property
    def source_id(self) -> str: ...
    @property
    def listed_date(self) -> date: ...
    @property
    def property_key(self) -> str: ...


def _canonical_order(record: Mergeable) -> tuple[int, str, str]:
    return (-record.listed_date.toordinal(), record.source, record.source_id)


def pick_canonical[T: Mergeable](group: Iterable[T]) -> T:
    """Return the canonical record of one property-key group."""
    return min(group, key=_canonical_order)


@dataclass(frozen=True)
class MergeGroup[T: Mergeable]:
    property_key: str
    canonical: T
    others: tuple[T, ...]

    @property
    def other_sources(self) -> list[str]:
        """Feeds that also list this property, excluding the canonical record's own feed."""
        return sorted({o.source for o in self.others} - {self.canonical.source})


def merge[T: Mergeable](records: Iterable[T]) -> list[MergeGroup[T]]:
    """Group records by property key and pick the canonical record of each group.

    Groups are returned sorted by property key, and ``others`` in canonical order, so the
    output is deterministic.
    """
    groups: dict[str, list[T]] = defaultdict(list)
    for record in records:
        groups[record.property_key].append(record)
    result = []
    for key in sorted(groups):
        ordered = sorted(groups[key], key=_canonical_order)
        result.append(MergeGroup(property_key=key, canonical=ordered[0], others=tuple(ordered[1:])))
    return result
