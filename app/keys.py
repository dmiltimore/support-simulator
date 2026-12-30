import hashlib
import sqlite3

from app.database import connect


def hash_key(key: str) -> str:
    return hashlib.sha256(key.encode()).hexdigest()


def find_key(key: str) -> sqlite3.Row | None:
    connection = connect()
    row = connection.execute(
        "SELECT merchant_id, scope, expires_at FROM api_keys WHERE key_hash = ?",
        (hash_key(key),),
    ).fetchone()
    connection.close()
    return row