"""API tests for every listing-search spec scenario, with "today" fixed at 2026-12-16."""

from collections.abc import Sequence
from datetime import date, timedelta
from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import Engine

from home_search_api.ingest.records import ListingRecord
from tests.conftest import TODAY, sample_records, seed_records
from tests.factories import listing

LISTING_FIELDS = {
    "source", "id", "address", "city", "state", "zip", "price", "bedrooms", "bathrooms",
    "sqft", "listedDate", "status", "description", "score", "budgetFit", "budgetDelta",
    "recency", "proximity", "distanceMiles", "alsoListedOn",
}  # fmt: skip


@pytest.fixture
def sample(engine: Engine, client: TestClient) -> TestClient:
    seed_records(engine, sample_records())
    return client


@pytest.fixture
def seeded(engine: Engine, client: TestClient) -> Any:
    def _seed(records: Sequence[ListingRecord]) -> TestClient:
        seed_records(engine, records)
        return client

    return _seed


def _get(client: TestClient, **params: Any) -> Any:
    response = client.get("/v1/listings", params=params)
    assert response.status_code == 200, response.text
    return response.json()


def _error(client: TestClient, status: int, path: str = "/v1/listings", **params: Any) -> Any:
    response = client.get(path, params=params)
    assert response.status_code == status, response.text
    return response.json()["error"]


def _ids(body: Any) -> list[str]:
    return [item["id"] for item in body["items"]]


# --- Canonical listings only ---


def test_merged_duplicate_appears_once(sample: TestClient) -> None:
    body = _get(sample, pageSize=50)
    assert "A5" in _ids(body)
    assert "B11" not in _ids(body)
    assert body["total"] == 8


def test_pending_listing_is_returned_with_its_status(sample: TestClient) -> None:
    items = {i["id"]: i for i in _get(sample, pageSize=50)["items"]}
    assert items["A7"]["status"] == "pending"


# --- City ---


def test_city_is_case_insensitive_and_trimmed(sample: TestClient) -> None:
    body = _get(sample, city=" vienna ")
    assert _ids(body) == ["A5"]
    assert all(i["city"].casefold() == "vienna" for i in body["items"])


def test_unknown_city_is_rejected(sample: TestClient) -> None:
    error = _error(sample, 400, city="Atlantis")
    assert (error["code"], error["field"]) == ("unknown_city", "city")


def test_known_city_with_no_matches_is_an_empty_page(sample: TestClient) -> None:
    body = _get(sample, city="Manassas", minBedrooms=5)
    assert (body["items"], body["total"], body["totalPages"]) == ([], 0, 0)


# --- Price ---


def test_price_bounds_are_inclusive(sample: TestClient) -> None:
    body = _get(sample, minPrice=450000, maxPrice=470000)
    assert sorted(_ids(body)) == ["A1", "A5"]
    assert all(450000 <= i["price"] <= 470000 for i in body["items"])


def test_inverted_price_range_is_rejected(sample: TestClient) -> None:
    error = _error(sample, 400, minPrice=600000, maxPrice=400000)
    assert error["code"] == "invalid_price_range"


def test_target_above_the_maximum_price_is_rejected(sample: TestClient) -> None:
    error = _error(sample, 400, maxPrice=400000, targetBudget=500000)
    assert (error["code"], error["field"]) == ("target_budget_outside_range", "targetBudget")


def test_target_below_the_minimum_price_is_rejected(sample: TestClient) -> None:
    error = _error(sample, 400, minPrice=600000, targetBudget=500000)
    assert (error["code"], error["field"]) == ("target_budget_outside_range", "targetBudget")


def test_target_on_a_bound_is_valid(sample: TestClient) -> None:
    _get(sample, minPrice=500000, maxPrice=600000, targetBudget=500000)
    _get(sample, minPrice=400000, maxPrice=500000, targetBudget=500000)


def test_inverted_range_is_reported_before_the_target(sample: TestClient) -> None:
    error = _error(sample, 400, minPrice=600000, maxPrice=400000, targetBudget=500000)
    assert error["code"] == "invalid_price_range"


