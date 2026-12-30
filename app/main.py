import secrets
import sqlite3
from datetime import datetime, timezone

from fastapi import FastAPI, Header, HTTPException, Query
from pydantic import BaseModel

from app.database import connect
from app.keys import find_key

app = FastAPI()


class PaymentCreate(BaseModel):
    amount: int
    currency: str
    reference: str


def check_key(authorization: str | None) -> sqlite3.Row:
    if authorization is None:
        raise HTTPException(status_code=401, detail="api_key_missing")

    key_row = find_key(authorization.removeprefix("Bearer "))
    if key_row is None:
        raise HTTPException(status_code=401, detail="api_key_invalid")

    expires_at = datetime.fromisoformat(key_row["expires_at"])
    if expires_at < datetime.now(timezone.utc):
        raise HTTPException(status_code=401, detail="api_key_expired")

    return key_row


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}

@app.post("/v1/payments", status_code=201)
def create_payment(
    payment: PaymentCreate,
    authorization: str | None = Header(default=None),
) -> dict[str, str | int]:

    key_row = check_key(authorization)
    if key_row["scope"] != "full":
        raise HTTPException(status_code=403, detail="insufficient_scope")

    payment_id = f"pay_{secrets.token_hex(8)}"
    created_at = datetime.now(timezone.utc).isoformat()

    connection = connect()
    connection.execute(
        "INSERT INTO payments "
        "(id, merchant_id, amount, currency, status, reference, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        (
            payment_id,
            key_row["merchant_id"],
            payment.amount,
            payment.currency,
            "succeeded",
            payment.reference,
            created_at,
        ),
    )
    connection.commit()
    connection.close()
    
    return {
        "id": payment_id,
        "amount": payment.amount,
        "currency": payment.currency,
        "reference": payment.reference,
        "status": "succeeded",
        "created_at": created_at,
    }

@app.get("/v1/payments/{payment_id}")
def get_payment(
    payment_id: str,
    authorization: str | None = Header(default=None),
) -> dict[str, str | int]:
    key_row = check_key(authorization)

    connection = connect()
    row = connection.execute(
        "SELECT id, amount, currency, reference, status, created_at "
        "FROM payments WHERE id = ? AND merchant_id = ?",
        (payment_id, key_row["merchant_id"]),
    ).fetchone()
    connection.close()

    if row is None:
        raise HTTPException(status_code=404, detail="payment_not_found")
    return dict(row)


@app.get("/v1/payments")
def list_payments(
    limit: int = Query(default=20, ge=1, le=100),
    authorization: str | None = Header(default=None),
) -> list[dict[str, str | int]]:
    key_row = check_key(authorization)

    connection = connect()
    rows = connection.execute(
        "SELECT id, amount, currency, reference, status, created_at "
        "FROM payments WHERE merchant_id = ? "
        "ORDER BY created_at DESC LIMIT ?",
        (key_row["merchant_id"], limit),
    ).fetchall()
    connection.close()

    return [dict(row) for row in rows]