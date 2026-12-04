import csv
from collections import Counter
from datetime import datetime

import pytest

from support_tool.config import DATA_DIR, DEMO_AS_OF, SHIPMENT_DELAY_THRESHOLD, as_ist_wall_time
from support_tool.generate_data import generate_data


@pytest.fixture
def dataset(tmp_path):
    generate_data(tmp_path)
    orders_path = tmp_path / "orders.csv"
    tickets_path = tmp_path / "tickets.csv"
    with orders_path.open(encoding="utf-8", newline="") as orders_file:
        orders = list(csv.DictReader(orders_file))
    with tickets_path.open(encoding="utf-8", newline="") as tickets_file:
        tickets = list(csv.DictReader(tickets_file))
    return orders, tickets


def test_preserves_original_records(dataset):
    orders, tickets = dataset
    expected_orders = list(csv.reader([
        'DB10231,9876500011,Asha R,2026-11-20T10:12:00,shipped,Delhivery,DL883201,560034,"Cold Brew 6-pack x1",540,',
        'DB10232,9876500022,Rohit K,2026-11-21T14:40:00,delivered,BlueDart,BD772110,400050,"Beans 250g x2",798,',
        'DB10233,9876500011,Asha R,2026-11-25T09:05:00,packed,,,560034,"Instant Coffee x3",747,',
        'DB10234,9876500033,Meera S,2026-11-18T18:22:00,returned,Delhivery,DL883355,110017,"Cold Brew 6-pack x1",540,',
    ]))
    expected_tickets = list(csv.reader([
        'T501,9876500011,2026-11-26T11:00:00,whatsapp,"where is my order??",open',
        'T502,9876500033,2026-11-26T12:30:00,email,"I never got my coffee, refund please",open',
    ]))
    assert list(orders[0])[-1] == "shipped_at"
    assert [list(row.values()) for row in orders[:4]] == expected_orders
    assert [list(row.values()) for row in tickets[:2]] == expected_tickets
    original_phones = {row["customer_phone"] for row in orders[:4]}
    assert not original_phones.intersection(row["customer_phone"] for row in orders[4:] + tickets[2:])


def test_generation_is_reproducible_and_matches_checked_in_csvs(tmp_path):
    first, second = tmp_path / "first", tmp_path / "second"
    assert generate_data(first) == generate_data(second) == (1_000, 150)
    for name in ("orders.csv", "tickets.csv"):
        assert (first / name).read_bytes() == (second / name).read_bytes()
        assert (first / name).read_text(encoding="utf-8") == (DATA_DIR / name).read_text(encoding="utf-8")


def test_unique_identifiers_and_consistent_order_details(dataset):
    orders, tickets = dataset
    assert len({row["order_id"] for row in orders}) == len(orders) == 1_000
    assert len({row["ticket_id"] for row in tickets}) == len(tickets) == 150
    awbs = [row["awb"] for row in orders if row["awb"]]
    assert len(set(awbs)) == len(awbs)

    prices = {"Cold Brew 6-pack": 540, "Beans 250g": 399, "Instant Coffee": 249}
    reference = as_ist_wall_time(DEMO_AS_OF)
    names = {}
    latest_orders = {}
    for row in orders:
        product, quantity = row["items"].rsplit(" x", 1)
        assert int(quantity) > 0 and int(row["total"]) == prices[product] * int(quantity)
        assert row["pincode"].isdigit() and len(row["pincode"]) == 6
        phone, name = row["customer_phone"], row["customer_name"]
        assert names.setdefault(phone, name) == name
        created = datetime.fromisoformat(row["created_at"])
        assert created < reference
        latest_orders[phone] = max(latest_orders.get(phone, created), created)

    for row in orders[4:]:
        if row["status"] == "packed":
            assert not any(row[field] for field in ("shipped_at", "awb", "courier"))
        else:
            assert row["awb"] and row["courier"]
            assert datetime.fromisoformat(row["created_at"]) < datetime.fromisoformat(row["shipped_at"]) <= reference
    for row in tickets:
        created = datetime.fromisoformat(row["created_at"])
        assert latest_orders.get(row["customer_phone"], created) <= created <= reference


def test_dataset_contains_deliberate_operational_cases(dataset):
    orders, tickets = dataset
    assert {row["status"] for row in orders} == {"packed", "shipped", "delivered", "returned"}
    reference = as_ist_wall_time(DEMO_AS_OF)
    delayed = [
        row for row in orders if row["status"] == "shipped" and row["shipped_at"]
        and reference - datetime.fromisoformat(row["shipped_at"]) > SHIPMENT_DELAY_THRESHOLD
    ]
    assert 15 <= len(delayed) <= 20
    latest = {}
    for row in sorted(orders, key=lambda row: (row["created_at"], row["order_id"])):
        latest[row["customer_phone"]] = row
    assert sum(latest[row["customer_phone"]]["status"] == "packed" for row in delayed) >= 2

    open_counts = Counter(row["customer_phone"] for row in tickets if row["status"] == "open")
    closed = {row["customer_phone"] for row in tickets if row["status"] == "closed"}
    assert {2, 3} <= set(open_counts.values())
    assert closed.intersection(open_counts)
    assert set(open_counts).difference(latest)