def test_equal_price_bounds_are_valid(sample: TestClient) -> None:
    assert _ids(_get(sample, minPrice=470000, maxPrice=470000)) == ["A5"]


# --- Bedrooms and keyword ---


def test_min_bedrooms(sample: TestClient) -> None:
    body = _get(sample, minBedrooms=4)
    assert sorted(_ids(body)) == ["A4", "A7"]
    assert all(i["bedrooms"] >= 4 for i in body["items"])


def test_keyword_ignores_case(sample: TestClient) -> None:
    body = _get(sample, keyword="metro")
    assert _ids(body) == ["A5"]


def test_keyword_wildcards_are_literal(seeded: Any) -> None:
    client = seeded(
        [listing(source_id="PCT", description="Seller pays 3% closing costs."), listing()]
    )
    assert _ids(_get(client, keyword="%")) == ["PCT"]
    assert _ids(_get(client, keyword="_")) == []


def test_blank_keyword_is_ignored(sample: TestClient) -> None:
    assert _get(sample, keyword="   ") == _get(sample)


# --- Scoring ---


def test_score_with_target_budget(seeded: Any) -> None:
    client = seeded([listing(source_id="S1", price=450000, listed_date=TODAY)])
    (item,) = _get(client, targetBudget=500000)["items"]
    assert (item["budgetFit"], item["budgetDelta"], item["recency"], item["score"]) == (
        0.877,
        -0.1,
        1.0,
        91.4,
    )


def test_score_without_target_budget(seeded: Any) -> None:
    client = seeded([listing(source_id="S1", listed_date=date(2026, 11, 16))])
    (item,) = _get(client)["items"]
    assert (item["budgetFit"], item["budgetDelta"], item["recency"], item["score"]) == (
        None,
        None,
        0.5,
        50.0,
    )


def test_price_far_from_target_has_zero_budget_fit(seeded: Any) -> None:
    client = seeded([listing(price=1_000_000)])
    (item,) = _get(client, targetBudget=500000)["items"]
    assert item["budgetFit"] == 0


def test_over_target_costs_more_than_under(seeded: Any) -> None:
    client = seeded(
        [
            listing(source_id="UNDER", price=450000, listed_date=TODAY),
            listing(source_id="OVER", price=550000, listed_date=TODAY),
        ]
    )
    items = {i["id"]: i for i in _get(client, targetBudget=500000)["items"]}
    assert (items["UNDER"]["budgetFit"], items["UNDER"]["budgetDelta"]) == (0.877, -0.1)
    assert (items["OVER"]["budgetFit"], items["OVER"]["budgetDelta"]) == (0.667, 0.1)
    assert _ids(_get(client, targetBudget=500000)) == ["UNDER", "OVER"]


def test_future_listed_date_has_full_recency(seeded: Any) -> None:
    client = seeded([listing(listed_date=TODAY + timedelta(days=10))])
    (item,) = _get(client)["items"]
    assert item["recency"] == 1.0


# --- Location ---

LOCATION_RECORDS = [
    listing(source_id="V1", city="Vienna", zip="22180", latitude=38.90, longitude=-77.26),
    listing(source_id="V2", city="Vienna", zip="22180", latitude=38.92, longitude=-77.26),
    listing(source_id="F1", city="Fairfax", zip="22030", latitude=38.85, longitude=-77.30),
]


def _distances(body: Any) -> dict[str, float | None]:
    return {item["id"]: item["distanceMiles"] for item in body["items"]}


def test_zip_anchor(seeded: Any) -> None:
    client = seeded(LOCATION_RECORDS)
    body = _get(client, near="22180")
    # The anchor is the mean of V1 and V2: 38.91, -77.26, so each is 0.01 degrees (0.7 mi) away.
    assert _distances(body) == {"V1": 0.7, "V2": 0.7, "F1": 4.7}
    assert all(item["proximity"] is not None for item in body["items"])


def test_city_anchor_ignores_case_and_whitespace(seeded: Any) -> None:
    client = seeded(LOCATION_RECORDS)
    assert _distances(_get(client, near=" vienna ")) == _distances(_get(client, near="22180"))


