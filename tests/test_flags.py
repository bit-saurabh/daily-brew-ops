from contextlib import closing
from datetime import timedelta, timezone

import pytest

from support_tool.config import DEMO_AS_OF
from support_tool.database import connect, initialize_database
from support_tool.flags import delayed_shipments, is_delayed_shipment, multiple_open_tickets, unknown_shipment_ages
from support_tool.search import search_by_phone


@pytest.fixture
def connection(tmp_path):
    db_path = tmp_path / "support.sqlite3"
    initialize_database(db_path)
    with closing(connect(db_path)) as connection:
        yield connection


def test_delays_are_strictly_after_seven_days_and_only_for_shipped_orders(connection):
    connection.executemany("""
        INSERT INTO orders (order_id, customer_phone, customer_name, created_at, status, pincode, items, total, shipped_at)
        VALUES (?, '0000000300', 'Demo Customer 300', '2026-11-19T12:00:00', ?, '560034', 'Instant Coffee x1', 249, ?)
    """, [
        ("TEST-BEFORE", "shipped", "2026-11-27T11:59:59"),
        ("TEST-EXACT", "shipped", "2026-11-27T12:00:00"),
        ("TEST-AFTER", "shipped", "2026-11-27T12:00:01"),
        ("TEST-DELIVERED", "delivered", "2026-11-25T12:00:00"),
        ("TEST-RETURNED", "returned", "2026-11-25T12:00:00"),
        ("TEST-PACKED", "packed", None),
    ])
    test_orders = search_by_phone(connection, "0000000300")
    for as_of in (DEMO_AS_OF, DEMO_AS_OF.astimezone(timezone.utc), DEMO_AS_OF.replace(tzinfo=None)):
        assert {row["order_id"] for row in delayed_shipments(connection, as_of=as_of)
                if row["order_id"].startswith("TEST")} == {"TEST-BEFORE"}
        assert {row["order_id"] for row in test_orders if is_delayed_shipment(row, as_of=as_of)} == {"TEST-BEFORE"}

    a_fraction_later = DEMO_AS_OF + timedelta(microseconds=1)
    assert {row["order_id"] for row in delayed_shipments(connection, as_of=a_fraction_later)
            if row["order_id"].startswith("TEST")} == {"TEST-BEFORE", "TEST-EXACT"}


def test_unknown_shipment_age_is_separate_and_older_delays_are_included(connection):
    assert [row["order_id"] for row in unknown_shipment_ages(connection)] == ["DB10231"]
    delayed_ids = {row["order_id"] for row in delayed_shipments(connection, as_of=DEMO_AS_OF)}
    assert "DB10231" not in delayed_ids
    older_delayed = "DB10301"
    latest = search_by_phone(connection, "0000000001")[0]
    assert latest["status"] == "packed" and latest["order_id"] != older_delayed
    assert older_delayed in delayed_ids


def test_multiple_open_tickets_exclude_closed_and_require_more_than_one(connection):
    counts = {row["customer_phone"]: row["open_ticket_count"] for row in multiple_open_tickets(connection)}
    assert counts["0000000001"] == 2
    assert counts["0000000002"] == 3
    assert "0000000003" not in counts
    assert "9876500011" not in counts

    connection.execute("UPDATE tickets SET status = 'closed' WHERE ticket_id = 'T503'")
    assert "0000000001" not in {row["customer_phone"] for row in multiple_open_tickets(connection)}
