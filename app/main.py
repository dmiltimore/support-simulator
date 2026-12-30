import secrets
import sqlite3
from datetime import datetime, timezone

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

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
    
    return {
        "id": f"pay_{secrets.token_hex(8)}",
        "amount": payment.amount,
        "currency": payment.currency,
        "reference": payment.reference,
        "status": "succeeded",
    }