def test_location_does_not_filter(sample: TestClient) -> None:
    body = _get(sample, near="Vienna", pageSize=50)
    assert body["total"] == _get(sample, pageSize=50)["total"]
    assert {item["city"] for item in body["items"]} != {"Vienna"}


def test_location_combined_with_a_city_filter(sample: TestClient) -> None:
    body = _get(sample, city="Fairfax", near="22180")
    assert body["total"] > 0
    assert all(item["city"] == "Fairfax" for item in body["items"])
    assert all(item["distanceMiles"] is not None for item in body["items"])


@pytest.mark.parametrize("near", ["Atlantis", "99999"])
def test_unknown_location_is_rejected(sample: TestClient, near: str) -> None:
    error = _error(sample, 400, near=near)
    assert (error["code"], error["field"]) == ("unknown_location", "near")


def test_blank_location_is_ignored(sample: TestClient) -> None:
    body = _get(sample, near="   ")
    assert body == _get(sample)
    assert all(item["proximity"] is None for item in body["items"])


def test_closer_listing_ranks_higher(seeded: Any) -> None:
    client = seeded(LOCATION_RECORDS)
    assert _ids(_get(client, near="Fairfax"))[0] == "F1"
    assert _ids(_get(client, near="22180"))[-1] == "F1"


# --- Sorting ---


def test_tied_scores_are_ordered_deterministically(seeded: Any) -> None:
    same_day = date(2026, 12, 10)
    client = seeded(
        [
            listing(source_id="P500", price=500000, listed_date=same_day),
            listing(source_id="P480", price=480000, listed_date=same_day),
        ]
    )
    first = _get(client, sort="relevance")
    assert first["items"][0]["score"] == first["items"][1]["score"]
    assert _ids(first) == ["P480", "P500"]
    assert all(_ids(_get(client, sort="relevance")) == ["P480", "P500"] for _ in range(3))


def test_relevance_is_the_default_sort(sample: TestClient) -> None:
    body = _get(sample, pageSize=50, targetBudget=500000)
    assert body["sort"] == "relevance"
    scores = [i["score"] for i in body["items"]]
    assert scores == sorted(scores, reverse=True)


def test_price_ascending(sample: TestClient) -> None:
    prices = [i["price"] for i in _get(sample, sort="price_asc", pageSize=50)["items"]]
    assert prices == sorted(prices)


def test_price_descending(sample: TestClient) -> None:
    prices = [i["price"] for i in _get(sample, sort="price_desc", pageSize=50)["items"]]
    assert prices == sorted(prices, reverse=True)


def test_newest_first(sample: TestClient) -> None:
    dates = [i["listedDate"] for i in _get(sample, sort="newest", pageSize=50)["items"]]
    assert dates == sorted(dates, reverse=True)
    assert dates[0] == "2026-09-04"


# --- Pagination ---


@pytest.fixture
def fourteen(seeded: Any) -> TestClient:
    client: TestClient = seeded([listing() for _ in range(14)])
    return client


def test_default_page_and_page_size(fourteen: TestClient) -> None:
    body = _get(fourteen)
    assert (body["page"], body["pageSize"], len(body["items"])) == (1, 6, 6)


def test_last_partial_page(fourteen: TestClient) -> None:
    body = _get(fourteen, page=3, pageSize=6)
    assert (len(body["items"]), body["total"], body["totalPages"]) == (2, 14, 3)


def test_pages_do_not_overlap(fourteen: TestClient) -> None:
    pages = [_ids(_get(fourteen, page=p)) for p in (1, 2, 3)]
    flat = [i for page in pages for i in page]
    assert len(flat) == len(set(flat)) == 14


def test_page_past_the_end(fourteen: TestClient) -> None:
    error = _error(fourteen, 400, page=4, pageSize=6)
    assert (error["code"], error["field"]) == ("page_out_of_range", "page")


def test_first_page_of_empty_result(client: TestClient) -> None:
    body = _get(client)
    assert (body["items"], body["total"], body["totalPages"]) == ([], 0, 0)


