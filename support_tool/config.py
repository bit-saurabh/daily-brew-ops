"""Paths, demo clock, and shared CSV fields."""

from datetime import datetime, timedelta, timezone
from pathlib import Path


DATA_DIR = Path(__file__).resolve().parent / "data"
DATABASE_PATH = DATA_DIR / "support.sqlite3"
IST = timezone(timedelta(hours=5, minutes=30), "IST")
DEMO_AS_OF = datetime(2026, 12, 4, 12, tzinfo=IST)
SHIPMENT_DELAY_THRESHOLD = timedelta(days=7)

ORDER_COLUMNS = (
    "order_id", "customer_phone", "customer_name", "created_at", "status",
    "courier", "awb", "pincode", "items", "total", "shipped_at",
)
TICKET_COLUMNS = ("ticket_id", "customer_phone", "created_at", "channel", "message", "status")


def as_ist_wall_time(timestamp: datetime) -> datetime:
    """Return offset-free IST, the convention used for CSV and SQLite timestamps."""
    if timestamp.utcoffset() is None:
        return timestamp
    return timestamp.astimezone(IST).replace(tzinfo=None)
