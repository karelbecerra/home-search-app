from sqlalchemy import Engine
from sqlalchemy.orm import Session

from home_search_api.search.repo import city_names, load_canonical
from tests.conftest import sample_records, seed_records
from tests.factories import listing


def test_sample_canonical_records_and_other_feeds(engine: Engine) -> None:
    seed_records(engine, sample_records())
    with Session(engine) as session:
        data = load_canonical(session)
    ids = sorted(r.source_id for r in data.records)
    assert ids == ["A1", "A2", "A3", "A4", "A5", "A6", "A7", "B10"]
    assert data.also_listed_on[("MLS_A", "A1")] == ["MLS_B"]
    assert data.also_listed_on[("MLS_A", "A5")] == ["MLS_B"]
    assert data.also_listed_on[("MLS_A", "A4")] == []
    assert data.also_listed_on[("MLS_B", "B10")] == []


def test_sample_city_list(engine: Engine) -> None:
    seed_records(engine, sample_records())
    with Session(engine) as session:
        cities = city_names(load_canonical(session).records)
    assert cities == ["Chantilly", "Fairfax", "Manassas", "Reston", "Springfield", "Vienna"]


def test_city_display_name_is_the_most_common_spelling() -> None:
    records = [
        listing(city="Falls Church"),
        listing(city="falls church"),
        listing(city=" Falls Church "),
        listing(city="FAIRFAX"),
        listing(city="fairfax"),
    ]
    # "Falls Church" wins 2 to 1; the Fairfax tie goes to the spelling that sorts first.
    assert city_names(records) == ["FAIRFAX", "Falls Church"]


def test_empty_database(engine: Engine) -> None:
    with Session(engine) as session:
        data = load_canonical(session)
    assert data.records == []
    assert city_names(data.records) == []
