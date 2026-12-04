from contextlib import closing

import pytest

from support_tool.config import DEMO_AS_OF
from support_tool.database import connect, initialize_database
from support_tool.replies import open_tickets_with_replies, suggest_reply


@pytest.mark.parametrize(("status", "shipped_at", "expected"), [
    ("packed", None, "is packed and awaiting dispatch"),
    ("shipped", "2026-12-01T12:00:00", "has shipped"),
    ("shipped", "2026-11-25T12:00:00", "is taking longer than expected"),
    ("shipped", None, "The shipment date is unavailable"),
    ("delivered", "2026-11-25T12:00:00", "is marked delivered"),
    ("returned", "2026-11-25T12:00:00", "is marked returned"),
])
def test_suggested_reply_templates(status, shipped_at, expected):
    order = {"order_id": "DB42", "status": status, "shipped_at": shipped_at, "courier": "DTDC", "awb": "DEMO42"}
    reply = suggest_reply(order, as_of=DEMO_AS_OF)
    assert "DB42" in reply and expected in reply
    if status != "packed":
        assert "DTDC" in reply and "DEMO42" in reply
    assert not any(fragment in reply for fragment in ("https://", "refund will", "will arrive"))


@pytest.mark.parametrize("awb", [None, "DEMO42"])
def test_missing_courier_uses_only_known_tracking_details(awb):
    order = {"order_id": "DB42", "status": "shipped", "shipped_at": None, "courier": None, "awb": awb}
    reply = suggest_reply(order, as_of=DEMO_AS_OF)
    assert "courier" not in reply and "None" not in reply
    assert ("tracking number" in reply) == (awb is not None)


def test_latest_order_and_reply_for_each_open_ticket(tmp_path):
    db_path = tmp_path / "support.sqlite3"
    initialize_database(db_path)
    with closing(connect(db_path)) as connection:
        expected = connection.execute("SELECT ticket_id FROM tickets WHERE status = 'open'").fetchall()
        tickets = {ticket["ticket_id"]: ticket for ticket in open_tickets_with_replies(connection, as_of=DEMO_AS_OF)}
        assert set(tickets) == {row["ticket_id"] for row in expected}
        assert tickets["T501"]["latest_order"]["order_id"] == "DB10233"
        assert "DB10233 is packed" in tickets["T501"]["suggested_reply"]
        assert tickets["T502"]["latest_order"]["order_id"] == "DB10234"
        assert "DB10234 is marked returned" in tickets["T502"]["suggested_reply"]
        assert "refund" not in tickets["T502"]["suggested_reply"]

        without_order = [ticket for ticket in tickets.values() if ticket["latest_order"] is None]
        assert len(without_order) == 3
        assert all("share your order ID" in ticket["suggested_reply"] for ticket in without_order)

        connection.execute("UPDATE orders SET created_at = '2026-11-25T09:05:00' WHERE order_id = 'DB10231'")
        asha_ticket = next(ticket for ticket in open_tickets_with_replies(connection, as_of=DEMO_AS_OF)
                           if ticket["ticket_id"] == "T501")
        assert asha_ticket["latest_order"]["order_id"] == "DB10233"
