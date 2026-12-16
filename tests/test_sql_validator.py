
import pytest

from app.sql_validator import (
    SQLValidationError,
    validate_sql,
)


@pytest.mark.parametrize(
    "sql",
    [
        # Basic aggregation
        "SELECT SUM(revenue) FROM analytics.sales",

        # Join
        """
        SELECT d.region, SUM(s.revenue)
        FROM analytics.sales s
        JOIN analytics.distributors d
            ON s.distributor_id = d.distributor_id
        GROUP BY d.region
        """,

        # Date filtering and aggregation
        """
        SELECT DATE_TRUNC('month', sale_date), SUM(revenue)
        FROM analytics.sales
        WHERE sale_date >= DATE '2025-01-01'
        GROUP BY 1
        """,

        # Common table expression
        """
        WITH totals AS (
            SELECT distributor_id, SUM(revenue) AS revenue
            FROM analytics.sales
            GROUP BY distributor_id
        )
        SELECT * FROM totals
        """,

        # Analytical window function
        """
        SELECT distributor_id,
               ROW_NUMBER() OVER (ORDER BY revenue DESC)
        FROM analytics.sales
        """,

        # Combining analytical queries
        """
        SELECT distributor_id FROM analytics.sales
        UNION
        SELECT distributor_id FROM analytics.sales_targets
        """,
    ],
)
def test_accept_valid_analytics_queries(sql):

    result = validate_sql(sql)

    assert result.sql
    assert result.tables

    assert all(
        table.startswith("analytics.")
        for table in result.tables
    )


@pytest.mark.parametrize(
    "sql",
    [
        "",
        "SELECT * FROM analytics.sales; SELECT 1",
        "DELETE FROM analytics.sales",
        "UPDATE analytics.sales SET quantity = 0",
        "DROP TABLE analytics.sales",
        "INSERT INTO analytics.sales VALUES (1)",
        "SELECT * INTO copied_sales FROM analytics.sales",
        "SELECT * FROM analytics.sales FOR UPDATE",
        "SELECT * FROM pg_catalog.pg_tables",
        "SELECT * FROM sales",
        "SELECT * FROM analytics.unknown_table",
        "SELECT * FROM public.sales",
        "SELECT pg_sleep(10) FROM analytics.sales",
        "SELECT pg_read_file('example.txt') FROM analytics.sales",
        """
        WITH RECURSIVE numbers AS (
            SELECT 1 AS n
            UNION ALL
            SELECT n + 1 FROM numbers WHERE n < 10
        )
        SELECT * FROM numbers
        """,
        """
        WITH deleted AS (
            DELETE FROM analytics.sales RETURNING *
        )
        SELECT * FROM deleted
        """,
        "SELECT * FROM generate_series(1, 10)",
        "SELECT 1",
    ],
)
def test_reject_unsupported_or_unsafe_queries(sql):

    with pytest.raises(SQLValidationError):
        validate_sql(sql)
