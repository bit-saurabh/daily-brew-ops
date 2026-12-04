"""Measure warm-cache SQLite search latency on isolated synthetic orders."""

import argparse
import json
import math
import os
import platform
import random
import shutil
import sqlite3
from collections import Counter
from contextlib import closing, contextmanager
from datetime import datetime
from pathlib import Path
from statistics import mean, median
from tempfile import TemporaryDirectory
from time import perf_counter_ns
from typing import NamedTuple

from .config import DEMO_AS_OF, IST, ORDER_COLUMNS, TICKET_COLUMNS, as_ist_wall_time
from .database import connect, initialize_database
from .generate_data import SEED, _write_csv, make_synthetic_orders
from .search import (
    AWB_SEARCH_SQL, ORDER_ID_SEARCH_SQL, PHONE_SEARCH_SQL,
    search_by_awb, search_by_order_id, search_by_phone,
)


ORDER_COUNT = 100_000
MIN_REPETITIONS = 100
MAX_TARGETS = 100
REMOVED_INDEXES = ("orders_customer_created_idx", "orders_awb_idx")
SEARCHES = {
    "phone": (search_by_phone, PHONE_SEARCH_SQL),
    "order_id": (search_by_order_id, ORDER_ID_SEARCH_SQL),
    "awb": (search_by_awb, AWB_SEARCH_SQL),
}


class SearchTarget(NamedTuple):
    phone: str
    order_id: str
    awb: str
    history_size: int


def customer_assignments(order_count: int, rng: random.Random) -> list[int]:
    """Cycle through histories of 1 to 12 orders and mix their insertion order."""
    customers = []
    customer = 1
    while len(customers) < order_count:
        history_size = (customer - 1) % 12 + 1
        customers.extend([customer] * min(history_size, order_count - len(customers)))
        customer += 1
    rng.shuffle(customers)
    return customers


@contextmanager
def benchmark_databases(order_count: int, seed: int):
    """Import once and remove search indexes only from a temporary copy."""
    with TemporaryDirectory(prefix="daily-brew-benchmark-") as directory:
        data_dir = Path(directory)
        rng = random.Random(seed)
        reference = as_ist_wall_time(DEMO_AS_OF)
        orders = make_synthetic_orders(rng, reference, customer_assignments(order_count, rng))
        _write_csv(data_dir / "orders.csv", ORDER_COLUMNS, orders)
        _write_csv(data_dir / "tickets.csv", TICKET_COLUMNS, ())

        indexed_path = data_dir / "indexed.sqlite3"
        removed_path = data_dir / "secondary-indexes-removed.sqlite3"
        initialize_database(indexed_path, data_dir)
        shutil.copyfile(indexed_path, removed_path)
        with closing(connect(indexed_path)) as indexed, closing(connect(removed_path)) as removed:
            with removed:
                for index in REMOVED_INDEXES:
                    removed.execute(f"DROP INDEX {index}")
            yield indexed, removed


def index_names(connection: sqlite3.Connection) -> list[str]:
    return [
        row["name"] for row in connection.execute(
            "SELECT name FROM sqlite_schema WHERE type = 'index' ORDER BY name"
        )
    ]


def build_workload(connection: sqlite3.Connection, seed: int) -> list[SearchTarget]:
    """Sample customers across history sizes and pick valid IDs for each search."""
    rng = random.Random(seed)
    histories = {}
    for row in connection.execute("SELECT customer_phone, order_id, awb FROM orders ORDER BY order_id"):
        histories.setdefault(row["customer_phone"], []).append((row["order_id"], row["awb"]))

    eligible = []
    for phone, orders in histories.items():
        awbs = [awb for _, awb in orders if awb is not None]
        if awbs:
            order_id, _ = rng.choice(orders)
            eligible.append(SearchTarget(phone, order_id, rng.choice(awbs), len(orders)))

    rng.shuffle(eligible)
    by_size = {}
    for target in eligible:
        by_size.setdefault(target.history_size, target)
    targets = list(by_size.values())
    selected = set(targets)
    remainder = [target for target in eligible if target not in selected]
    targets.extend(remainder[:MAX_TARGETS - len(targets)])
    rng.shuffle(targets)
    return targets


def percentile(samples: list[int], fraction: float) -> int:
    """Return the nearest-rank percentile for a nonempty sample and 0 < p <= 1."""
    return sorted(samples)[math.ceil(fraction * len(samples)) - 1]


def timing_statistics(samples: list[int]) -> dict:
    return {
        "measured_queries": len(samples),
        "mean_ms": mean(samples) / 1_000_000,
        "median_ms": median(samples) / 1_000_000,
        "p95_ms": percentile(samples, 0.95) / 1_000_000,
    }


def compare_timings(indexed_samples: list[int], removed_samples: list[int]) -> dict:
    indexed_median = median(indexed_samples)
    removed_median = median(removed_samples)
    return {
        "indexed": timing_statistics(indexed_samples),
        "secondary_indexes_removed": timing_statistics(removed_samples),
        "median_speedup_ratio": removed_median / indexed_median,
        "median_latency_reduction_percent": 100 * (removed_median - indexed_median) / removed_median,
    }


