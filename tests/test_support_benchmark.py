from contextlib import closing
from pathlib import Path

import pytest

from support_tool.benchmark import (
    REMOVED_INDEXES, SEARCHES, benchmark_databases, build_workload, compare_timings,
    index_names, percentile, run_benchmark, timing_statistics,
)
from support_tool.config import DATA_DIR
from support_tool.database import connect, initialize_database
from support_tool.search import normalize_phone, search_by_phone


def test_workload_is_reproducible_and_spans_history_sizes():
    with benchmark_databases(300, 42) as (indexed, _):
        first = build_workload(indexed, 42)
        assert first != build_workload(indexed, 43)
    with benchmark_databases(300, 42) as (indexed, _):
        second = build_workload(indexed, 42)
        assert first == second
        assert len({target.phone for target in first}) == len(first)
        assert {target.history_size for target in first} == set(range(1, 13))


def test_same_rows_and_search_results_in_both_configurations():
    with benchmark_databases(150, 42) as (indexed, removed):
        all_orders = "SELECT * FROM orders ORDER BY order_id"
        assert indexed.execute(all_orders).fetchall() == removed.execute(all_orders).fetchall()
        assert indexed.execute("SELECT COUNT(*) FROM orders").fetchone()[0] == 150
        retained = {"sqlite_autoindex_orders_1", "sqlite_autoindex_tickets_1",
                    "orders_status_shipped_idx", "tickets_status_customer_idx"}
        assert set(index_names(removed)) == retained
        assert set(index_names(indexed)) == retained.union(REMOVED_INDEXES)

        for target in build_workload(indexed, 42):
            expected = search_by_phone(indexed, target.phone)
            assert len(expected) == target.history_size
            sort_keys = [(row["created_at"], row["order_id"]) for row in expected]
            assert sort_keys == sorted(sort_keys, reverse=True)
            for method, (search, _) in SEARCHES.items():
                identifier = getattr(target, method)
                assert search(indexed, identifier) == search(removed, identifier) == expected


@pytest.mark.parametrize(("fraction", "expected"), [(0.01, 1), (0.50, 10), (0.95, 19), (1, 20)])
def test_percentile_uses_nearest_rank_on_unsorted_samples(fraction, expected):
    assert percentile(list(range(20, 0, -1)), fraction) == expected


def test_timing_statistics_use_nanoseconds_and_unrounded_medians():
    assert timing_statistics([7, 1, 3, 2]) == {
        "measured_queries": 4,
        "mean_ms": 3.25 / 1_000_000,
        "median_ms": 2.5 / 1_000_000,
        "p95_ms": 7 / 1_000_000,
    }
    comparison = compare_timings([2, 3], [6, 7])
    assert comparison["median_speedup_ratio"] == 2.6
    assert comparison["median_latency_reduction_percent"] == pytest.approx(61.5384615385)


def test_temporary_databases_are_isolated_and_cleaned_up(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    # A same-named file in the working directory is never used by setup.
    existing = tmp_path / "support.sqlite3"
    existing.write_bytes(b"existing application database")
    with pytest.raises(RuntimeError, match="test cleanup"):
        with benchmark_databases(25, 42) as connections:
            paths = [Path(db.execute("PRAGMA database_list").fetchone()["file"]) for db in connections]
            assert len(set(paths)) == 2
            assert all(path.is_file() and path.parent != DATA_DIR for path in paths)
            raise RuntimeError("test cleanup")
    assert not any(path.parent.exists() for path in paths)
    assert existing.read_bytes() == b"existing application database"
    assert list(tmp_path.iterdir()) == [existing]


def test_small_benchmark_reports_plans_and_query_counts():
    result = run_benchmark(order_count=25, seed=42)
    assert result["dataset"]["orders"] == 25
    assert result["dataset"]["seed"] == 42
    assert result["methodology"]["total_measured_queries"] == 600
    for method in SEARCHES:
        for configuration, plan in result["query_plans"][method].items():
            assert plan and all(row["detail"] for row in plan)
            assert result["timings"][method][configuration]["measured_queries"] == 100


@pytest.fixture(scope="module")
def demo_copy(tmp_path_factory):
    path = tmp_path_factory.mktemp("phone-check") / "support.sqlite3"
    initialize_database(path)
    with closing(connect(path)) as connection:
        yield connection


@pytest.mark.parametrize(("raw", "normalized", "name", "order_ids"), [
    ("0000000001", "0000000001", "Demo Customer 001", None),
    ("0000000002", "0000000002", "Demo Customer 002", None),
    ("9876500011", "9876500011", "Asha R", ["DB10233", "DB10231"]),
    ("+91 98765-00011", "9876500011", "Asha R", ["DB10233", "DB10231"]),
    ("09876500011", "9876500011", "Asha R", ["DB10233", "DB10231"]),
])
def test_demo_phone_normalization_and_lookup(demo_copy, raw, normalized, name, order_ids):
    assert normalize_phone(raw) == normalized
    history = search_by_phone(demo_copy, raw)
    assert {(row["customer_phone"], row["customer_name"]) for row in history} == {(normalized, name)}
    if order_ids is not None:
        assert [row["order_id"] for row in history] == order_ids
