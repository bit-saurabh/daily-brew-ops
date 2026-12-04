"""Generate repeatable CSV fixtures for the Daily Brew support demo."""

import argparse
import csv
import random
from collections.abc import Iterable
from datetime import datetime, timedelta
from pathlib import Path

from .config import (
    DATA_DIR, DEMO_AS_OF, ORDER_COLUMNS, SHIPMENT_DELAY_THRESHOLD, TICKET_COLUMNS, as_ist_wall_time,
)


SEED = 20261204
ORDER_COUNT = 1_000
TICKET_COUNT = 150
CUSTOMER_COUNT = 220
DELAYED_COUNT = 18

PRODUCTS = {"Cold Brew 6-pack": 540, "Beans 250g": 399, "Instant Coffee": 249}
COURIERS = ("Delhivery", "BlueDart", "DTDC", "Ecom Express")
PIN_CODES = ("560034", "400050", "110017", "500081", "600028", "411004", "700029", "302017")
MESSAGES = (
    "Could you share an update on my order?",
    "Where can I find the tracking number?",
    "Can someone check my delivery status?",
    "Please help me find my order details.",
)

ORIGINAL_ORDERS = (
    ("DB10231", "9876500011", "Asha R", "2026-11-20T10:12:00", "shipped",
     "Delhivery", "DL883201", "560034", "Cold Brew 6-pack x1", 540, ""),
    ("DB10232", "9876500022", "Rohit K", "2026-11-21T14:40:00", "delivered",
     "BlueDart", "BD772110", "400050", "Beans 250g x2", 798, ""),
    ("DB10233", "9876500011", "Asha R", "2026-11-25T09:05:00", "packed",
     "", "", "560034", "Instant Coffee x3", 747, ""),
    ("DB10234", "9876500033", "Meera S", "2026-11-18T18:22:00", "returned",
     "Delhivery", "DL883355", "110017", "Cold Brew 6-pack x1", 540, ""),
)
ORIGINAL_TICKETS = (
    ("T501", "9876500011", "2026-11-26T11:00:00", "whatsapp", "where is my order??", "open"),
    ("T502", "9876500033", "2026-11-26T12:30:00", "email", "I never got my coffee, refund please", "open"),
)


def _demo_phone(customer: int) -> str:
    # The zero-prefixed range is fictional and preserves leading zeros in storage.
    return f"{customer:010d}"


def _make_orders(rng: random.Random, reference: datetime) -> list[tuple]:
    customers = (
        number - DELAYED_COUNT if DELAYED_COUNT < number <= DELAYED_COUNT + 3
        else (number - 1) % CUSTOMER_COUNT + 1
        for number in range(1, ORDER_COUNT - len(ORIGINAL_ORDERS) + 1)
    )
    return [*ORIGINAL_ORDERS, *make_synthetic_orders(rng, reference, customers)]


def make_synthetic_orders(
    rng: random.Random, reference: datetime, customers: Iterable[int]
) -> Iterable[tuple]:
    """Generate one order per supplied fictional customer ID."""
    delay_minutes = int(SHIPMENT_DELAY_THRESHOLD.total_seconds() // 60)
    for number, customer in enumerate(customers, start=1):
        shipped = None
        if number <= DELAYED_COUNT:
            status = "shipped"
            shipped = reference - SHIPMENT_DELAY_THRESHOLD - timedelta(
                days=rng.randint(1, 11), minutes=rng.randrange(1440)
            )
        elif number <= DELAYED_COUNT + 3:
            # These slots give the demo's first three customers newer packed orders.
            status = "packed"
            created = reference - timedelta(hours=4 + number - DELAYED_COUNT)
        else:
            status = rng.choices(("packed", "shipped", "delivered", "returned"), (15, 20, 58, 7))[0]
            if status == "packed":
                created = reference - timedelta(minutes=rng.randint(1440, 4320))
            elif status == "shipped":
                shipped = reference - timedelta(minutes=rng.randint(1440, delay_minutes))
            else:
                shipped = reference - timedelta(days=rng.randint(12, 120), minutes=rng.randrange(1440))

        if shipped is None:
            courier, awb, shipped_at = "", "", ""
        else:
            created = shipped - timedelta(minutes=rng.randint(360, 2880))
            courier = rng.choice(COURIERS)
            awb = f"DEMO{number:06d}"
            shipped_at = shipped.isoformat()

        product, price = rng.choice(tuple(PRODUCTS.items()))
        quantity = rng.randint(1, 3)
        yield (
            f"DB{10300 + number}", _demo_phone(customer), f"Demo Customer {customer:03d}",
            created.isoformat(), status, courier, awb, PIN_CODES[(customer - 1) % len(PIN_CODES)],
            f"{product} x{quantity}", price * quantity, shipped_at,
        )


def _make_tickets(rng: random.Random, orders: list[tuple], reference: datetime) -> list[tuple]:
    recent = reference - timedelta(days=14)
    latest_order_time = {}
    for order in orders:
        phone, created = order[1], datetime.fromisoformat(order[3])
        latest_order_time[phone] = max(latest_order_time.get(phone, created), created)

    cases = [
        (1, "open"), (1, "open"), (1, "closed"),
        (2, "open"), (2, "open"), (2, "open"), (2, "closed"),
        (3, "open"), (3, "closed"),
        *((number, "open") for number in range(CUSTOMER_COUNT + 1, CUSTOMER_COUNT + 4)),
    ]
    for _ in range(TICKET_COUNT - len(ORIGINAL_TICKETS) - len(cases)):
        cases.append((rng.randint(4, CUSTOMER_COUNT), rng.choices(("open", "closed"), (35, 65))[0]))

    tickets = list(ORIGINAL_TICKETS)
    for number, (customer, status) in enumerate(cases, start=503):
        phone = _demo_phone(customer)
        order_time = latest_order_time.get(phone)
        earliest = max(order_time, recent) if order_time is not None else recent
        seconds = int((reference - earliest).total_seconds())
        created = earliest + timedelta(seconds=rng.randint(1, seconds))
        message = rng.choice(MESSAGES) if order_time else "Could you help me locate my order?"
        tickets.append((f"T{number}", phone, created.isoformat(), rng.choice(("email", "whatsapp")), message, status))
    return tickets


def _write_csv(path: Path, columns: tuple[str, ...], rows: Iterable[tuple]) -> None:
    with path.open("w", encoding="utf-8", newline="") as stream:
        writer = csv.writer(stream, lineterminator="\n")
        writer.writerow(columns)
        writer.writerows(rows)


def generate_data(
    output_dir: Path = DATA_DIR, *, seed: int = SEED, as_of: datetime = DEMO_AS_OF
) -> tuple[int, int]:
    """Write the order and ticket CSVs and return their row counts."""
    rng = random.Random(seed)
    reference = as_ist_wall_time(as_of).replace(microsecond=0)
    orders = _make_orders(rng, reference)
    tickets = _make_tickets(rng, orders, reference)
    output_dir.mkdir(parents=True, exist_ok=True)
    _write_csv(output_dir / "orders.csv", ORDER_COLUMNS, orders)
    _write_csv(output_dir / "tickets.csv", TICKET_COLUMNS, tickets)
    return len(orders), len(tickets)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=DATA_DIR)
    parser.add_argument("--seed", type=int, default=SEED)
    options = parser.parse_args()
    orders, tickets = generate_data(options.output_dir, seed=options.seed)
    print(f"Wrote {orders:,} orders and {tickets:,} tickets to {options.output_dir.resolve()}")


if __name__ == "__main__":
    main()
