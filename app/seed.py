import random
import secrets
import sqlite3
from datetime import datetime, timedelta, timezone

from app.database import DATABASE_PATH, create_tables
from app.keys import hash_key

MERCHANTS = [
    ("mer_1", "Maple Outfitters"),
    ("mer_2", "Harbor Coffee"),
    ("mer_3", "Barn Owl Vintage"),
]
CURRENCIES = ["USD", "CAD", "EUR"]
PAYMENT_COUNT = 500_000


def clear_tables(connection: sqlite3.Connection) -> None:
    connection.execute("DELETE FROM payments")
    connection.execute("DELETE FROM api_keys")
    connection.execute("DELETE FROM merchants")


def add_merchants(connection: sqlite3.Connection) -> None:
    connection.executemany("INSERT INTO merchants (id, name) VALUES (?, ?)", MERCHANTS)


def add_key(connection: sqlite3.Connection, merchant_id: str, scope: str) -> None:
    key = f"sk_{secrets.token_hex(16)}"
    expires_at = datetime.now(timezone.utc) + timedelta(days=365)
    connection.execute(
        "INSERT INTO api_keys (id, merchant_id, key_prefix, key_hash, scope, expires_at) "
        "VALUES (?, ?, ?, ?, ?, ?)",
        (
            f"key_{secrets.token_hex(8)}",
            merchant_id,
            key[:8],
            hash_key(key),
            scope,
            expires_at.isoformat(),
        ),
    )
    print(merchant_id, scope, key)


def add_payments(connection: sqlite3.Connection) -> None:
    now = datetime.now(timezone.utc)
    rows = []
    for number in range(PAYMENT_COUNT):
        merchant_id, name = random.choice(MERCHANTS)
        created_at = now - timedelta(seconds=random.randint(0, 31_536_000))
        rows.append(
            (
                f"pay_{secrets.token_hex(8)}",
                merchant_id,
                random.randint(100, 50_000),
                random.choice(CURRENCIES),
                "succeeded",
                f"order-{number}",
                created_at.isoformat(),
            )
        )
    connection.executemany(
        "INSERT INTO payments "
        "(id, merchant_id, amount, currency, status, reference, created_at) "
        "VALUES (?, ?, ?, ?, ?, ?, ?)",
        rows,
    )


def seed() -> None:
    create_tables()
    connection = sqlite3.connect(DATABASE_PATH)
    clear_tables(connection)
    add_merchants(connection)
    for merchant_id, name in MERCHANTS:
        add_key(connection, merchant_id, "full")
        add_key(connection, merchant_id, "read_only")
    add_payments(connection)
    connection.commit()
    connection.close()


if __name__ == "__main__":
    seed()