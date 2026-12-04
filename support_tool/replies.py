"""Suggest editable support text for open tickets and their latest orders."""

import sqlite3
from datetime import datetime

from .config import ORDER_COLUMNS
from .flags import is_delayed_shipment


OPEN_TICKET_ORDERS_SQL = """
SELECT t.ticket_id, t.customer_phone AS ticket_phone, t.created_at AS ticket_created_at,
       t.channel, t.message, t.status AS ticket_status, o.*
FROM tickets AS t
LEFT JOIN orders AS o ON o.order_id = (
    SELECT order_id FROM orders WHERE customer_phone = t.customer_phone
    ORDER BY created_at DESC, order_id DESC LIMIT 1
)
WHERE t.status = 'open'
ORDER BY t.created_at DESC, t.ticket_id DESC
"""


def suggest_reply(order: dict | sqlite3.Row | None, *, as_of: datetime) -> str:
    if order is None:
        return "Could you share your order ID or the phone number used at checkout so we can look up your order?"

    label = f"Order {order['order_id']}"
    status = order["status"]
    if status == "packed":
        return f"{label} is packed and awaiting dispatch. Tracking details will be available after dispatch."

    tracking = ""
    if order["courier"]:
        tracking += f" The courier is {order['courier']}."
    if order["awb"]:
        tracking += f" The tracking number is {order['awb']}."

    if status == "shipped":
        if is_delayed_shipment(order, as_of=as_of):
            return f"{label} is still marked shipped and is taking longer than expected.{tracking} We can check its progress."
        if order["shipped_at"] is None:
            tracking += " The shipment date is unavailable."
        return f"{label} has shipped.{tracking} We can help check its progress."
    if status == "delivered":
        return f"{label} is marked delivered.{tracking} If it hasn't arrived, please let us know so we can investigate."
    if status == "returned":
        return f"{label} is marked returned.{tracking} We can review what happened and explain the available next steps."
    raise ValueError(f"Unknown order status: {status!r}")


def open_tickets_with_replies(connection: sqlite3.Connection, *, as_of: datetime) -> list[dict]:
    tickets = []
    for row in connection.execute(OPEN_TICKET_ORDERS_SQL):
        order = None if row["order_id"] is None else {column: row[column] for column in ORDER_COLUMNS}
        tickets.append({
            "ticket_id": row["ticket_id"],
            "customer_phone": row["ticket_phone"],
            "created_at": row["ticket_created_at"],
            "channel": row["channel"],
            "message": row["message"],
            "status": row["ticket_status"],
            "latest_order": order,
            "suggested_reply": suggest_reply(order, as_of=as_of),
        })
    return tickets
