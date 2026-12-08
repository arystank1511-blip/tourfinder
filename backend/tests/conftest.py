import os
from collections.abc import AsyncIterator
from datetime import date, datetime, timedelta
from pathlib import Path

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.config import Settings
from app.db import Base
from app.deps import get_clock
from app.main import create_app, init_state
from app.models import Departure, MealPlan, Tour

WEBHOOK_SECRET = "test-secret"
START = datetime(2027, 3, 1, 10, 0, 0)


class FakeClock:
    def __init__(self, now: datetime) -> None:
        self.now = now

    def __call__(self) -> datetime:
        return self.now

    def advance(self, **kwargs: float) -> None:
        self.now += timedelta(**kwargs)


@pytest.fixture
def clock() -> FakeClock:
    return FakeClock(START)


@pytest.fixture
def settings(tmp_path: Path) -> Settings:
    # TOURS_TEST_DATABASE_URL lets CI run the same tests on PostgreSQL
    url = os.environ.get("TOURS_TEST_DATABASE_URL") or f"sqlite+aiosqlite:///{tmp_path / 'test.db'}"
    return Settings(
        database_url=url,
        payment_webhook_secret=WEBHOOK_SECRET,
        booking_hold_minutes=15,
        seed_demo_data=False,
        expire_interval_seconds=0,
    )


@pytest.fixture
async def app(settings: Settings, clock: FakeClock) -> AsyncIterator[object]:
    application = create_app(settings)
    await init_state(application, settings)
    engine = application.state.engine
    async with engine.begin() as conn:  # clean slate when a shared PostgreSQL is used
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    application.dependency_overrides[get_clock] = lambda: clock
    yield application
    await engine.dispose()


@pytest.fixture
async def client(app: object) -> AsyncIterator[AsyncClient]:
    async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as c:  # type: ignore[arg-type]
        yield c


@pytest.fixture
async def session(app: object) -> AsyncIterator[AsyncSession]:
    async with app.state.sessionmaker() as s:  # type: ignore[attr-defined]
        yield s


async def add_departure(
    session: AsyncSession,
    *,
    country: str = "Турция",
    stars: int = 4,
    start: date | None = None,
    nights: int = 7,
    price: int = 400_000,
    seats_total: int = 10,
    seats_booked: int = 0,
    departure_city: str = "Астана",
) -> Departure:
    tour = Tour(
        title=f"Test {country}",
        country=country,
        city="City",
        hotel="Hotel",
        stars=stars,
        meal=MealPlan.AI,
        description="",
    )
    departure = Departure(
        tour=tour,
        start_date=start or (START.date() + timedelta(days=10)),
        nights=nights,
        departure_city=departure_city,
        price_per_adult=price,
        seats_total=seats_total,
        seats_booked=seats_booked,
    )
    session.add_all([tour, departure])
    await session.commit()
    return departure


def booking_payload(departure_id: int, adults: int = 2) -> dict[str, object]:
    return {
        "departure_id": departure_id,
        "adults": adults,
        "customer_name": "Арыстан Кабдеш",
        "phone": "+7 707 000 00 00",
        "email": "Test@Example.com",
    }
