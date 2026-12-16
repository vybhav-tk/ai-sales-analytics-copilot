
from decimal import Decimal
from unittest.mock import Mock

import pytest

import app.query_executor as executor

from app.sql_validator import SQLValidationError


def test_known_revenue_result():

    result = executor.execute_sql(
        """
        SELECT SUM(revenue) AS total_revenue
        FROM analytics.sales
        WHERE sale_date >= DATE '2025-01-01'
          AND sale_date < DATE '2026-01-01'
        """
    )

    assert result.columns == ("total_revenue",)
    assert result.rows == ((Decimal("87091141.43"),),)
    assert result.row_count == 1
    assert result.truncated is False


def test_result_truncation():

    result = executor.execute_sql(
        """
        SELECT distributor_id
        FROM analytics.distributors
        ORDER BY distributor_id
        """,
        max_rows=2,
    )

    assert result.rows == ((1,), (2,))
    assert result.row_count == 2
    assert result.truncated is True


def test_exact_row_limit():

    result = executor.execute_sql(
        """
        SELECT distributor_id
        FROM analytics.distributors
        ORDER BY distributor_id
        LIMIT 2
        """,
        max_rows=2,
    )

    assert result.row_count == 2
    assert result.truncated is False


def test_empty_result():

    result = executor.execute_sql(
        """
        SELECT distributor_id
        FROM analytics.distributors
        LIMIT 0
        """
    )

    assert result.columns == ("distributor_id",)
    assert result.row_count == 0
    assert result.truncated is False


def test_unsafe_sql_rejected_before_connection(monkeypatch):

    mock_connect = Mock()

    monkeypatch.setattr(
        executor.psycopg,
        "connect",
        mock_connect,
    )

    with pytest.raises(SQLValidationError):
        executor.execute_sql(
            "DELETE FROM analytics.sales"
        )

    mock_connect.assert_not_called()


@pytest.mark.parametrize("max_rows", [0, 201])
def test_invalid_row_limit(max_rows):

    with pytest.raises(ValueError):
        executor.execute_sql(
            "SELECT * FROM analytics.sales",
            max_rows=max_rows,
        )
