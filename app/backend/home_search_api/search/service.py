"""Search use case: domain checks in a fixed order, then the pure core (design D-2)."""

from datetime import date

from sqlalchemy.orm import Session

from home_search_api.api.errors import ApiError
from home_search_api.api.schemas import ListingOut, ListingQuery, ListingsPage
from home_search_api.ingest.normalize import norm_city
from home_search_api.search import core, repo


def search_listings(session: Session, query: ListingQuery, today: date) -> ListingsPage:
    # 1. invalid_price_range
    if (
        query.min_price is not None
        and query.max_price is not None
        and query.min_price > query.max_price
    ):
        raise ApiError(
            400, "invalid_price_range", "minPrice must not be greater than maxPrice.", "minPrice"
        )

    # 2. target_budget_outside_range: against whichever bounds are given
    target = query.target_budget
    if target is not None and (
        (query.min_price is not None and target < query.min_price)
        or (query.max_price is not None and target > query.max_price)
    ):
        raise ApiError(
            400,
            "target_budget_outside_range",
            "targetBudget must lie within minPrice and maxPrice.",
            "targetBudget",
        )

    data = repo.load_canonical(session)

    # 3. unknown_city
    city = core.clean_text(query.city)
    if city is not None and norm_city(city) not in {norm_city(r.city) for r in data.records}:
        raise ApiError(400, "unknown_city", f"Unknown city '{city}'.", "city")

    # 4. unknown_location: the anchor comes from all canonical listings, before filtering
    near = core.clean_text(query.near)
    anchor = None
    if near is not None:
        anchor = core.resolve_anchor(data.records, near)
        if anchor is None:
            raise ApiError(
                400,
                "unknown_location",
                f"No listings found for location '{near}'. Use a city or a 5-digit zip code.",
                "near",
            )

    criteria = core.SearchCriteria(
        city=city,
        min_price=query.min_price,
        max_price=query.max_price,
        min_bedrooms=query.min_bedrooms,
        keyword=query.keyword,
    )
    matched = core.filter_listings(data.records, criteria)
    ranked = core.sort_scored(
        (core.score(r, query.target_budget, anchor, today) for r in matched), query.sort
    )

    # 5. page_out_of_range
    try:
        page = core.paginate(ranked, query.page, query.page_size)
    except core.PageOutOfRangeError as exc:
        raise ApiError(
            400,
            "page_out_of_range",
            f"Page {exc.page} is past the last page ({exc.total_pages}).",
            "page",
        ) from exc

    return ListingsPage(
        items=[_listing_out(s, data.also_listed_on) for s in page.items],
        page=page.page,
        page_size=page.page_size,
        total=page.total,
        total_pages=page.total_pages,
        sort=query.sort,
    )


def _listing_out(s: core.Scored, also: dict[repo.Identity, list[str]]) -> ListingOut:
    r = s.record
    return ListingOut(
        source=r.source,
        id=r.source_id,
        address=r.address,
        city=r.city,
        state=r.state,
        zip=r.zip,
        price=r.price,
        bedrooms=r.bedrooms,
        bathrooms=r.bathrooms,
        sqft=r.sqft,
        listed_date=r.listed_date,
        status=r.status,
        description=r.description,
        score=s.score,
        budget_fit=s.budget_fit,
        budget_delta=s.budget_delta,
        recency=s.recency,
        proximity=s.proximity,
        distance_miles=s.distance_miles,
        also_listed_on=also.get(r.identity, []),
    )


def list_cities(session: Session) -> list[str]:
    return repo.city_names(repo.load_canonical(session).records)
