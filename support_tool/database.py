"""Initialize an SQLite snapshot explicitly from the demo CSVs."""

import argparse
import csv
import sqlite3
from contextlib import closing
from datetime import datetime
from pathlib import Path

from .config import DATABASE_PATH, DATA_DIR, ORDER_COLUMNS, TICKET_COLUMNS, as_ist_wall_time


SCHEMA = """
CREATE TABLE IF NOT EXISTS orders (
    order_id TEXT PRIMARY KEY NOT NULL CHECK (order_id <> '' AND order_id = upper(order_id)),
    customer_phone TEXT NOT NULL CHECK (length(customer_phone) = 10 AND customer_phone NOT GLOB '*[^0-9]*'),
    customer_name TEXT NOT NULL CHECK (customer_name <> ''),
    created_at TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('packed', 'shipped', 'delivered', 'returned')),
    courier TEXT,
    awb TEXT CHECK (awb IS NULL OR (awb <> '' AND awb = upper(awb))),
    pincode TEXT NOT NULL CHECK (length(pincode) = 6 AND pincode NOT GLOB '*[^0-9]*'),
    items TEXT NOT NULL CHECK (items <> ''),
    total INTEGER NOT NULL CHECK (typeof(total) = 'integer' AND total >= 0),
    shipped_at TEXT CHECK (shipped_at IS NULL OR (status <> 'packed' AND shipped_at > created_at))
);

CREATE TABLE IF NOT EXISTS tickets (
    ticket_id TEXT PRIMARY KEY NOT NULL CHECK (ticket_id <> ''),
    customer_phone TEXT NOT NULL CHECK (length(customer_phone) = 10 AND customer_phone NOT GLOB '*[^0-9]*'),
    created_at TEXT NOT NULL,
    channel TEXT NOT NULL CHECK (channel IN ('email', 'whatsapp')),
    message TEXT NOT NULL CHECK (message <> ''),
    status TEXT NOT NULL CHECK (status IN ('open', 'closed'))
);

CREATE UNIQUE INDEX IF NOT EXISTS orders_awb_idx ON orders (awb) WHERE awb IS NOT NULL;
CREATE INDEX IF NOT EXISTS orders_customer_created_idx ON orders (customer_phone, created_at DESC, order_id DESC);
CREATE INDEX IF NOT EXISTS orders_status_shipped_idx ON orders (status, shipped_at, order_id);
CREATE INDEX IF NOT EXISTS tickets_status_customer_idx ON tickets (status, customer_phone);
"""

_INSERT_ORDER = """
INSERT INTO orders (order_id, customer_phone, customer_name, created_at, status, courier, awb, pincode, items, total, shipped_at)
VALUES (:order_id, :customer_phone, :customer_name, :created_at, :status, :courier, :awb, :pincode, :items, :total, :shipped_at)
"""
_INSERT_TICKET = """
INSERT INTO tickets (ticket_id, customer_phone, created_at, channel, message, status)
VALUES (:ticket_id, :customer_phone, :created_at, :channel, :message, :status)
"""


def _timestamp(value: str) -> str:
    parsed = as_ist_wall_time(datetime.fromisoformat(value))
    if parsed.microsecond or "T" not in value:
        raise ValueError(f"Expected an ISO date and time to seconds, got {value!r}")
    return parsed.isoformat(timespec="seconds")


def _read_csv(path: Path, columns: tuple[str, ...]) -> list[dict]:
    with path.open(encoding="utf-8", newline="") as stream:
        reader = csv.DictReader(stream)
        if reader.fieldnames != list(columns):
            raise ValueError(f"{path.name}: unexpected CSV columns")
        rows = []
        for row in reader:
            if None in row or None in row.values():
                raise ValueError(f"{path.name} line {reader.line_num}: incorrect number of fields")
            row["created_at"] = _timestamp(row["created_at"])
            rows.append(row)
    return rows


def initialize_database(db_path: Path = DATABASE_PATH, data_dir: Path = DATA_DIR) -> tuple[int, int]:
    """Replace the demo snapshot in one transaction and return the imported counts."""
    orders = _read_csv(data_dir / "orders.csv", ORDER_COLUMNS)
    tickets = _read_csv(data_dir / "tickets.csv", TICKET_COLUMNS)
    for order in orders:
        order["order_id"] = order["order_id"].strip().upper()
        order["courier"] = order["courier"].strip() or None
        order["awb"] = order["awb"].strip().upper() or None
        order["shipped_at"] = _timestamp(order["shipped_at"]) if order["shipped_at"] else None
        order["total"] = int(order["total"])

    db_path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(db_path)) as connection, connection:
        # Include schema changes and both tables in the same transaction.
        connection.executescript("BEGIN IMMEDIATE;\n" + SCHEMA)
        connection.execute("DELETE FROM tickets")
        connection.execute("DELETE FROM orders")
        connection.executemany(_INSERT_ORDER, orders)
        connection.executemany(_INSERT_TICKET, tickets)
    return len(orders), len(tickets)


def connect(db_path: Path = DATABASE_PATH) -> sqlite3.Connection:
    """Open an existing support database with named columns."""
    connection = sqlite3.connect(db_path.resolve().as_uri() + "?mode=rw", uri=True)
    connection.row_factory = sqlite3.Row
    return connection


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--database", type=Path, default=DATABASE_PATH)
    parser.add_argument("--data-dir", type=Path, default=DATA_DIR)
    options = parser.parse_args()
    try:
        orders, tickets = initialize_database(options.database, options.data_dir)
    except (OSError, ValueError, sqlite3.Error) as exc:
        parser.exit(1, f"Database initialization failed: {exc}\n")
    print(f"Initialized {options.database.resolve()} with {orders:,} orders and {tickets:,} tickets")


if __name__ == "__main__":
    main()
