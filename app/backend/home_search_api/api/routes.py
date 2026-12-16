"""The versioned, read-only API (GET only). Every route here requires an API key."""

from datetime import UTC, date, datetime
from typing import Annotated

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from home_search_api.api.schemas import CitiesOut, ListingQuery, ListingsPage
from home_search_api.api.security import require_api_key
from home_search_api.db import get_session
from home_search_api.search import service

router = APIRouter(prefix="/v1", dependencies=[Depends(require_api_key)])

SessionDep = Annotated[Session, Depends(get_session)]


def get_today() -> date:
    """The current UTC date. Tests override this dependency to freeze time."""
    return datetime.now(UTC).date()


@router.get("/listings", response_model=ListingsPage, tags=["search"])
def search_listings(
    query: Annotated[ListingQuery, Query()],
    session: SessionDep,
    today: Annotated[date, Depends(get_today)],
) -> ListingsPage:
    """Search canonical listings: filters, relevance score, sort and pagination."""
    return service.search_listings(session, query, today)


@router.get("/cities", response_model=CitiesOut, tags=["search"])
def list_cities(session: SessionDep) -> CitiesOut:
    """Distinct cities of canonical listings, for the city filter."""
    return CitiesOut(items=service.list_cities(session))
