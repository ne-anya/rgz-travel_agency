from datetime import date, datetime
from decimal import Decimal
from uuid import UUID

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictBool,
)

from app.action_data import TourData
from app.enums import Status


class CreateApplicationRequest(TourData):
    comment: str | None = None


class ActionRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    comment: str | None = None

    client_name: str | None = None
    client_email: str | None = None
    destination: str | None = None

    start_date: date | None = None
    end_date: date | None = None

    tourists_count: int | None = None
    budget: Decimal | None = None

    tour_available: StrictBool | None = None
    total_price: Decimal | None = None
    paid_amount: Decimal | None = None
    booking_number: str | None = None


class TourRequestResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: UUID
    number: str
    status: Status

    created_at: datetime
    updated_at: datetime

    client_name: str
    client_email: str
    destination: str

    start_date: date
    end_date: date

    tourists_count: int
    budget: Decimal

    total_price: Decimal | None
    tour_available: bool | None

    availability_checked: bool
    price_calculated: bool

    paid_amount: Decimal
    payment_deadline: datetime | None
    booking_number: str | None


class TourRequestListResponse(BaseModel):
    items: list[TourRequestResponse]
    total: int


class HistoryResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    request_id: UUID
    action: str

    from_status: Status | None
    to_status: Status

    actor_role: str
    actor: str
    comment: str | None
    occurred_at: datetime


class HealthResponse(BaseModel):
    status: str
    db: str


class ErrorResponse(BaseModel):
    error: str
    detail: str