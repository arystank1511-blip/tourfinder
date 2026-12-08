import enum
import uuid
from datetime import date, datetime

from sqlalchemy import CheckConstraint, Date, DateTime, Enum, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .db import Base


class MealPlan(enum.StrEnum):
    RO = "RO"  # room only
    BB = "BB"  # breakfast
    HB = "HB"  # half board
    AI = "AI"  # all inclusive


class BookingStatus(enum.StrEnum):
    PENDING_PAYMENT = "pending_payment"
    PAID = "paid"
    CANCELLED = "cancelled"
    EXPIRED = "expired"


class PaymentStatus(enum.StrEnum):
    PENDING = "pending"
    SUCCEEDED = "succeeded"
    FAILED = "failed"
    # money arrived after the booking hold had expired: must be refunded by an operator
    REFUND_REQUIRED = "refund_required"


def _uuid() -> str:
    return str(uuid.uuid4())


def _enum(enum_cls: type[enum.Enum]) -> Enum:
    return Enum(enum_cls, native_enum=False, length=20, values_callable=lambda e: [m.value for m in e])


class Tour(Base):
    __tablename__ = "tours"

    id: Mapped[int] = mapped_column(primary_key=True)
    title: Mapped[str] = mapped_column(String(200))
    country: Mapped[str] = mapped_column(String(80), index=True)
    city: Mapped[str] = mapped_column(String(80))
    hotel: Mapped[str] = mapped_column(String(160))
    stars: Mapped[int] = mapped_column(Integer)
    meal: Mapped[MealPlan] = mapped_column(_enum(MealPlan))
    description: Mapped[str] = mapped_column(Text, default="")

    departures: Mapped[list["Departure"]] = relationship(back_populates="tour")


class Departure(Base):
    """A concrete tour date with its own price and seat quota."""

    __tablename__ = "departures"
    __table_args__ = (CheckConstraint("seats_booked >= 0 AND seats_booked <= seats_total", name="ck_departure_seats"),)

    id: Mapped[int] = mapped_column(primary_key=True)
    tour_id: Mapped[int] = mapped_column(ForeignKey("tours.id"), index=True)
    start_date: Mapped[date] = mapped_column(Date, index=True)
    nights: Mapped[int] = mapped_column(Integer)
    departure_city: Mapped[str] = mapped_column(String(80))
    price_per_adult: Mapped[int] = mapped_column(Integer)  # KZT
    seats_total: Mapped[int] = mapped_column(Integer)
    seats_booked: Mapped[int] = mapped_column(Integer, default=0)

    tour: Mapped[Tour] = relationship(back_populates="departures")

    @property
    def seats_left(self) -> int:
        return self.seats_total - self.seats_booked


class Booking(Base):
    __tablename__ = "bookings"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    departure_id: Mapped[int] = mapped_column(ForeignKey("departures.id"), index=True)
    adults: Mapped[int] = mapped_column(Integer)
    customer_name: Mapped[str] = mapped_column(String(120))
    phone: Mapped[str] = mapped_column(String(32))
    email: Mapped[str] = mapped_column(String(254))
    total_price: Mapped[int] = mapped_column(Integer)
    status: Mapped[BookingStatus] = mapped_column(_enum(BookingStatus), index=True)
    idempotency_key: Mapped[str | None] = mapped_column(String(80), unique=True)
    # naive UTC everywhere, so SQLite and PostgreSQL behave the same
    created_at: Mapped[datetime] = mapped_column(DateTime)
    expires_at: Mapped[datetime] = mapped_column(DateTime, index=True)

    departure: Mapped[Departure] = relationship()
    payments: Mapped[list["Payment"]] = relationship(back_populates="booking")


class Payment(Base):
    __tablename__ = "payments"

    id: Mapped[str] = mapped_column(String(36), primary_key=True, default=_uuid)
    booking_id: Mapped[str] = mapped_column(ForeignKey("bookings.id"), index=True)
    provider_ref: Mapped[str] = mapped_column(String(64), unique=True)
    amount: Mapped[int] = mapped_column(Integer)
    status: Mapped[PaymentStatus] = mapped_column(_enum(PaymentStatus))
    created_at: Mapped[datetime] = mapped_column(DateTime)

    booking: Mapped[Booking] = relationship(back_populates="payments")
