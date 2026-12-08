import hashlib
import hmac
import logging
import secrets
from datetime import datetime

from pydantic import ValidationError
from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from ..errors import ConflictError, DomainError, NotFoundError, UnauthorizedError
from ..models import BookingStatus, Payment, PaymentStatus
from ..schemas import WebhookEvent
from .bookings import get_booking, release_expired_holds, transition_status

logger = logging.getLogger(__name__)


def sign(body: bytes, secret: str) -> str:
    return hmac.new(secret.encode(), body, hashlib.sha256).hexdigest()


def verify_signature(body: bytes, signature: str | None, secret: str) -> None:
    if not signature or not hmac.compare_digest(sign(body, secret), signature):
        raise UnauthorizedError("invalid_signature", "Неверная подпись вебхука")


async def start_payment(session: AsyncSession, booking_id: str, now: datetime) -> Payment:
    """Create a payment for a booking, or return the one that is still pending."""
    booking = await get_booking(session, booking_id, now)
    if booking.status != BookingStatus.PENDING_PAYMENT:
        raise ConflictError("booking_not_payable", "Эту бронь уже нельзя оплатить")

    pending = await session.scalar(
        select(Payment).where(Payment.booking_id == booking.id, Payment.status == PaymentStatus.PENDING)
    )
    if pending is not None:
        return pending

    payment = Payment(
        booking_id=booking.id,
        provider_ref=f"fp_{secrets.token_hex(12)}",
        amount=booking.total_price,
        status=PaymentStatus.PENDING,
        created_at=now,
    )
    session.add(payment)
    await session.commit()
    logger.info("payment_started booking=%s ref=%s amount=%d", booking.id, payment.provider_ref, payment.amount)
    return payment


async def get_payment_by_ref(session: AsyncSession, provider_ref: str) -> Payment:
    payment = await session.scalar(select(Payment).where(Payment.provider_ref == provider_ref))
    if payment is None:
        raise NotFoundError("payment_not_found", "Платёж не найден")
    return payment


async def handle_webhook(
    session: AsyncSession, body: bytes, signature: str | None, *, secret: str, now: datetime
) -> Payment:
    """Apply a provider notification. Safe to receive the same event many times."""
    verify_signature(body, signature, secret)
    try:
        event = WebhookEvent.model_validate_json(body)
    except ValidationError as exc:
        raise DomainError("invalid_payload", "Некорректное тело вебхука") from exc

    payment = await get_payment_by_ref(session, event.provider_ref)
    # expire holds first, so a payment that arrives too late is detected below
    await release_expired_holds(session, now)

    if payment.status != PaymentStatus.PENDING:
        logger.info("webhook_duplicate ref=%s status=%s", payment.provider_ref, payment.status.value)
        return payment
    if event.amount != payment.amount:
        raise ConflictError("amount_mismatch", "Сумма в уведомлении не совпадает с суммой платежа")

    new_status = PaymentStatus.FAILED if event.status == "failed" else PaymentStatus.SUCCEEDED
    # Claim the payment with a compare-and-set: if the provider delivers the same
    # event twice in parallel, only one delivery gets past this point.
    if not await _set_payment_status(session, payment.id, PaymentStatus.PENDING, new_status):
        await session.rollback()
        logger.info("webhook_duplicate_race ref=%s", payment.provider_ref)
        return await _reload(session, payment.provider_ref)

    if new_status == PaymentStatus.SUCCEEDED and not await transition_status(
        session, payment.booking_id, BookingStatus.PENDING_PAYMENT, BookingStatus.PAID
    ):
        # the hold expired or the booking was cancelled before the money came
        await _set_payment_status(session, payment.id, new_status, PaymentStatus.REFUND_REQUIRED)
        logger.warning("payment_refund_required ref=%s booking=%s", payment.provider_ref, payment.booking_id)

    await session.commit()
    payment = await _reload(session, payment.provider_ref)
    logger.info("webhook_applied ref=%s status=%s", payment.provider_ref, payment.status.value)
    return payment


async def _set_payment_status(
    session: AsyncSession, payment_id: str, from_status: PaymentStatus, to_status: PaymentStatus
) -> bool:
    result = await session.execute(
        update(Payment)
        .where(Payment.id == payment_id, Payment.status == from_status)
        .values(status=to_status)
        .returning(Payment.id)
        .execution_options(synchronize_session=False)
    )
    return result.scalar_one_or_none() is not None


async def _reload(session: AsyncSession, provider_ref: str) -> Payment:
    session.expire_all()
    return await get_payment_by_ref(session, provider_ref)
