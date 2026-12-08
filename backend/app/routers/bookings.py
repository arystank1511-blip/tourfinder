from typing import Annotated, Any

from fastapi import APIRouter, Header, Response, status

from ..deps import ClockDep, SessionDep, SettingsDep
from ..schemas import BookingCreate, BookingOut, ErrorResponse, PaymentOut
from ..services import bookings as service
from ..services import payments as payment_service

router = APIRouter(tags=["bookings"])

_ERRORS: dict[int | str, dict[str, Any]] = {404: {"model": ErrorResponse}, 409: {"model": ErrorResponse}}


@router.post("/bookings", response_model=BookingOut, status_code=status.HTTP_201_CREATED, responses=_ERRORS)
async def create_booking(
    data: BookingCreate,
    response: Response,
    session: SessionDep,
    clock: ClockDep,
    settings: SettingsDep,
    idempotency_key: Annotated[str | None, Header(max_length=80)] = None,
) -> BookingOut:
    """Reserve seats for `booking_hold_minutes`. Send an Idempotency-Key header so
    a retried request (double click, flaky network) never books twice."""
    booking, created = await service.create_booking(
        session,
        data,
        idempotency_key=idempotency_key,
        now=clock(),
        hold_minutes=settings.booking_hold_minutes,
    )
    if not created:
        response.status_code = status.HTTP_200_OK
    return BookingOut.model_validate(booking)


@router.get("/bookings/{booking_id}", response_model=BookingOut, responses=_ERRORS)
async def get_booking(booking_id: str, session: SessionDep, clock: ClockDep) -> BookingOut:
    return BookingOut.model_validate(await service.get_booking(session, booking_id, clock()))


@router.post("/bookings/{booking_id}/cancel", response_model=BookingOut, responses=_ERRORS)
async def cancel_booking(booking_id: str, session: SessionDep, clock: ClockDep) -> BookingOut:
    return BookingOut.model_validate(await service.cancel_booking(session, booking_id, clock()))


@router.post(
    "/bookings/{booking_id}/payments",
    response_model=PaymentOut,
    status_code=status.HTTP_201_CREATED,
    responses=_ERRORS,
)
async def start_payment(booking_id: str, session: SessionDep, clock: ClockDep) -> PaymentOut:
    payment = await payment_service.start_payment(session, booking_id, clock())
    return PaymentOut(
        id=payment.id,
        booking_id=payment.booking_id,
        provider_ref=payment.provider_ref,
        amount=payment.amount,
        status=payment.status,
        checkout_url=f"/pay/{payment.provider_ref}",
    )
