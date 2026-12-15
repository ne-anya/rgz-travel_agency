from datetime import date
from decimal import Decimal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictBool,
    ValidationError,
)

from app.exceptions import ConditionNotMet


class ActionData(BaseModel):
    model_config = ConfigDict(extra="forbid")


class EmptyData(ActionData):
    pass


class TourData(ActionData):
    client_name: str = Field(max_length=200)
    client_email: str = Field(max_length=254)
    destination: str = Field(max_length=200)

    start_date: date
    end_date: date

    tourists_count: int = Field(
        ge=-2147483648,
        le=2147483647,
    )

    budget: Decimal = Field(
        max_digits=12,
        decimal_places=2,
    )


class AvailabilityData(ActionData):
    tour_available: StrictBool


class PriceData(ActionData):
    total_price: Decimal = Field(
        gt=0,
        max_digits=12,
        decimal_places=2,
    )


class PaymentData(ActionData):
    paid_amount: Decimal = Field(
        gt=0,
        max_digits=12,
        decimal_places=2,
    )


class BookingData(ActionData):
    booking_number: str = Field(
        min_length=1,
        max_length=100,
    )


def parse_data(model, data):
    try:
        return model.model_validate(data)

    except ValidationError as exc:
        error = exc.errors(
            include_url=False,
            include_input=False,
            include_context=False,
        )[0]

        field = ".".join(
            str(part) for part in error["loc"]
        )

        raise ConditionNotMet(
            f"Некорректные данные: "
            f"{field}: {error['msg']}"
        ) from exc