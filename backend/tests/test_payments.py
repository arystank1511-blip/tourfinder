import json

from httpx import AsyncClient
from sqlalchemy.ext.asyncio import AsyncSession

from app.services.payments import sign

from .conftest import WEBHOOK_SECRET, FakeClock, add_departure, booking_payload


async def _booking_with_payment(client: AsyncClient, session: AsyncSession) -> tuple[str, dict[str, object]]:
    departure = await add_departure(session, price=300_000)
    booking_id = (await client.post("/api/bookings", json=booking_payload(departure.id))).json()["id"]
    payment = (await client.post(f"/api/bookings/{booking_id}/payments")).json()
    return booking_id, payment


async def _webhook(client: AsyncClient, event: dict[str, object], secret: str = WEBHOOK_SECRET) -> tuple[int, dict]:
    body = json.dumps(event).encode()
    res = await client.post(
        "/api/payments/webhook",
        content=body,
        headers={"X-Signature": sign(body, secret), "Content-Type": "application/json"},
    )
    return res.status_code, res.json()


async def test_start_payment_is_idempotent(client: AsyncClient, session: AsyncSession) -> None:
    booking_id, payment = await _booking_with_payment(client, session)

    again = (await client.post(f"/api/bookings/{booking_id}/payments")).json()

    assert payment["amount"] == 600_000
    assert payment["checkout_url"] == f"/pay/{payment['provider_ref']}"
    assert again["provider_ref"] == payment["provider_ref"]


async def test_successful_webhook_marks_booking_paid(client: AsyncClient, session: AsyncSession) -> None:
    booking_id, payment = await _booking_with_payment(client, session)
    event = {"provider_ref": payment["provider_ref"], "status": "succeeded", "amount": 600_000}

    code, body = await _webhook(client, event)

    assert (code, body) == (200, {"status": "succeeded"})
    assert (await client.get(f"/api/bookings/{booking_id}")).json()["status"] == "paid"


async def test_repeated_webhook_changes_nothing(client: AsyncClient, session: AsyncSession) -> None:
    booking_id, payment = await _booking_with_payment(client, session)
    event = {"provider_ref": payment["provider_ref"], "status": "succeeded", "amount": 600_000}

    await _webhook(client, event)
    code, body = await _webhook(client, {**event, "status": "failed"})

    assert (code, body) == (200, {"status": "succeeded"})
    assert (await client.get(f"/api/bookings/{booking_id}")).json()["status"] == "paid"


async def test_webhook_with_bad_signature_is_rejected(client: AsyncClient, session: AsyncSession) -> None:
    booking_id, payment = await _booking_with_payment(client, session)
    event = {"provider_ref": payment["provider_ref"], "status": "succeeded", "amount": 600_000}

    code, body = await _webhook(client, event, secret="attacker")

    assert code == 401
    assert body["error"]["code"] == "invalid_signature"
    assert (await client.get(f"/api/bookings/{booking_id}")).json()["status"] == "pending_payment"


async def test_webhook_with_wrong_amount_is_rejected(client: AsyncClient, session: AsyncSession) -> None:
    _, payment = await _booking_with_payment(client, session)
    event = {"provider_ref": payment["provider_ref"], "status": "succeeded", "amount": 1}

    code, body = await _webhook(client, event)

    assert code == 409
    assert body["error"]["code"] == "amount_mismatch"


async def test_failed_payment_keeps_booking_payable(client: AsyncClient, session: AsyncSession) -> None:
    booking_id, payment = await _booking_with_payment(client, session)

    await _webhook(client, {"provider_ref": payment["provider_ref"], "status": "failed", "amount": 600_000})
    retry = (await client.post(f"/api/bookings/{booking_id}/payments")).json()

    assert (await client.get(f"/api/bookings/{booking_id}")).json()["status"] == "pending_payment"
    assert retry["provider_ref"] != payment["provider_ref"]  # a fresh attempt


async def test_late_payment_is_flagged_for_refund(client: AsyncClient, session: AsyncSession, clock: FakeClock) -> None:
    booking_id, payment = await _booking_with_payment(client, session)
    clock.advance(minutes=20)  # hold expired before the money arrived

    code, body = await _webhook(
        client, {"provider_ref": payment["provider_ref"], "status": "succeeded", "amount": 600_000}
    )

    assert (code, body) == (200, {"status": "refund_required"})
    assert (await client.get(f"/api/bookings/{booking_id}")).json()["status"] == "expired"


async def test_paid_booking_cannot_be_cancelled_by_client(client: AsyncClient, session: AsyncSession) -> None:
    booking_id, payment = await _booking_with_payment(client, session)
    await _webhook(client, {"provider_ref": payment["provider_ref"], "status": "succeeded", "amount": 600_000})

    res = await client.post(f"/api/bookings/{booking_id}/cancel")

    assert res.status_code == 409
    assert res.json()["error"]["code"] == "booking_paid"


async def test_fake_provider_flow(client: AsyncClient, session: AsyncSession) -> None:
    booking_id, payment = await _booking_with_payment(client, session)
    ref = payment["provider_ref"]

    page = (await client.get(f"/api/fake-provider/payments/{ref}")).json()
    done = (await client.post(f"/api/fake-provider/payments/{ref}/complete", json={"result": "succeeded"})).json()

    assert page["amount"] == 600_000
    assert done["status"] == "succeeded"
    assert (await client.get(f"/api/bookings/{booking_id}")).json()["status"] == "paid"