def measure_search(search, connections, identifiers: list[str], repetitions: int) -> dict:
    samples = ([], [])
    for i in range(repetitions):
        identifier = identifiers[i % len(identifiers)]
        # Pair each lookup across databases and alternate which runs first.
        for configuration in (i % 2, 1 - i % 2):
            started = perf_counter_ns()
            rows = search(connections[configuration], identifier)
            elapsed = perf_counter_ns() - started
            del rows
            samples[configuration].append(elapsed)
    return compare_timings(*samples)


def environment() -> dict:
    return {
        "python_version": platform.python_version(),
        "sqlite_version": sqlite3.sqlite_version,
        "operating_system": {
            "system": platform.system(),
            "release": platform.release(),
            "version": platform.version(),
        },
        "hardware": {
            "architecture": platform.machine(),
            "processor": os.environ.get("PROCESSOR_IDENTIFIER") or platform.processor() or None,
            "logical_cpu_count": os.cpu_count(),
        },
    }


def run_benchmark(order_count: int = ORDER_COUNT, seed: int = SEED, repetitions: int = MIN_REPETITIONS) -> dict:
    if order_count < 1 or repetitions < MIN_REPETITIONS:
        raise ValueError(f"Use at least one order and {MIN_REPETITIONS} repetitions per search and configuration")
    execution_date = datetime.now(IST).date().isoformat()

    with benchmark_databases(order_count, seed) as (indexed, removed):
        connections = (indexed, removed)
        counts = indexed.execute("SELECT COUNT(*), COUNT(DISTINCT customer_phone) FROM orders").fetchone()
        targets = build_workload(indexed, seed)
        configurations = {
            "indexed": {"retained": index_names(indexed), "removed": []},
            "secondary_indexes_removed": {
                "retained": index_names(removed),
                "removed": sorted(REMOVED_INDEXES),
            },
        }

        plans, timings = {}, {}
        for method, (search, sql) in SEARCHES.items():
            identifiers = [getattr(target, method) for target in targets]
            plans[method] = {
                configuration: [
                    dict(row) for row in connection.execute("EXPLAIN QUERY PLAN " + sql, (identifiers[0],))
                ]
                for configuration, connection in zip(configurations, connections)
            }
            # Warm both connections and compare complete rows in the returned order before timing.
            for target, identifier in zip(targets, identifiers):
                history = search(indexed, identifier)
                if len(history) != target.history_size or history != search(removed, identifier):
                    raise RuntimeError(f"Customer histories differ for {method} lookup {identifier}")
            timings[method] = measure_search(search, connections, identifiers, repetitions)

    return {
        "execution_date_ist": execution_date,
        "dataset": {"orders": counts[0], "distinct_customers": counts[1], "tickets": 0, "seed": seed},
        "environment": environment(),
        "methodology": {
            "cache": "Warm-cache local benchmark",
            "workload": (
                "Seeded sample of up to 100 distinct customers with at least one AWB, covering every eligible "
                "history size. Each configuration cycles through the same shuffled identifier list."
            ),
            "distinct_customers_in_workload": len(targets),
            "workload_history_size_counts": dict(sorted(Counter(target.history_size for target in targets).items())),
            "warm_up_queries_per_search_and_configuration": len(targets),
            "verification": "Full returned histories matched row for row in order during warm-up.",
            "measured_queries_per_search_and_configuration": repetitions,
            "total_measured_queries": repetitions * len(SEARCHES) * len(configurations),
            "timed_interval": (
                "perf_counter_ns around each production search, including normalization, SQL execution, "
                "sorting when needed, and fetching all SQLite rows. Data generation, CSV import, "
                "index setup, opening connections, query plans, and warm-up are outside the timed interval."
            ),
            "configuration_order": "The first configuration alternates for each pair of equivalent lookups.",
            "percentile": "Nearest rank: sort n samples ascending and select one-based rank ceil(0.95 * n) for P95.",
            "comparison": "Speedup is B median / A median. Reduction is 100 * (B median - A median) / B median.",
        },
        "index_configurations": configurations,
        "query_plans": plans,
        "timings": timings,
        "limitations": [
            "One local run with synthetic data, one process, and one persistent connection per configuration.",
            "Successful lookups only for customers with an AWB. History sizes and relative search frequencies "
            "are synthetic.",
            "No intentional cache eviction, concurrency, writes, application startup, or UI rendering.",
            "Latency varies with result size, sorting, storage, hardware, cache state, and workload.",
        ],
    }


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--orders", type=int, default=ORDER_COUNT)
    parser.add_argument("--seed", type=int, default=SEED)
    parser.add_argument("--repetitions", type=int, default=MIN_REPETITIONS, help="lookups per search and configuration")
    parser.add_argument("--output", type=Path, help="write results to a JSON file instead of stdout")
    options = parser.parse_args()
    if options.output and options.output.resolve().suffix.lower() != ".json":
        parser.error("--output must name a .json file")
    try:
        result = run_benchmark(options.orders, options.seed, options.repetitions)
        report = json.dumps(result, indent=2) + "\n"
        if options.output:
            options.output.write_text(report, encoding="utf-8")
        else:
            print(report, end="")
    except (OSError, ValueError, sqlite3.Error) as exc:
        parser.exit(1, f"Benchmark failed: {exc}\n")


if __name__ == "__main__":
    main()