def test_non_positive_page_size(sample: TestClient) -> None:
    error = _error(sample, 422, pageSize=0)
    assert (error["code"], error["field"]) == ("invalid_parameter", "pageSize")


# --- Parameter validation ---


def test_non_numeric_price(sample: TestClient) -> None:
    error = _error(sample, 422, minPrice="abc")
    assert (error["code"], error["field"]) == ("invalid_parameter", "minPrice")


def test_negative_bedrooms(sample: TestClient) -> None:
    assert _error(sample, 422, minBedrooms=-1)["field"] == "minBedrooms"


def test_misspelled_parameter(sample: TestClient) -> None:
    error = _error(sample, 422, minprice=100000)
    assert (error["code"], error["field"]) == ("unknown_parameter", "minprice")


@pytest.mark.parametrize(
    ("param", "value"),
    [
        ("minPrice", -1),
        ("maxPrice", 100_000_001),
        ("minPrice", 1.5),
        ("targetBudget", 0),
        ("targetBudget", 100_000_001),
        ("minBedrooms", 21),
        ("city", "x" * 101),
        ("keyword", "x" * 101),
        ("near", "x" * 101),
        ("sort", "cheapest"),
        ("page", 0),
        ("pageSize", 51),
    ],
)
def test_out_of_range_parameters(sample: TestClient, param: str, value: object) -> None:
    error = _error(sample, 422, **{param: value})
    assert (error["code"], error["field"]) == ("invalid_parameter", param)


def test_boundary_values_are_accepted(sample: TestClient) -> None:
    _get(sample, minPrice=0, maxPrice=100_000_000, targetBudget=1, minBedrooms=0, pageSize=50)
    _get(sample, minBedrooms=20, targetBudget=100_000_000, city="Vienna", keyword="x" * 100)


def test_domain_checks_run_in_a_fixed_order(sample: TestClient) -> None:
    error = _error(sample, 400, minPrice=600000, maxPrice=400000, city="Atlantis", page=99)
    assert error["code"] == "invalid_price_range"
    error = _error(sample, 400, maxPrice=400000, targetBudget=500000, city="Atlantis")
    assert error["code"] == "target_budget_outside_range"
    assert _error(sample, 400, city="Atlantis", near="Atlantis")["code"] == "unknown_city"
    assert _error(sample, 400, near="Atlantis", page=99)["code"] == "unknown_location"


def test_score_parts_are_always_present(sample: TestClient) -> None:
    for item in _get(sample)["items"]:
        assert {k: item[k] for k in ("budgetFit", "budgetDelta", "proximity", "distanceMiles")} == {
            "budgetFit": None,
            "budgetDelta": None,
            "proximity": None,
            "distanceMiles": None,
        }


def test_several_invalid_parameters_are_listed(sample: TestClient) -> None:
    error = _error(sample, 422, minPrice="abc", pageSize=0)
    assert sorted(d["field"] for d in error["details"]) == ["minPrice", "pageSize"]


# --- Result contents and cities ---


def test_result_contents(sample: TestClient) -> None:
    body = _get(sample, pageSize=50)
    assert set(body) == {"items", "page", "pageSize", "total", "totalPages", "sort"}
    items = {i["id"]: i for i in body["items"]}
    assert all(set(item) == LISTING_FIELDS for item in items.values())
    a1 = items["A1"]
    assert a1["alsoListedOn"] == ["MLS_B"]
    assert (a1["source"], a1["address"], a1["zip"], a1["bathrooms"]) == (
        "MLS_A", "123 Main St, Apt 4B", "22150", 1.5,
    )  # fmt: skip
    assert a1["listedDate"] == "2026-08-29"
    assert items["A4"]["alsoListedOn"] == []


def test_city_list(sample: TestClient) -> None:
    response = sample.get("/v1/cities")
    assert response.status_code == 200
    assert response.json() == {
        "items": ["Chantilly", "Fairfax", "Manassas", "Reston", "Springfield", "Vienna"]
    }


def test_cities_takes_no_parameters(sample: TestClient) -> None:
    # /v1/cities has no parameters to validate; stray query strings are ignored.
    assert sample.get("/v1/cities", params={"x": 1}).status_code == 200
