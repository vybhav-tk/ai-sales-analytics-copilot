
from datetime import date
from decimal import Decimal

from app.query_executor import QueryResult
from evaluations.result_comparator import compare_results


def make_result(columns, rows, truncated=False):

    return QueryResult(
        columns=tuple(columns),
        rows=tuple(tuple(row) for row in rows),
        truncated=truncated,
        execution_seconds=0.1,
        sql="SELECT example",
    )


def test_different_column_aliases():

    actual = make_result(
        ["total_revenue"],
        [(Decimal("87091141.43"),)],
    )

    expected = [
        {"revenue_inr": "87091141.43"}
    ]

    assert compare_results(expected, actual) == "match"


def test_column_alignment():

    actual = make_result(
        ["revenue", "region"],
        [(Decimal("100.00"), "North")],
    )

    expected = [
        {"region": "North", "revenue": "100.00"}
    ]

    assert compare_results(expected, actual) == "match"


def test_numeric_tolerance_and_dates():

    actual = make_result(
        ["month", "revenue"],
        [(date(2025, 1, 1), Decimal("100.004"))],
    )

    expected = [
        {"month": "2025-01-01", "revenue": "100.00"}
    ]

    assert compare_results(expected, actual) == "match"


def test_order_mismatch():

    actual = make_result(
        ["region"],
        [("South",), ("North",)],
    )

    expected = [
        {"region": "North"},
        {"region": "South"},
    ]

    assert (
        compare_results(expected, actual)
        == "order_mismatch"
    )


def test_null_is_not_zero():

    actual = make_result(
        ["target_revenue"],
        [(Decimal("0.00"),)],
    )

    expected = [
        {"target_revenue": None}
    ]

    assert (
        compare_results(expected, actual)
        == "value_mismatch"
    )


def test_column_count_mismatch():

    actual = make_result(
        ["region", "revenue"],
        [("North", Decimal("100.00"))],
    )

    expected = [
        {"region": "North"}
    ]

    assert (
        compare_results(expected, actual)
        == "column_count_mismatch"
    )


def test_truncated_result():

    actual = make_result(
        ["revenue"],
        [(100,)],
        truncated=True,
    )

    expected = [{"revenue": 100}]

    assert compare_results(expected, actual) == "truncated"


def test_duplicate_rows():

    actual = make_result(
        ["product_id"],
        [(1,), (2,)],
    )

    expected = [
        {"product_id": 1},
        {"product_id": 1},
    ]

    assert (
        compare_results(expected, actual)
        == "value_mismatch"
    )
