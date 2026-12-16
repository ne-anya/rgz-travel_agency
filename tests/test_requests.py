from uuid import uuid4

import pytest


BASE_URL = "/api/v1/tour-requests"


def headers(role):
    return {
        "X-Role": role,
        "X-Actor": "Test user",
    }


def application_data(**overrides):
    data = {
        "client_name": "Test Client",
        "client_email": "test@example.com",
        "destination": "Turkey",
        "start_date": "2027-07-10",
        "end_date": "2027-07-20",
        "tourists_count": 2,
        "budget": "150000.00",
    }

    data.update(overrides)

    return data


def create_request(client, **overrides):
    response = client.post(
        BASE_URL,
        json=application_data(**overrides),
        headers=headers("client"),
    )

    assert response.status_code == 201, response.text

    return response.json()


def send_action(
    client,
    request_id,
    action,
    role,
    data=None,
):
    return client.post(
        f"{BASE_URL}/{request_id}/actions/{action}",
        json=data if data is not None else {},
        headers=headers(role),
    )


def transition(
    client,
    request_id,
    action,
    role,
    expected_status,
    data=None,
):
    response = send_action(
        client,
        request_id,
        action,
        role,
        data,
    )

    assert response.status_code == 200, response.text

    result = response.json()

    assert result["status"] == expected_status

    return result


def assert_error(response, code, error):
    assert response.status_code == code, response.text

    result = response.json()

    assert set(result) == {"error", "detail"}
    assert result["error"] == error
    assert isinstance(result["detail"], str)


def reach_assessment(client, request_id):
    transition(
        client,
        request_id,
        "submitApplication",
        "client",
        "on_review",
    )

    transition(
        client,
        request_id,
        "validateApplication",
        "manager",
        "on_assessment",
    )


def reach_payment(client):
    request = create_request(client)
    request_id = request["id"]

    reach_assessment(client, request_id)

    transition(
        client,
        request_id,
        "checkAvailability",
        "manager",
        "on_assessment",
        {"tour_available": True},
    )

    transition(
        client,
        request_id,
        "calculatePrice",
        "accountant",
        "on_assessment",
        {"total_price": "135000.00"},
    )

    transition(
        client,
        request_id,
        "processAssessment",
        "system",
        "awaiting_approval",
    )

    transition(
        client,
        request_id,
        "acceptOffer",
        "client",
        "awaiting_payment",
    )

    return request_id


def test_health(client):
    response = client.get("/health")

    assert response.status_code == 200

    assert response.json() == {
        "status": "ok",
        "db": "ok",
    }


def test_create_application(client):
    request = create_request(client)

    assert request["status"] == "draft"
    assert request["id"]
    assert request["number"]
    assert request["destination"] == "Turkey"

    response = client.get(
        f"{BASE_URL}/{request['id']}/history"
    )

    assert response.status_code == 200

    history = response.json()

    assert len(history) == 1
    assert history[0]["action"] == "createApplication"
    assert history[0]["from_status"] is None
    assert history[0]["to_status"] == "draft"


def test_submit_application(client):
    request = create_request(client)
    request_id = request["id"]

    transition(
        client,
        request_id,
        "submitApplication",
        "client",
        "on_review",
    )

    response = client.get(
        f"{BASE_URL}/{request_id}/actions",
        headers=headers("manager"),
    )

    assert response.status_code == 200

    assert response.json() == [
        "validateApplication"
    ]


def test_wrong_role(client):
    request = create_request(client)
    request_id = request["id"]

    response = send_action(
        client,
        request_id,
        "submitApplication",
        "manager",
    )

    assert_error(response, 403, "forbidden")

    current = client.get(
        f"{BASE_URL}/{request_id}"
    )

    assert current.status_code == 200
    assert current.json()["status"] == "draft"


def test_invalid_action(client):
    request = create_request(client)

    response = send_action(
        client,
        request["id"],
        "confirmPayment",
        "accountant",
        {"paid_amount": "150000.00"},
    )

    assert_error(response, 409, "invalid_action")


def test_invalid_request_data(client):
    response = client.post(
        BASE_URL,
        json=application_data(
            tourists_count="incorrect"
        ),
        headers=headers("client"),
    )

    assert_error(response, 422, "validation_error")


def test_parallel_checks(client):
    request = create_request(client)
    request_id = request["id"]

    reach_assessment(client, request_id)

    # Сначала выполняется расчёт стоимости.

    transition(
        client,
        request_id,
        "calculatePrice",
        "accountant",
        "on_assessment",
        {"total_price": "135000.00"},
    )

    # Одной завершённой проверки недостаточно.

    response = send_action(
        client,
        request_id,
        "processAssessment",
        "system",
    )

    assert_error(response, 422, "condition_not_met")

    # Завершаем вторую ветвь.

    transition(
        client,
        request_id,
        "checkAvailability",
        "manager",
        "on_assessment",
        {"tour_available": True},
    )

    result = transition(
        client,
        request_id,
        "processAssessment",
        "system",
        "awaiting_approval",
    )

    assert result["availability_checked"] is True
    assert result["price_calculated"] is True


