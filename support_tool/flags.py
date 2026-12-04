"""Operational flags for dated shipments and open support tickets."""

import sqlite3
from datetime import datetime

from .config import SHIPMENT_DELAY_THRESHOLD, as_ist_wall_time


DELAYED_SHIPMENTS_SQL = """
SELECT * FROM orders
WHERE status = 'shipped' AND shipped_at < ?
ORDER BY shipped_at, order_id
"""
UNKNOWN_SHIPMENTS_SQL = """
SELECT * FROM orders
WHERE status = 'shipped' AND shipped_at IS NULL
ORDER BY order_id
"""
MULTIPLE_OPEN_TICKETS_SQL = """
SELECT customer_phone, COUNT(*) AS open_ticket_count
FROM tickets
WHERE status = 'open'
GROUP BY customer_phone
HAVING COUNT(*) > 1
ORDER BY customer_phone
"""


def shipment_cutoff(as_of: datetime) -> str:
    """Return the cutoff in the same sortable IST format as stored shipment dates."""
    return (as_ist_wall_time(as_of) - SHIPMENT_DELAY_THRESHOLD).isoformat()


def is_delayed_shipment(order: dict | sqlite3.Row, *, as_of: datetime) -> bool:
    shipped_at = order["shipped_at"]
    return order["status"] == "shipped" and shipped_at is not None and shipped_at < shipment_cutoff(as_of)


def delayed_shipments(connection: sqlite3.Connection, *, as_of: datetime) -> list[sqlite3.Row]:
    return connection.execute(DELAYED_SHIPMENTS_SQL, (shipment_cutoff(as_of),)).fetchall()


def unknown_shipment_ages(connection: sqlite3.Connection) -> list[sqlite3.Row]:
    return connection.execute(UNKNOWN_SHIPMENTS_SQL).fetchall()


def multiple_open_tickets(connection: sqlite3.Connection) -> list[sqlite3.Row]:
    return connection.execute(MULTIPLE_OPEN_TICKETS_SQL).fetchall()
