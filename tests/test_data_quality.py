from datetime import date

import pytest

from app.database import get_reader_connection


# ============================================
# DATABASE FIXTURE
# ============================================

@pytest.fixture
def db():

    with get_reader_connection() as connection:

        yield connection


# ============================================
# 1. ROW COUNTS
# ============================================

def test_expected_row_counts(db):

    rows = db.execute("""
        SELECT 'distributors' AS table_name,
               COUNT(*) AS row_count
        FROM analytics.distributors

        UNION ALL

        SELECT 'products', COUNT(*)
        FROM analytics.products

        UNION ALL

        SELECT 'sales', COUNT(*)
        FROM analytics.sales

        UNION ALL

        SELECT 'inventory', COUNT(*)
        FROM analytics.inventory

        UNION ALL

        SELECT 'sales_targets', COUNT(*)
        FROM analytics.sales_targets;
    """).fetchall()

    actual = {
        row["table_name"]: row["row_count"]
        for row in rows
    }

    expected = {
        "distributors": 100,
        "products": 200,
        "sales": 100_000,
        "inventory": 5_000,
        "sales_targets": 2_352,
    }

    assert actual == expected


# ============================================
# 2. BUSINESS GRAIN AND UNIQUENESS
# ============================================

def test_business_grain_uniqueness(db):

    result = db.execute("""
        SELECT

            (
                SELECT COUNT(*)
                    - COUNT(DISTINCT distributor_code)
                FROM analytics.distributors
            )

            +

            (
                SELECT COUNT(*)
                    - COUNT(DISTINCT sku)
                FROM analytics.products
            )

            +

            (
                SELECT COUNT(*)
                    - COUNT(DISTINCT sales_id)
                FROM analytics.sales
            )

            +

            (
                SELECT COUNT(*)
                    - COUNT(DISTINCT (
                        distributor_id,
                        product_id
                    ))
                FROM analytics.inventory
            )

            +

            (
                SELECT COUNT(*)
                    - COUNT(DISTINCT (
                        distributor_id,
                        month_start
                    ))
                FROM analytics.sales_targets
            )

            AS violations;
    """).fetchone()

    assert result["violations"] == 0


# ============================================
# 3. FACT RELATIONSHIPS
# ============================================

def test_fact_relationships(db):

    result = db.execute("""
        SELECT

            (
                SELECT COUNT(*)
                FROM analytics.sales AS s

                LEFT JOIN analytics.inventory AS i

                    ON s.distributor_id = i.distributor_id
                    AND s.product_id = i.product_id

                WHERE i.distributor_id IS NULL
            )

            +

            (
                SELECT COUNT(*)
                FROM analytics.inventory AS i

                LEFT JOIN analytics.distributors AS d
                    ON i.distributor_id = d.distributor_id

                LEFT JOIN analytics.products AS p
                    ON i.product_id = p.product_id

                WHERE d.distributor_id IS NULL
                   OR p.product_id IS NULL
            )

            +

            (
                SELECT COUNT(*)
                FROM analytics.sales_targets AS t

                LEFT JOIN analytics.distributors AS d
                    ON t.distributor_id = d.distributor_id

                WHERE d.distributor_id IS NULL
            )

            AS violations;
    """).fetchone()

    assert result["violations"] == 0


# ============================================
# 4. FINANCIAL METRIC CONSISTENCY
# ============================================

def test_financial_metric_consistency(db):

    result = db.execute("""
        SELECT COUNT(*) AS violations

        FROM analytics.sales

        WHERE quantity <= 0

           OR unit_selling_price < 0

           OR unit_cost < 0

           OR revenue IS DISTINCT FROM
                quantity * unit_selling_price

           OR cogs IS DISTINCT FROM
                quantity * unit_cost

           OR gross_profit IS DISTINCT FROM
                revenue - cogs;
    """).fetchone()

    assert result["violations"] == 0


# ============================================
# 5. HISTORICAL COVERAGE
# ============================================

def test_historical_coverage(db):

    result = db.execute("""
        SELECT

            MIN(sale_date) AS start_date,

            MAX(sale_date) AS end_date,

            COUNT(
                DISTINCT DATE_TRUNC(
                    'month',
                    sale_date::timestamp
                )
            ) AS distinct_months

        FROM analytics.sales;
    """).fetchone()

    assert result["start_date"] == date(2024, 1, 1)

    assert result["end_date"] == date(2025, 12, 31)

    assert result["distinct_months"] == 24


