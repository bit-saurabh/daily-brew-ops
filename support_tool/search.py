"""Look up a customer and return their order history newest first."""

import re
import sqlite3


PHONE_SEARCH_SQL = """
SELECT * FROM orders WHERE customer_phone = ?
ORDER BY created_at DESC, order_id DESC
"""
ORDER_ID_SEARCH_SQL = """
SELECT * FROM orders
WHERE customer_phone = (SELECT customer_phone FROM orders WHERE order_id = ?)
ORDER BY created_at DESC, order_id DESC
"""
AWB_SEARCH_SQL = """
SELECT * FROM orders
WHERE customer_phone = (SELECT customer_phone FROM orders WHERE awb = ?)
ORDER BY created_at DESC, order_id DESC
"""


def normalize_phone(value: str | None) -> str | None:
    """Accept local or Indian country-code formats and reject unrelated text."""
    text = (value or "").strip()
    if not re.fullmatch(r"\+?[0-9][0-9 -]*", text):
        return None

    digits = text.replace(" ", "").replace("-", "")
    if digits.startswith("+"):
        if not digits.startswith("+91"):
            return None
        digits = digits[3:]
    elif len(digits) == 12 and digits.startswith("91"):
        digits = digits[2:]
    elif len(digits) == 11 and digits.startswith("0"):
        digits = digits[1:]
    return digits if len(digits) == 10 else None


def search_by_phone(connection: sqlite3.Connection, value: str | None) -> list[sqlite3.Row]:
    phone = normalize_phone(value)
    return connection.execute(PHONE_SEARCH_SQL, (phone,)).fetchall() if phone else []


def search_by_order_id(connection: sqlite3.Connection, value: str | None) -> list[sqlite3.Row]:
    order_id = (value or "").strip().upper()
    return connection.execute(ORDER_ID_SEARCH_SQL, (order_id,)).fetchall() if order_id else []


def search_by_awb(connection: sqlite3.Connection, value: str | None) -> list[sqlite3.Row]:
    awb = (value or "").strip().upper()
    return connection.execute(AWB_SEARCH_SQL, (awb,)).fetchall() if awb else []
