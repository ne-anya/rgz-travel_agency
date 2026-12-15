from enum import StrEnum


class Status(StrEnum):
    DRAFT = "draft"
    ON_REVIEW = "on_review"
    ON_ASSESSMENT = "on_assessment"
    AWAITING_APPROVAL = "awaiting_approval"
    AWAITING_PAYMENT = "awaiting_payment"
    PAID = "paid"
    BOOKED = "booked"
    COMPLETED = "completed"
    REJECTED = "rejected"
    CANCELLED = "cancelled"
    EXPIRED = "expired"


class Role(StrEnum):
    CLIENT = "client"
    MANAGER = "manager"
    ACCOUNTANT = "accountant"
    SYSTEM = "system"


class Action(StrEnum):
    CREATE_APPLICATION = "createApplication"
    UPDATE_APPLICATION = "updateApplication"
    SUBMIT_APPLICATION = "submitApplication"
    VALIDATE_APPLICATION = "validateApplication"
    CHECK_AVAILABILITY = "checkAvailability"
    CALCULATE_PRICE = "calculatePrice"
    PROCESS_ASSESSMENT = "processAssessment"
    ACCEPT_OFFER = "acceptOffer"
    CANCEL_APPLICATION = "cancelApplication"
    CONFIRM_PAYMENT = "confirmPayment"
    EXPIRE_PAYMENT = "expirePayment"
    CONFIRM_BOOKING = "confirmBooking"
    ISSUE_DOCUMENTS = "issueDocuments"


FINAL_STATUSES = {
    Status.COMPLETED,
    Status.REJECTED,
    Status.CANCELLED,
    Status.EXPIRED,
}