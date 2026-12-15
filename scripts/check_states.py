from sqlalchemy import select

from app.database import SessionLocal
from app.exceptions import AppError
from app.models import TourRequestHistory
from app.services import (
    create_application,
    execute_action,
)


def main():
    with SessionLocal() as db:
        request = create_application(
            db=db,
            role="client",
            actor="Иван Иванов",
            data={
                "client_name": "Иван Иванов",
                "client_email": "ivan@example.com",
                "destination": "Турция",
                "start_date": "2027-07-10",
                "end_date": "2027-07-20",
                "tourists_count": 2,
                "budget": "150000.00",
            },
        )

        request_id = request.id

        print("Заявка создана:", request.number)
        print("Статус:", request.status)

    def run(action, role, expected, data=None):
        with SessionLocal() as db:
            request = execute_action(
                db=db,
                request_id=request_id,
                action=action,
                role=role,
                actor="Test user",
                data=data,
            )

            print(f"{action}: {request.status}")

            assert request.status == expected

    def expect_error(action, role, code, data=None):
        try:
            with SessionLocal() as db:
                execute_action(
                    db=db,
                    request_id=request_id,
                    action=action,
                    role=role,
                    actor="Test user",
                    data=data,
                )

        except AppError as exc:
            print(
                f"Ожидаемая ошибка: "
                f"{exc.status_code} {exc.detail}"
            )

            assert exc.status_code == code

        else:
            raise AssertionError(
                "Ожидаемая ошибка не возникла"
            )

    run(
        "submitApplication",
        "client",
        "on_review",
    )

    run(
        "validateApplication",
        "manager",
        "on_assessment",
    )

    run(
        "checkAvailability",
        "manager",
        "on_assessment",
        {"tour_available": True},
    )

    expect_error(
        "processAssessment",
        "system",
        422,
    )

    run(
        "calculatePrice",
        "accountant",
        "on_assessment",
        {"total_price": "135000.00"},
    )

    run(
        "processAssessment",
        "system",
        "awaiting_approval",
    )

    run(
        "acceptOffer",
        "client",
        "awaiting_payment",
    )

    expect_error(
        "confirmPayment",
        "client",
        403,
        {"paid_amount": "135000.00"},
    )

    expect_error(
        "confirmPayment",
        "accountant",
        422,
        {"paid_amount": "100000.00"},
    )

    run(
        "confirmPayment",
        "accountant",
        "paid",
        {"paid_amount": "135000.00"},
    )

    run(
        "confirmBooking",
        "manager",
        "booked",
        {"booking_number": "BOOK-001"},
    )

    run(
        "issueDocuments",
        "manager",
        "completed",
    )

    expect_error(
        "cancelApplication",
        "client",
        409,
    )


    with SessionLocal() as db:
        query = (
            select(TourRequestHistory)
            .where(
                TourRequestHistory.request_id == request_id
            )
            .order_by(TourRequestHistory.id)
        )

        history = db.scalars(query).all()

        print("\nИстория действий:")

        for record in history:
            print(
                record.action,
                record.from_status,
                "->",
                record.to_status,
            )

        assert len(history) == 10

    print("\nВсе проверки пройдены успешно!")


if __name__ == "__main__":
    main()