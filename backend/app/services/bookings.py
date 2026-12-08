import logging
from datetime import datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from ..errors import ConflictError, NotFoundError
from ..models import Booking, BookingStatus, Departure
from ..schemas import BookingCreate
from .tours import get_departure

logger = logging.getLogger(__name__)

_BOOKING_LOAD = (selectinload(Booking.departure).selectinload(Departure.tour),)


async def _release_seats(session: AsyncSession, departure_id: int, adults: int) -> None:
    await session.execute(
        update(Departure)
        .where(Departure.id == departure_id)
        .values(seats_booked=Departure.seats_booked - adults)
        .execution_options(synchronize_session=False)
    )


async def transition_status(
    session: AsyncSession, booking_id: str, from_status: BookingStatus, to_status: BookingStatus
) -> bool:
    """Compare-and-set on status. Returns False if another request changed it first."""
    result = await session.execute(
        update(Booking)
        .where(Booking.id == booking_id, Booking.status == from_status)
        .values(status=to_status)
        .returning(Booking.id)
        .execution_options(synchronize_session=False)
    )
    return result.scalar_one_or_none() is not None


async def release_expired_holds(session: AsyncSession, now: datetime) -> int:
    """Expire unpaid bookings whose hold ran out and give their seats back."""
    expired = (
        await session.execute(
            select(Booking.id, Booking.departure_id, Booking.adults).where(
                Booking.status == BookingStatus.PENDING_PAYMENT, Booking.expires_at <= now
            )
        )
    ).all()
    released = 0
    for booking_id, departure_id, adults in expired:
        # the status check inside the UPDATE makes this safe to run from several workers
        if await transition_status(session, booking_id, BookingStatus.PENDING_PAYMENT, BookingStatus.EXPIRED):
            await _release_seats(session, departure_id, adults)
            released += 1
    if released:
        await session.commit()
        logger.info("expired_holds released=%d", released)
    return released


async def get_booking(session: AsyncSession, booking_id: str, now: datetime) -> Booking:
    await release_expired_holds(session, now)
    session.expire_all()  # counters were changed by bulk UPDATEs: reload fresh state
    booking = await session.scalar(select(Booking).where(Booking.id == booking_id).options(*_BOOKING_LOAD))
    if booking is None:
        raise NotFoundError("booking_not_found", "Бронь не найдена")
    return booking


async def _find_by_idempotency_key(session: AsyncSession, key: str) -> Booking | None:
    booking: Booking | None = await session.scalar(
        select(Booking).where(Booking.idempotency_key == key).options(*_BOOKING_LOAD)
    )
    return booking


def _same_request(booking: Booking, data: BookingCreate) -> bool:
    return booking.departure_id == data.departure_id and booking.adults == data.adults and booking.email == data.email


async def create_booking(
    session: AsyncSession,
    data: BookingCreate,
    *,
    idempotency_key: str | None,
    now: datetime,
    hold_minutes: int,
) -> tuple[Booking, bool]:
    """Reserve seats and create a booking that waits for payment.

    Returns (booking, created). A repeated request with the same Idempotency-Key
    returns the original booking instead of reserving seats twice.
    """
    if idempotency_key:
        existing = await _find_by_idempotency_key(session, idempotency_key)
        if existing is not None:
            if not _same_request(existing, data):
                raise ConflictError(
                    "idempotency_key_reused", "Ключ идемпотентности уже использован для другого запроса"
                )
            return existing, False

    await release_expired_holds(session, now)
    departure = await get_departure(session, data.departure_id)
    if departure.start_date <= now.date():
        raise ConflictError("departure_closed", "Продажа на эту дату закрыта")

    # Atomic seat reservation: the WHERE clause is checked and the counter is
    # changed in one statement, so two parallel requests cannot oversell.
    reserved = await session.execute(
        update(Departure)
        .where(Departure.id == departure.id, Departure.seats_booked + data.adults <= Departure.seats_total)
        .values(seats_booked=Departure.seats_booked + data.adults)
        .returning(Departure.id)
        .execution_options(synchronize_session=False)
    )
    if reserved.scalar_one_or_none() is None:
        await session.rollback()
        raise ConflictError("not_enough_seats", "Недостаточно свободных мест на эту дату")

    booking = Booking(
        departure_id=departure.id,
        adults=data.adults,
        customer_name=data.customer_name,
        phone=data.phone,
        email=data.email,
        total_price=departure.price_per_adult * data.adults,
        status=BookingStatus.PENDING_PAYMENT,
        idempotency_key=idempotency_key,
        created_at=now,
        expires_at=now + timedelta(minutes=hold_minutes),
    )
    session.add(booking)
    try:
        await session.commit()
    except IntegrityError:
        # a parallel request with the same Idempotency-Key won the race;
        # rollback also returns the seats reserved above
        await session.rollback()
        if idempotency_key and (existing := await _find_by_idempotency_key(session, idempotency_key)):
            return existing, False
        raise

    logger.info("booking_created id=%s departure=%s adults=%d", booking.id, departure.id, data.adults)
    return await get_booking(session, booking.id, now), True


async def cancel_booking(session: AsyncSession, booking_id: str, now: datetime) -> Booking:
    booking = await get_booking(session, booking_id, now)
    if booking.status == BookingStatus.PAID:
        raise ConflictError("booking_paid", "Оплаченную бронь отменяет оператор с возвратом средств")
    if booking.status != BookingStatus.PENDING_PAYMENT:
        return booking  # already cancelled or expired: cancelling again changes nothing
    if await transition_status(session, booking.id, BookingStatus.PENDING_PAYMENT, BookingStatus.CANCELLED):
        await _release_seats(session, booking.departure_id, booking.adults)
        await session.commit()
        logger.info("booking_cancelled id=%s", booking.id)
    return await get_booking(session, booking_id, now)
