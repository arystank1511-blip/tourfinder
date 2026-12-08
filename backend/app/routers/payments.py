from typing import Annotated

from fastapi import APIRouter, Header, Request

from ..deps import ClockDep, SessionDep, SettingsDep
from ..errors import NotFoundError
from ..schemas import ErrorResponse, FakeCheckoutOut, FakeCompleteIn, WebhookEvent
from ..services import payments as service

router = APIRouter(tags=["payments"])


@router.post("/payments/webhook", responses={401: {"model": ErrorResponse}, 409: {"model": ErrorResponse}})
async def payment_webhook(
    request: Request,
    session: SessionDep,
    clock: ClockDep,
    settings: SettingsDep,
    x_signature: Annotated[str | None, Header()] = None,
) -> dict[str, str]:
    """Called by the payment provider. The body is signed with HMAC-SHA256."""
    body = await request.body()
    payment = await service.handle_webhook(
        session, body, x_signature, secret=settings.payment_webhook_secret, now=clock()
    )
    return {"status": payment.status.value}


# --- Test payment provider -------------------------------------------------
# Stands in for a real acquirer's hosted checkout page. It signs its
# notification with the shared secret and goes through the same webhook code.

fake_router = APIRouter(prefix="/fake-provider", tags=["fake payment provider"])


def _ensure_enabled(enabled: bool) -> None:
    if not enabled:
        raise NotFoundError("not_found", "Not found")


@fake_router.get("/payments/{provider_ref}", response_model=FakeCheckoutOut)
async def fake_checkout(provider_ref: str, session: SessionDep, settings: SettingsDep) -> FakeCheckoutOut:
    _ensure_enabled(settings.fake_provider_enabled)
    payment = await service.get_payment_by_ref(session, provider_ref)
    return FakeCheckoutOut(
        provider_ref=payment.provider_ref,
        amount=payment.amount,
        status=payment.status,
        booking_id=payment.booking_id,
    )


@fake_router.post("/payments/{provider_ref}/complete", response_model=FakeCheckoutOut)
async def fake_complete(
    provider_ref: str, data: FakeCompleteIn, session: SessionDep, clock: ClockDep, settings: SettingsDep
) -> FakeCheckoutOut:
    _ensure_enabled(settings.fake_provider_enabled)
    payment = await service.get_payment_by_ref(session, provider_ref)
    body = WebhookEvent(provider_ref=provider_ref, status=data.result, amount=payment.amount).model_dump_json()
    signature = service.sign(body.encode(), settings.payment_webhook_secret)
    payment = await service.handle_webhook(
        session, body.encode(), signature, secret=settings.payment_webhook_secret, now=clock()
    )
    return FakeCheckoutOut(
        provider_ref=payment.provider_ref,
        amount=payment.amount,
        status=payment.status,
        booking_id=payment.booking_id,
    )
