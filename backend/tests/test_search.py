from datetime import timedelta

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from .conftest import START, add_departure


async def test_search_filters_and_sorts_by_price(client: AsyncClient, session: AsyncSession) -> None:
    await add_departure(session, country="Турция", price=500_000)
    await add_departure(session, country="Турция", price=300_000)
    await add_departure(session, country="Египет", price=200_000)

    res = await client.get("/api/tours/search", params={"country": " Турция ", "adults": 2})

    assert res.status_code == 200
    body = res.json()
    assert body["total"] == 2
    assert [d["price_per_adult"] for d in body["items"]] == [300_000, 500_000]
    assert body["items"][0]["tour"]["country"] == "Турция"


async def test_search_hides_past_and_full_departures(client: AsyncClient, session: AsyncSession) -> None:
    await add_departure(session, start=START.date() - timedelta(days=1))  # already left
    await add_departure(session, seats_total=4, seats_booked=3)  # one seat left, group of 2
    visible = await add_departure(session, seats_total=4, seats_booked=2)

    res = await client.get("/api/tours/search", params={"adults": 2})

    assert [d["id"] for d in res.json()["items"]] == [visible.id]
    assert res.json()["items"][0]["seats_left"] == 2


async def test_search_by_dates_nights_and_price(client: AsyncClient, session: AsyncSession) -> None:
    day = START.date()
    match = await add_departure(session, start=day + timedelta(days=20), nights=7, price=350_000)
    await add_departure(session, start=day + timedelta(days=40), nights=7, price=350_000)  # outside dates
    await add_departure(session, start=day + timedelta(days=20), nights=12, price=350_000)  # too long
    await add_departure(session, start=day + timedelta(days=20), nights=7, price=900_000)  # too expensive

    res = await client.get(
        "/api/tours/search",
        params={
            "date_from": str(day + timedelta(days=15)),
            "date_to": str(day + timedelta(days=25)),
            "nights_min": 6,
            "nights_max": 9,
            "price_max": 400_000,
        },
    )

    assert [d["id"] for d in res.json()["items"]] == [match.id]


async def test_search_paginates(client: AsyncClient, session: AsyncSession) -> None:
    for i in range(5):
        await add_departure(session, price=100_000 + i * 1000)

    page2 = (await client.get("/api/tours/search", params={"page": 2, "page_size": 2})).json()

    assert page2["total"] == 5
    assert [d["price_per_adult"] for d in page2["items"]] == [102_000, 103_000]


async def test_search_rejects_inverted_ranges(client: AsyncClient) -> None:
    res = await client.get("/api/tours/search", params={"date_from": "2027-05-10", "date_to": "2027-05-01"})
    assert res.status_code == 422

    res = await client.get("/api/tours/search", params={"nights_min": 10, "nights_max": 5})
    assert res.status_code == 422


async def test_countries_and_departure_details(client: AsyncClient, session: AsyncSession) -> None:
    departure = await add_departure(session, country="ОАЭ")
    await add_departure(session, country="Египет")

    assert (await client.get("/api/tours/countries")).json() == ["Египет", "ОАЭ"]

    res = await client.get(f"/api/departures/{departure.id}")
    assert res.status_code == 200
    assert res.json()["tour"]["country"] == "ОАЭ"

    missing = await client.get("/api/departures/999999")
    assert missing.status_code == 404
    assert missing.json()["error"]["code"] == "departure_not_found"


async def test_health_and_request_id(client: AsyncClient) -> None:
    res = await client.get("/api/health", headers={"X-Request-ID": "abc123"})
    assert res.json() == {"status": "ok"}
    assert res.headers["X-Request-ID"] == "abc123"


async def test_search_by_departure_city(client: AsyncClient, session: AsyncSession) -> None:
    almaty = await add_departure(session, departure_city="Алматы")
    await add_departure(session, departure_city="Астана")

    res = await client.get("/api/tours/search", params={"departure_city": "Алматы"})

    assert [d["id"] for d in res.json()["items"]] == [almaty.id]
    assert (await client.get("/api/tours/departure-cities")).json() == ["Алматы", "Астана"]
