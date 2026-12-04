from contextlib import closing

import pytest

from support_tool.database import connect, initialize_database
from support_tool.search import normalize_phone, search_by_awb, search_by_order_id, search_by_phone


@pytest.fixture
def connection(tmp_path):
    db_path = tmp_path / "support.sqlite3"
    initialize_database(db_path)
    with closing(connect(db_path)) as connection:
        yield connection


@pytest.mark.parametrize("value", [
    "9876500011", " +91 98765-00011 ", "09876500011", "0 98765 00011", "91 98765 00011",
])
def test_normalize_indian_phone(value):
    assert normalize_phone(value) == "9876500011"


@pytest.mark.parametrize("value", [
    "", " ", None, "+1 9876500011", "98765", "Asha 9876500011", "98765.00011", "1234567890123",
])
def test_reject_invalid_phones(value):
    assert normalize_phone(value) is None


@pytest.mark.parametrize(("search", "query"), [
    (search_by_phone, " +91 98765-00011 "),
    (search_by_order_id, " db10231 "),
    (search_by_awb, " dl883201 "),
])
def test_lookup_returns_entire_customer_history_newest_first(connection, search, query):
    assert [row["order_id"] for row in search(connection, query)] == ["DB10233", "DB10231"]


def test_search_uses_order_id_to_break_creation_time_ties(connection):
    connection.execute("UPDATE orders SET created_at = '2026-11-25T09:05:00' WHERE order_id = 'DB10231'")
    assert [row["order_id"] for row in search_by_phone(connection, "9876500011")] == ["DB10233", "DB10231"]


def test_missing_blank_and_invalid_searches(connection):
    for search in (search_by_phone, search_by_order_id, search_by_awb):
        for query in (" ", None, "not a match", "9999999999"):
            assert search(connection, query) == []


def test_parameters_keep_quotes_literal(connection):
    connection.execute("UPDATE orders SET awb = ? WHERE order_id = ?", ("TRACK'O", "DB10231"))
    assert [row["order_id"] for row in search_by_awb(connection, "track'o")] == ["DB10233", "DB10231"]
    assert search_by_awb(connection, "track'") == []
    assert search_by_order_id(connection, "DB10231'") == []
