from dataclasses import dataclass
from datetime import date

from home_search_api.ingest.merge import merge, pick_canonical


@dataclass(frozen=True)
class Rec:
    source: str
    source_id: str
    listed_date: date
    property_key: str = "k"


def test_newest_listing_wins() -> None:
    a5 = Rec("MLS_A", "A5", date(2026, 9, 4))
    b11 = Rec("MLS_B", "B11", date(2026, 8, 15))
    assert pick_canonical([b11, a5]) is a5
    assert pick_canonical([a5, b11]) is a5


def test_newer_record_from_second_feed_wins() -> None:
    a = Rec("MLS_A", "A1", date(2026, 8, 29))
    b = Rec("MLS_B", "B7", date(2026, 9, 1))
    assert pick_canonical([a, b]) is b


def test_tie_on_date_goes_to_source_and_id_that_sorts_first() -> None:
    b2 = Rec("MLS_B", "B2", date(2026, 9, 1))
    a9 = Rec("MLS_A", "A9", date(2026, 9, 1))
    assert pick_canonical([b2, a9]) is a9


def test_tie_within_one_source_goes_to_smallest_id() -> None:
    a2 = Rec("MLS_A", "A2", date(2026, 9, 1))
    a10 = Rec("MLS_A", "A10", date(2026, 9, 1))
    # String order, not numeric: "A10" < "A2".
    assert pick_canonical([a2, a10]) is a10


def test_singletons_are_canonical() -> None:
    x = Rec("MLS_A", "X1", date(2026, 9, 1), "x")
    y = Rec("MLS_B", "X1", date(2026, 9, 1), "y")
    groups = merge([x, y])
    assert [(g.canonical, g.others) for g in groups] == [(x, ()), (y, ())]
    assert all(g.other_sources == [] for g in groups)


def test_merge_groups_by_key_and_reports_other_sources() -> None:
    a1 = Rec("MLS_A", "A1", date(2026, 8, 29), "main")
    b7 = Rec("MLS_B", "B7", date(2026, 8, 27), "main")
    a4 = Rec("MLS_A", "A4", date(2026, 9, 3), "birch")
    groups = {g.property_key: g for g in merge([b7, a4, a1])}
    assert groups["main"].canonical is a1
    assert groups["main"].others == (b7,)
    assert groups["main"].other_sources == ["MLS_B"]
    assert groups["birch"].canonical is a4
    assert groups["birch"].other_sources == []


def test_other_sources_are_distinct_sorted_and_exclude_own_feed() -> None:
    canonical = Rec("MLS_B", "B1", date(2026, 9, 5))
    group = [
        canonical,
        Rec("MLS_C", "C1", date(2026, 9, 1)),
        Rec("MLS_A", "A1", date(2026, 9, 2)),
        Rec("MLS_A", "A2", date(2026, 9, 3)),
        Rec("MLS_B", "B0", date(2026, 8, 1)),  # older relist in the same feed
    ]
    (result,) = merge(group)
    assert result.canonical is canonical
    assert result.other_sources == ["MLS_A", "MLS_C"]


def test_merge_is_deterministic_regardless_of_input_order() -> None:
    recs = [
        Rec("MLS_A", "A1", date(2026, 9, 1), "k1"),
        Rec("MLS_B", "B1", date(2026, 9, 1), "k1"),
        Rec("MLS_B", "B2", date(2026, 9, 2), "k2"),
    ]
    assert merge(recs) == merge(list(reversed(recs)))
