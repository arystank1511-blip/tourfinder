from datetime import date
from typing import Any

from sqlalchemy import ColumnElement, Select, func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import contains_eager, selectinload

from ..errors import NotFoundError
from ..models import Departure, Tour
from ..schemas import SearchParams

_ORDER: dict[str, tuple[ColumnElement[Any], ...]] = {
    "price_asc": (Departure.price_per_adult.asc(), Departure.start_date.asc()),
    "price_desc": (Departure.price_per_adult.desc(), Departure.start_date.asc()),
    "date": (Departure.start_date.asc(), Departure.price_per_adult.asc()),
}


def _search_query(params: SearchParams, today: date) -> Select[tuple[Departure]]:
    stmt = (
        select(Departure)
        .join(Departure.tour)
        .options(contains_eager(Departure.tour))
        # only future departures that still fit the whole group
        .where(Departure.start_date > today)
        .where(Departure.seats_total - Departure.seats_booked >= params.adults)
    )
    if params.country:
        # exact match: values come from /tours/countries. (SQLite's lower() ignores
        # Cyrillic, so a case-insensitive filter would behave differently from PostgreSQL.)
        stmt = stmt.where(Tour.country == params.country.strip())
    if params.departure_city:
        stmt = stmt.where(Departure.departure_city == params.departure_city.strip())
    if params.date_from:
        stmt = stmt.where(Departure.start_date >= params.date_from)
    if params.date_to:
        stmt = stmt.where(Departure.start_date <= params.date_to)
    if params.nights_min:
        stmt = stmt.where(Departure.nights >= params.nights_min)
    if params.nights_max:
        stmt = stmt.where(Departure.nights <= params.nights_max)
    if params.price_max is not None:
        stmt = stmt.where(Departure.price_per_adult <= params.price_max)
    return stmt


async def search_departures(session: AsyncSession, params: SearchParams, today: date) -> tuple[list[Departure], int]:
    base = _search_query(params, today)
    total = await session.scalar(select(func.count()).select_from(base.order_by(None).subquery())) or 0

    order = _ORDER[params.sort]
    stmt = base.order_by(*order, Departure.id).offset((params.page - 1) * params.page_size).limit(params.page_size)
    items = list((await session.scalars(stmt)).unique())
    return items, total


async def list_countries(session: AsyncSession) -> list[str]:
    rows = await session.scalars(select(Tour.country).distinct().order_by(Tour.country))
    return list(rows)


async def list_departure_cities(session: AsyncSession) -> list[str]:
    rows = await session.scalars(select(Departure.departure_city).distinct().order_by(Departure.departure_city))
    return list(rows)


async def get_departure(session: AsyncSession, departure_id: int) -> Departure:
    departure = await session.scalar(
        select(Departure).where(Departure.id == departure_id).options(selectinload(Departure.tour))
    )
    if departure is None:
        raise NotFoundError("departure_not_found", "Тур не найден")
    return departure