def test_return_for_revision(client):
    request = create_request(
        client,
        budget="-1000.00",
    )

    request_id = request["id"]

    transition(
        client,
        request_id,
        "submitApplication",
        "client",
        "on_review",
    )

    transition(
        client,
        request_id,
        "validateApplication",
        "manager",
        "draft",
    )

    transition(
        client,
        request_id,
        "updateApplication",
        "client",
        "draft",
        {"budget": "150000.00"},
    )

    reach_assessment(client, request_id)


def test_successful_workflow(client):
    request_id = reach_payment(client)

    # Проверяем недостаточную оплату.

    response = send_action(
        client,
        request_id,
        "confirmPayment",
        "accountant",
        {"paid_amount": "100000.00"},
    )

    assert_error(response, 422, "condition_not_met")

    current = client.get(
        f"{BASE_URL}/{request_id}"
    )

    assert current.status_code == 200
    assert current.json()["status"] == "awaiting_payment"

    # Подтверждаем полную оплату.

    transition(
        client,
        request_id,
        "confirmPayment",
        "accountant",
        "paid",
        {"paid_amount": "135000.00"},
    )

    transition(
        client,
        request_id,
        "confirmBooking",
        "manager",
        "booked",
        {"booking_number": "BOOK-001"},
    )

    transition(
        client,
        request_id,
        "issueDocuments",
        "manager",
        "completed",
    )

    # После завершения отмена невозможна.

    response = send_action(
        client,
        request_id,
        "cancelApplication",
        "client",
    )

    assert_error(response, 409, "invalid_action")

    # Проверяем историю.

    response = client.get(
        f"{BASE_URL}/{request_id}/history"
    )

    assert response.status_code == 200

    history = response.json()

    assert len(history) == 10

    assert [
        record["action"] for record in history
    ] == [
        "createApplication",
        "submitApplication",
        "validateApplication",
        "checkAvailability",
        "calculatePrice",
        "processAssessment",
        "acceptOffer",
        "confirmPayment",
        "confirmBooking",
        "issueDocuments",
    ]

    assert history[-1]["to_status"] == "completed"


def test_list_filters(client):
    destination = f"Test-{uuid4().hex}"

    first = create_request(
        client,
        destination=destination,
    )

    second = create_request(
        client,
        destination=destination,
    )

    transition(
        client,
        second["id"],
        "submitApplication",
        "client",
        "on_review",
    )

    params = [
        ("destination", destination),
        ("status", "draft"),
        ("status", "on_review"),
        ("limit", 1),
    ]

    page_one = client.get(
        BASE_URL,
        params=params + [("offset", 0)],
    )

    page_two = client.get(
        BASE_URL,
        params=params + [("offset", 1)],
    )

    assert page_one.status_code == 200
    assert page_two.status_code == 200

    assert page_one.json()["total"] == 2
    assert page_two.json()["total"] == 2

    assert len(page_one.json()["items"]) == 1
    assert len(page_two.json()["items"]) == 1

    returned_ids = {
        page_one.json()["items"][0]["id"],
        page_two.json()["items"][0]["id"],
    }

    assert returned_ids == {
        first["id"],
        second["id"],
    }


@pytest.mark.parametrize(
    "available, price",
    [
        (False, "135000.00"),
        (True, "170000.00"),
    ],
)
def test_rejected_application(
    client,
    available,
    price,
):
    request = create_request(client)
    request_id = request["id"]

    reach_assessment(client, request_id)

    transition(
        client,
        request_id,
        "checkAvailability",
        "manager",
        "on_assessment",
        {"tour_available": available},
    )

    transition(
        client,
        request_id,
        "calculatePrice",
        "accountant",
        "on_assessment",
        {"total_price": price},
    )

    transition(
        client,
        request_id,
        "processAssessment",
        "system",
        "rejected",
    )


@pytest.mark.parametrize(
    "action, role, expected_status",
    [
        (
            "cancelApplication",
            "client",
            "cancelled",
        ),
        (
            "expirePayment",
            "system",
            "expired",
        ),
    ],
)
def test_payment_alternative_outcomes(
    client,
    action,
    role,
    expected_status,
):
    request_id = reach_payment(client)

    transition(
        client,
        request_id,
        action,
        role,
        expected_status,
    )


def test_request_not_found(client):
    response = client.get(
        f"{BASE_URL}/{uuid4()}"
    )

    assert_error(response, 404, "not_found")