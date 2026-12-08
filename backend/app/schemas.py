from datetime import UTC, date, datetime
from typing import Annotated, Literal, Self

from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_serializer, model_validator

from .models import BookingStatus, MealPlan, PaymentStatus

SortOrder = Literal["price_asc", "price_desc", "date"]


class SearchParams(BaseModel):
    """Query parameters of GET /api/tours/search."""

    model_config = ConfigDict(extra="forbid")

    country: str | None = None
    departure_city: str | None = None
    date_from: date | None = None
    date_to: date | None = None
    nights_min: int | None = Field(default=None, ge=1, le=30)
    nights_max: int | None = Field(default=None, ge=1, le=30)
    adults: int = Field(default=2, ge=1, le=6)
    price_max: int | None = Field(default=None, ge=0, description="Max price per adult, KZT")
    sort: SortOrder = "price_asc"
    page: int = Field(default=1, ge=1)
    page_size: int = Field(default=12, ge=1, le=50)

    @model_validator(mode="after")
    def check_ranges(self) -> Self:
        if self.date_from and self.date_to and self.date_to < self.date_from:
            raise ValueError("date_to must not be earlier than date_from")
        if self.nights_min and self.nights_max and self.nights_max < self.nights_min:
            raise ValueError("nights_max must not be less than nights_min")
        return self


class TourOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    title: str
    country: str
    city: str
    hotel: str
    stars: int
    meal: MealPlan
    description: str


class DepartureOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    start_date: date
    nights: int
    departure_city: str
    price_per_adult: int
    seats_left: int
    tour: TourOut


class SearchResult(BaseModel):
    items: list[DepartureOut]
    total: int
    page: int
    page_size: int


Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=120)]
Phone = Annotated[str, StringConstraints(strip_whitespace=True, pattern=r"^\+?[0-9][0-9 ()-]{8,18}[0-9]$")]
Email = Annotated[
    str, StringConstraints(strip_whitespace=True, to_lower=True, max_length=254, pattern=r"^[^@\s]+@[^@\s]+\.[^@\s]+$")
]


class BookingCreate(BaseModel):
    model_config = ConfigDict(extra="forbid")

    departure_id: int
    adults: int = Field(ge=1, le=6)
    customer_name: Name
    phone: Phone
    email: Email


def _as_utc(value: datetime) -> str:
    return value.replace(tzinfo=UTC).isoformat()


class BookingOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    status: BookingStatus
    adults: int
    total_price: int
    customer_name: str
    phone: str
    email: str
    created_at: datetime
    expires_at: datetime
    departure: DepartureOut

    @field_serializer("created_at", "expires_at")
    def serialize_dt(self, value: datetime) -> str:
        return _as_utc(value)


class PaymentOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    booking_id: str
    provider_ref: str
    amount: int
    status: PaymentStatus
    checkout_url: str


class WebhookEvent(BaseModel):
    """Body the payment provider sends to POST /api/payments/webhook."""

    provider_ref: str
    status: Literal["succeeded", "failed"]
    amount: int


class FakeCheckoutOut(BaseModel):
    provider_ref: str
    amount: int
    status: PaymentStatus
    booking_id: str


class FakeCompleteIn(BaseModel):
    result: Literal["succeeded", "failed"]


class ErrorBody(BaseModel):
    code: str
    message: str


class ErrorResponse(BaseModel):
    error: ErrorBody
