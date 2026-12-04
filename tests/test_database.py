import csv
import shutil
import sqlite3
from contextlib import closing

import pytest

from support_tool.config import DATA_DIR
from support_tool.database import connect, initialize_database


def test_repeated_initialization_and_storage_types(tmp_path, monkeypatch):
    db_path = tmp_path / "demo copy.sqlite3"
    monkeypatch.chdir(tmp_path)
    assert initialize_database(db_path) == initialize_database(db_path) == (1_000, 150)

    with closing(connect(db_path)) as connection:
        assert connection.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 1_000
        assert connection.execute("SELECT COUNT(*) FROM tickets").fetchone()[0] == 150
        order = connection.execute("SELECT * FROM orders WHERE order_id = ?", ("DB10233",)).fetchone()
        assert (order["courier"], order["awb"], order["shipped_at"]) == (None, None, None)
        assert (order["total"], order["pincode"], order["customer_phone"]) == (747, "560034", "9876500011")
        phone = connection.execute("SELECT customer_phone FROM orders WHERE order_id = ?", ("DB10301",)).fetchone()[0]
        assert phone == "0000000001"


def test_failed_reload_keeps_previous_snapshot(tmp_path):
    db_path = tmp_path / "support.sqlite3"
    initialize_database(db_path)
    with closing(connect(db_path)) as connection, connection:
        connection.execute("UPDATE tickets SET status = 'closed' WHERE ticket_id = 'T501'")

    shutil.copyfile(DATA_DIR / "orders.csv", tmp_path / "orders.csv")
    shutil.copyfile(DATA_DIR / "tickets.csv", tmp_path / "tickets.csv")
    with (tmp_path / "tickets.csv").open("a", encoding="utf-8", newline="") as stream:
        csv.writer(stream).writerow(["T501", "9876500011", "2026-11-26T11:00:00", "email", "Duplicate", "open"])
    with pytest.raises(sqlite3.IntegrityError):
        initialize_database(db_path, tmp_path)

    with closing(connect(db_path)) as connection:
        assert connection.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 1_000
        assert connection.execute("SELECT COUNT(*) FROM tickets").fetchone()[0] == 150
        status = connection.execute("SELECT status FROM tickets WHERE ticket_id = 'T501'").fetchone()[0]
        assert status == "closed"


def test_connect_does_not_create_an_uninitialized_database(tmp_path):
    db_path = tmp_path / "missing.sqlite3"
    with pytest.raises(sqlite3.OperationalError):
        connect(db_path)
    assert not db_path.exists()
