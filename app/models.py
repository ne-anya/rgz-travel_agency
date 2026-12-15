import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (BigInteger, Boolean, CheckConstraint, Date, DateTime, ForeignKey, Integer, Numeric, String, Text, Uuid, func, text)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base
from app.enums import Status


# Допустимые значения статуса для ограничения CHECK.
STATUS_VALUES = ", ".join(
    f"'{status.value}'" for status in Status
)


def generate_request_number() -> str:
    """Формирование человекочитаемого номера заявки."""
    return f"TR-{uuid.uuid4().hex[:12].upper()}"


class TourRequest(Base):
    """Таблица заявок на туристические туры."""

    __tablename__ = "tour_requests"

    __table_args__ = (
        CheckConstraint(
            f"status IN ({STATUS_VALUES})",
            name="ck_tour_requests_status",
        ),
    )

    # Основные поля заявки.

    id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        primary_key=True,
        default=uuid.uuid4,
    )

    number: Mapped[str] = mapped_column(
        String(30),
        unique=True,
        nullable=False,
        default=generate_request_number,
    )

    status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
        index=True,
        default=Status.DRAFT.value,
        server_default=Status.DRAFT.value,
    )

    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )

    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
        onupdate=func.now(),
    )

    # Данные клиента.

    client_name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )

    client_email: Mapped[str] = mapped_column(
        String(254),
        nullable=False,
    )

    # Параметры туристического тура.

    destination: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )

    start_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )

    end_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
    )

    tourists_count: Mapped[int] = mapped_column(
        Integer,
        nullable=False,
    )

    budget: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
    )

    # Результаты параллельных проверок.

    total_price: Mapped[Decimal | None] = mapped_column(
        Numeric(12, 2),
        nullable=True,
    )

    tour_available: Mapped[bool | None] = mapped_column(
        Boolean,
        nullable=True,
    )

    availability_checked: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("false"),
    )

    price_calculated: Mapped[bool] = mapped_column(
        Boolean,
        nullable=False,
        default=False,
        server_default=text("false"),
    )

    # Оплата и бронирование.

    paid_amount: Mapped[Decimal] = mapped_column(
        Numeric(12, 2),
        nullable=False,
        default=Decimal("0.00"),
        server_default=text("0"),
    )

    payment_deadline: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )

    booking_number: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )


class TourRequestHistory(Base):
    """Таблица истории действий над заявками."""

    __tablename__ = "tour_request_history"

    id: Mapped[int] = mapped_column(
        BigInteger,
        primary_key=True,
        autoincrement=True,
    )

    request_id: Mapped[uuid.UUID] = mapped_column(
        Uuid(as_uuid=True),
        ForeignKey("tour_requests.id"),
        nullable=False,
        index=True,
    )

    action: Mapped[str] = mapped_column(
        String(50),
        nullable=False,
    )

    from_status: Mapped[str | None] = mapped_column(
        String(30),
        nullable=True,
    )

    to_status: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    actor_role: Mapped[str] = mapped_column(
        String(30),
        nullable=False,
    )

    actor: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )

    comment: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )

    occurred_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        server_default=func.now(),
    )