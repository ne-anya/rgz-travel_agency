import pytest
from fastapi.testclient import TestClient

from app.database import engine
from app.main import app


@pytest.fixture(scope="session")
def client():
    if engine.url.database != "travel_test":
        pytest.fail(
            "Тесты должны запускаться на базе travel_test",
            pytrace=False,
        )

    with TestClient(app) as test_client:
        yield test_client