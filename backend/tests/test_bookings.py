import asyncio

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.models import Departure

from .conftest import FakeClock, add_departure, booking_payload


async def seats_booked(session: AsyncSession, departure_id: int) -> int:
    session.expire_all()
    departure = await session.get(Departure, departure_id)
    assert departure is not None
    return departure.seats_booked


async def test_booking_reserves_seats_and_holds_them(
    client: AsyncClient, session: AsyncSession, clock: FakeClock
) -> None:
    departure = await add_departure(session, price=400_000, seats_total=10)

    res = await client.post("/api/bookings", json=booking_payload(departure.id, adults=3))

    assert res.status_code == 201
    body = res.json()
    assert body["status"] == "pending_payment"
    assert body["total_price"] == 1_200_000
    assert body["email"] == "test@example.com"  # normalized
    assert body["expires_at"].endswith("+00:00")
    assert await seats_booked(session, departure.id) == 3


async def test_cannot_book_more_seats_than_left(client: AsyncClient, session: AsyncSession) -> None:
    departure = await add_departure(session, seats_total=4, seats_booked=3)

    res = await client.post("/api/bookings", json=booking_payload(departure.id, adults=2))

    assert res.status_code == 409
    assert res.json()["error"]["code"] == "not_enough_seats"
    assert await seats_booked(session, departure.id) == 3


async def test_parallel_bookings_never_oversell(client: AsyncClient, session: AsyncSession) -> None:
    departure = await add_departure(session, seats_total=5)

    results = await asyncio.gather(
        *[client.post("/api/bookings", json=booking_payload(departure.id, adults=2)) for _ in range(4)]
    )

    codes = sorted(r.status_code for r in results)
    assert codes == [201, 201, 409, 409]
    assert await seats_booked(session, departure.id) == 4


async def test_idempotency_key_returns_same_booking(client: AsyncClient, session: AsyncSession) -> None:
    departure = await add_departure(session)
    headers = {"Idempotency-Key": "form-123"}

    first = await client.post("/api/bookings", json=booking_payload(departure.id), headers=headers)
    second = await client.post("/api/bookings", json=booking_payload(departure.id), headers=headers)

    assert first.status_code == 201
    assert second.status_code == 200
    assert second.json()["id"] == first.json()["id"]
    assert await seats_booked(session, departure.id) == 2  # reserved once


async def test_idempotency_key_with_other_payload_is_rejected(client: AsyncClient, session: AsyncSession) -> None:
    departure = await add_departure(session)
    headers = {"Idempotency-Key": "form-456"}
    await client.post("/api/bookings", json=booking_payload(departure.id, adults=2), headers=headers)

    res = await client.post("/api/bookings", json=booking_payload(departure.id, adults=3), headers=headers)

    assert res.status_code == 409
    assert res.json()["error"]["code"] == "idempotency_key_reused"


async def test_validation_errors(client: AsyncClient, session: AsyncSession) -> None:
    departure = await add_departure(session)
    bad = booking_payload(departure.id) | {"phone": "abc", "email": "no-at-sign", "adults": 9}

    res = await client.post("/api/bookings", json=bad)

    assert res.status_code == 422
    fields = {err["loc"][-1] for err in res.json()["detail"]}
    assert fields == {"phone", "email", "adults"}


async def test_unpaid_booking_expires_and_returns_seats(
    client: AsyncClient, session: AsyncSession, clock: FakeClock
) -> None:
    departure = await add_departure(session, seats_total=4)
    booking_id = (await client.post("/api/bookings", json=booking_payload(departure.id))).json()["id"]

    clock.advance(minutes=16)
    res = await client.get(f"/api/bookings/{booking_id}")

    assert res.json()["status"] == "expired"
    assert await seats_booked(session, departure.id) == 0


async def test_cancel_returns_seats_once(client: AsyncClient, session: AsyncSession) -> None:
    departure = await add_departure(session)
    booking_id = (await client.post("/api/bookings", json=booking_payload(departure.id))).json()["id"]

    first = await client.post(f"/api/bookings/{booking_id}/cancel")
    second = await client.post(f"/api/bookings/{booking_id}/cancel")

    assert first.json()["status"] == "cancelled"
    assert second.json()["status"] == "cancelled"
    assert await seats_booked(session, departure.id) == 0


async def test_unknown_booking_is_404(client: AsyncClient) -> None:
    res = await client.get("/api/bookings/does-not-exist")
    assert res.status_code == 404
    assert res.json()["error"]["code"] == "booking_not_found"
