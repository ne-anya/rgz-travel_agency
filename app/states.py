from datetime import datetime, timedelta, timezone

from app.action_data import (
    AvailabilityData,
    BookingData,
    EmptyData,
    PaymentData,
    PriceData,
    TourData,
    parse_data,
)
from app.enums import Action, Role, Status
from app.exceptions import (
    ConditionNotMet,
    Forbidden,
    InvalidAction,
)


class BaseState:
    allowed_actions = {}

    def get_allowed_actions(self, role):
        return [
            action.value
            for action, allowed_role
            in self.allowed_actions.items()
            if role == allowed_role
        ]

    def execute(self, request, action, role, data):
        if action not in self.allowed_actions:
            raise InvalidAction()

        if self.allowed_actions[action] != role:
            raise Forbidden()

        handler = getattr(self, action.value)
        handler(request, data)


class DraftState(BaseState):
    allowed_actions = {
        Action.UPDATE_APPLICATION: Role.CLIENT,
        Action.SUBMIT_APPLICATION: Role.CLIENT,
    }

    def updateApplication(self, request, data):
        if not data:
            raise ConditionNotMet(
                "Не переданы данные для изменения"
            )

        current_data = {
            field: getattr(request, field)
            for field in TourData.model_fields
        }

        current_data.update(data)

        validated = parse_data(
            TourData,
            current_data,
        )

        for field, value in validated.model_dump().items():
            setattr(request, field, value)

    def submitApplication(self, request, data):
        parse_data(EmptyData, data)

        required = (
            request.client_name,
            request.client_email,
            request.destination,
        )

        if not all(value.strip() for value in required):
            raise ConditionNotMet(
                "Обязательные поля не заполнены"
            )

        request.status = Status.ON_REVIEW.value


class ReviewState(BaseState):
    allowed_actions = {
        Action.VALIDATE_APPLICATION: Role.MANAGER,
    }

    def validateApplication(self, request, data):
        parse_data(EmptyData, data)

        data_valid = (
            bool(request.client_name.strip())
            and bool(request.destination.strip())
            and bool(request.client_email.strip())
            and "@" in request.client_email
            and request.end_date > request.start_date
            and request.tourists_count > 0
            and request.budget > 0
        )

        if not data_valid:
            request.status = Status.DRAFT.value
            return

        request.availability_checked = False
        request.price_calculated = False
        request.tour_available = None
        request.total_price = None

        request.status = Status.ON_ASSESSMENT.value


class AssessmentState(BaseState):
    allowed_actions = {
        Action.CHECK_AVAILABILITY: Role.MANAGER,
        Action.CALCULATE_PRICE: Role.ACCOUNTANT,
        Action.PROCESS_ASSESSMENT: Role.SYSTEM,
    }

    def checkAvailability(self, request, data):
        validated = parse_data(
            AvailabilityData,
            data,
        )

        if request.availability_checked:
            raise ConditionNotMet(
                "Доступность тура уже проверена"
            )

        request.tour_available = validated.tour_available
        request.availability_checked = True

    def calculatePrice(self, request, data):
        validated = parse_data(
            PriceData,
            data,
        )

        if request.price_calculated:
            raise ConditionNotMet(
                "Стоимость тура уже рассчитана"
            )

        request.total_price = validated.total_price
        request.price_calculated = True

    def processAssessment(self, request, data):
        parse_data(EmptyData, data)

        if not (
            request.availability_checked
            and request.price_calculated
        ):
            raise ConditionNotMet(
                "Не все параллельные проверки завершены"
            )

        if (
            request.total_price is None
            or request.tour_available is None
        ):
            raise ConditionNotMet(
                "Отсутствуют результаты проверок"
            )

        if (
            not request.tour_available
            or request.total_price > request.budget
        ):
            request.status = Status.REJECTED.value

        else:
            request.status = (
                Status.AWAITING_APPROVAL.value
            )

class ApprovalState(BaseState):
    allowed_actions = {
        Action.ACCEPT_OFFER: Role.CLIENT,
        Action.CANCEL_APPLICATION: Role.CLIENT,
    }

    def acceptOffer(self, request, data):
        parse_data(EmptyData, data)

        request.payment_deadline = (
            datetime.now(timezone.utc)
            + timedelta(hours=48)
        )

        request.status = Status.AWAITING_PAYMENT.value

    def cancelApplication(self, request, data):
        parse_data(EmptyData, data)
        request.status = Status.CANCELLED.value


class PaymentState(BaseState):
    allowed_actions = {
        Action.CONFIRM_PAYMENT: Role.ACCOUNTANT,
        Action.CANCEL_APPLICATION: Role.CLIENT,
        Action.EXPIRE_PAYMENT: Role.SYSTEM,
    }

    def confirmPayment(self, request, data):
        validated = parse_data(
            PaymentData,
            data,
        )

        if (
            request.total_price is None
            or validated.paid_amount < request.total_price
        ):
            raise ConditionNotMet(
                "Тур оплачен не полностью"
            )

        request.paid_amount = validated.paid_amount
        request.status = Status.PAID.value

    def cancelApplication(self, request, data):
        parse_data(EmptyData, data)
        request.status = Status.CANCELLED.value

    def expirePayment(self, request, data):
        parse_data(EmptyData, data)
        request.status = Status.EXPIRED.value


class PaidState(BaseState):
    allowed_actions = {
        Action.CONFIRM_BOOKING: Role.MANAGER,
    }

    def confirmBooking(self, request, data):
        validated = parse_data(
            BookingData,
            data,
        )

        booking_number = validated.booking_number.strip()

        if not booking_number:
            raise ConditionNotMet(
                "Не указан номер бронирования"
            )

        request.booking_number = booking_number
        request.status = Status.BOOKED.value


class BookedState(BaseState):
    allowed_actions = {
        Action.ISSUE_DOCUMENTS: Role.MANAGER,
    }

    def issueDocuments(self, request, data):
        parse_data(EmptyData, data)
        request.status = Status.COMPLETED.value


class CompletedState(BaseState):
    allowed_actions = {}


class RejectedState(BaseState):
    allowed_actions = {}


class CancelledState(BaseState):
    allowed_actions = {}


class ExpiredState(BaseState):
    allowed_actions = {}


STATE_CLASSES = {
    Status.DRAFT: DraftState,
    Status.ON_REVIEW: ReviewState,
    Status.ON_ASSESSMENT: AssessmentState,
    Status.AWAITING_APPROVAL: ApprovalState,
    Status.AWAITING_PAYMENT: PaymentState,
    Status.PAID: PaidState,
    Status.BOOKED: BookedState,
    Status.COMPLETED: CompletedState,
    Status.REJECTED: RejectedState,
    Status.CANCELLED: CancelledState,
    Status.EXPIRED: ExpiredState,
}


def get_state(status):
    return STATE_CLASSES[Status(status)]()