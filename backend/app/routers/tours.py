from typing import Annotated

from fastapi import APIRouter, Query

from ..deps import ClockDep, SessionDep
from ..schemas import DepartureOut, SearchParams, SearchResult
from ..services import tours as service

router = APIRouter(tags=["tours"])


@router.get("/tours/search", response_model=SearchResult)
async def search_tours(params: Annotated[SearchParams, Query()], session: SessionDep, clock: ClockDep) -> SearchResult:
    items, total = await service.search_departures(session, params, clock().date())
    return SearchResult(
        items=[DepartureOut.model_validate(d) for d in items],
        total=total,
        page=params.page,
        page_size=params.page_size,
    )


@router.get("/tours/countries", response_model=list[str])
async def countries(session: SessionDep) -> list[str]:
    return await service.list_countries(session)


@router.get("/tours/departure-cities", response_model=list[str])
async def departure_cities(session: SessionDep) -> list[str]:
    return await service.list_departure_cities(session)


@router.get("/departures/{departure_id}", response_model=DepartureOut)
async def departure(departure_id: int, session: SessionDep) -> DepartureOut:
    return DepartureOut.model_validate(await service.get_departure(session, departure_id))
