import secrets

from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

app = FastAPI()
TEST_API_KEY = "test_key_123"


class PaymentCreate(BaseModel):
    amount: int
    currency: str
    reference: str


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}

@app.post("/v1/payments", status_code=201)
def create_payment(
    payment: PaymentCreate,
    authorization: str | None = Header(default=None),
) -> dict[str, str | int]:

    if authorization != f"Bearer {TEST_API_KEY}":
        raise HTTPException(status_code=401, detail="Invalid API key")
    
    return {
        "id": f"pay_{secrets.token_hex(8)}",
        "amount": payment.amount,
        "currency": payment.currency,
        "reference": payment.reference,
        "status": "succeeded",
    }