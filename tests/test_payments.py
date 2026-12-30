from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from app import database
from app.keys import hash_key
from app.main import app

client = TestClient(app)

PAYMENT = {"amount": 2500, "currency": "USD", "reference": "order-1042"}


def add_key(key: str, scope: str, days_left: int) -> None:
    expires_at = datetime.now(timezone.utc) + timedelta(days=days_left)
    connection = database.connect()
    connection.execute(
        "INSERT INTO api_keys (id, merchant_id, key_prefix, key_hash, scope, expires_at) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (f"id_{key}", "mer_1", key[:8], hash_key(key), scope, expires_at.isoformat()),
    )
    connection.commit()
    connection.close()


@pytest.fixture(autouse=True)
def test_database(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    """Give every test its own small database instead of payments.db."""
    monkeypatch.setattr(database, "DATABASE_PATH", str(tmp_path / "test.db"))
    database.create_tables()

    connection = database.connect()
    connection.execute("INSERT INTO merchants (id, name) VALUES ('mer_1', 'Test Shop')")
    connection.commit()
    connection.close()

    add_key("full_key", "full", days_left=30)
    add_key("read_only_key", "read_only", days_left=30)
    add_key("expired_key", "full", days_left=-1)


def auth(key: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {key}"}


def test_health_needs_no_key() -> None:
    response = client.get("/health")

    assert response.status_code == 200


def test_full_key_creates_payment() -> None:
    response = client.post("/v1/payments", json=PAYMENT, headers=auth("full_key"))

    assert response.status_code == 201
    body = response.json()
    assert body["id"].startswith("pay_")
    assert body["amount"] == 2500
    assert body["currency"] == "USD"
    assert body["reference"] == "order-1042"
    assert body["status"] == "succeeded"


def test_read_only_key_cannot_create_payment() -> None:
    response = client.post("/v1/payments", json=PAYMENT, headers=auth("read_only_key"))

    assert response.status_code == 403


def test_wrong_key_returns_401() -> None:
    response = client.post("/v1/payments", json=PAYMENT, headers=auth("wrong_key"))

    assert response.status_code == 401


def test_expired_key_returns_401() -> None:
    response = client.post("/v1/payments", json=PAYMENT, headers=auth("expired_key"))

    assert response.status_code == 401


def test_missing_key_returns_401() -> None:
    response = client.post("/v1/payments", json=PAYMENT)

    assert response.status_code == 401


def test_missing_amount_returns_422() -> None:
    body = {"currency": "USD", "reference": "order-1042"}
    response = client.post("/v1/payments", json=body, headers=auth("full_key"))

    assert response.status_code == 422


def test_payment_is_saved() -> None:
    body = client.post("/v1/payments", json=PAYMENT, headers=auth("full_key")).json()

    connection = database.connect()
    row = connection.execute("SELECT * FROM payments WHERE id = ?", (body["id"],)).fetchone()
    connection.close()

    assert row["merchant_id"] == "mer_1"
    assert row["amount"] == 2500
    assert row["created_at"] == body["created_at"]
