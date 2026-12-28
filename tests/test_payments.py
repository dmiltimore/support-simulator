from fastapi.testclient import TestClient

from app.main import TEST_API_KEY, app

client = TestClient(app)

GOOD_HEADERS = {"Authorization": f"Bearer {TEST_API_KEY}"}
PAYMENT = {"amount": 2500, "currency": "USD", "reference": "order-1042"}


def test_health_needs_no_key() -> None:
    response = client.get("/health")

    assert response.status_code == 200


def test_good_key_creates_payment() -> None:
    response = client.post("/v1/payments", json=PAYMENT, headers=GOOD_HEADERS)

    assert response.status_code == 201
    body = response.json()
    assert body["id"].startswith("pay_")
    assert body["amount"] == 2500
    assert body["currency"] == "USD"
    assert body["reference"] == "order-1042"
    assert body["status"] == "succeeded"


def test_wrong_key_returns_401() -> None:
    headers = {"Authorization": "Bearer wrong_key"}
    response = client.post("/v1/payments", json=PAYMENT, headers=headers)

    assert response.status_code == 401


def test_missing_key_returns_401() -> None:
    response = client.post("/v1/payments", json=PAYMENT)

    assert response.status_code == 401


def test_missing_amount_returns_422() -> None:
    body = {"currency": "USD", "reference": "order-1042"}
    response = client.post("/v1/payments", json=body, headers=GOOD_HEADERS)

    assert response.status_code == 422