# ============================================
# 6. INVENTORY QUALITY
# ============================================

def test_inventory_quality(db):

    result = db.execute("""
        SELECT

            MIN(snapshot_date) AS first_snapshot,

            MAX(snapshot_date) AS last_snapshot,

            COUNT(*) FILTER (
                WHERE stock_quantity <= reorder_level
            ) AS low_stock,

            COUNT(*) FILTER (
                WHERE stock_quantity = 0
            ) AS out_of_stock,

            COUNT(*) FILTER (
                WHERE stock_quantity = reorder_level
            ) AS at_reorder_level

        FROM analytics.inventory;
    """).fetchone()

    assert result["first_snapshot"] == date(2025, 12, 31)

    assert result["last_snapshot"] == date(2025, 12, 31)

    assert result["low_stock"] == 945

    assert result["out_of_stock"] > 0

    assert result["at_reorder_level"] > 0

    assortment = db.execute("""
        SELECT COUNT(*) AS violations

        FROM (
            SELECT d.distributor_id

            FROM analytics.distributors AS d

            LEFT JOIN analytics.inventory AS i
                ON d.distributor_id = i.distributor_id

            GROUP BY d.distributor_id

            HAVING COUNT(i.product_id) <> 50

        ) AS invalid_assortments;
    """).fetchone()

    assert assortment["violations"] == 0


# ============================================
# 7. TARGET COMPLETENESS
# ============================================

def test_monthly_target_coverage(db):

    result = db.execute("""
        WITH months AS (

            SELECT GENERATE_SERIES(
                TIMESTAMP '2024-01-01',
                TIMESTAMP '2025-12-01',
                INTERVAL '1 month'
            )::date AS month_start

        ),

        expected AS (

            SELECT
                d.distributor_id,
                m.month_start

            FROM analytics.distributors AS d

            CROSS JOIN months AS m

        )

        SELECT

            COUNT(*) AS expected_targets,

            COUNT(t.distributor_id) AS available_targets,

            COUNT(*) FILTER (
                WHERE t.distributor_id IS NULL
            ) AS missing_targets,

            COUNT(*) FILTER (
                WHERE t.target_revenue = 0
            ) AS zero_targets

        FROM expected AS e

        LEFT JOIN analytics.sales_targets AS t

            ON e.distributor_id = t.distributor_id
            AND e.month_start = t.month_start;
    """).fetchone()

    assert result["expected_targets"] == 2_400

    assert result["available_targets"] == 2_352

    assert result["missing_targets"] == 48

    assert result["zero_targets"] == 1


# ============================================
# 8. CONTROLLED TARGET EDGE CASES
# ============================================

def test_controlled_target_cases(db):

    result = db.execute("""
        SELECT

            EXISTS (
                SELECT 1
                FROM analytics.sales
                WHERE distributor_id = 1
                  AND sale_date >= DATE '2025-12-01'
                  AND sale_date < DATE '2026-01-01'
            ) AS has_sales,

            (
                SELECT target_revenue
                FROM analytics.sales_targets
                WHERE distributor_id = 1
                  AND month_start = DATE '2025-12-01'
            ) AS positive_target,

            EXISTS (
                SELECT 1
                FROM analytics.sales_targets
                WHERE distributor_id = 4
                  AND month_start = DATE '2025-12-01'
            ) AS has_missing_target,

            (
                SELECT target_revenue
                FROM analytics.sales_targets
                WHERE distributor_id = 5
                  AND month_start = DATE '2025-11-01'
            ) AS zero_target;
    """).fetchone()

    assert result["has_sales"] is False

    assert result["positive_target"] is not None

    assert result["positive_target"] > 0

    assert result["has_missing_target"] is False

    assert result["zero_target"] == 0


# ============================================
# 9. TIED REVENUE
# ============================================

def test_tied_revenue_case(db):

    rows = db.execute("""
        SELECT
            distributor_id,
            SUM(revenue) AS total_revenue

        FROM analytics.sales

        WHERE distributor_id IN (2, 3)
          AND sale_date >= DATE '2024-01-01'
          AND sale_date < DATE '2024-02-01'

        GROUP BY distributor_id;
    """).fetchall()

    revenues = {
        row["distributor_id"]: row["total_revenue"]
        for row in rows
    }

    assert set(revenues) == {2, 3}

    assert revenues[2] == revenues[3]

    assert revenues[2] > 0