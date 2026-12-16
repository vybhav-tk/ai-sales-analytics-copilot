-- ============================================
-- 1. OVERALL BUSINESS SUMMARY
-- ============================================

SELECT
    COUNT(*) AS sales_lines,
    SUM(quantity) AS units_sold,
    SUM(revenue) AS revenue_inr,
    SUM(cogs) AS cogs_inr,
    SUM(gross_profit) AS gross_profit_inr,
    ROUND(
        100.0 * SUM(gross_profit)
        / NULLIF(SUM(revenue), 0),
        2
    ) AS gross_margin_pct
FROM analytics.sales;


-- ============================================
-- 2. ANNUAL SALES PERFORMANCE
-- ============================================

SELECT
    EXTRACT(YEAR FROM sale_date)::INTEGER AS sales_year,
    COUNT(*) AS sales_lines,
    SUM(quantity) AS units_sold,
    SUM(revenue) AS revenue_inr,
    SUM(gross_profit) AS gross_profit_inr
FROM analytics.sales
GROUP BY sales_year
ORDER BY sales_year;


-- ============================================
-- 3. REGIONAL SALES PERFORMANCE
-- ============================================

SELECT
    d.region,
    COUNT(*) AS sales_lines,
    COUNT(DISTINCT d.distributor_id) AS active_distributors,
    SUM(s.revenue) AS revenue_inr,
    SUM(s.gross_profit) AS gross_profit_inr
FROM analytics.sales AS s
JOIN analytics.distributors AS d
    ON s.distributor_id = d.distributor_id
GROUP BY d.region
ORDER BY revenue_inr DESC;


-- ============================================
-- 4. PRODUCT CATEGORY PERFORMANCE
-- ============================================

SELECT
    p.category,
    SUM(s.quantity) AS units_sold,
    SUM(s.revenue) AS revenue_inr,
    SUM(s.gross_profit) AS gross_profit_inr,
    ROUND(
        100.0 * SUM(s.gross_profit)
        / NULLIF(SUM(s.revenue), 0),
        2
    ) AS gross_margin_pct
FROM analytics.sales AS s
JOIN analytics.products AS p
    ON s.product_id = p.product_id
GROUP BY p.category
ORDER BY revenue_inr DESC;


-- ============================================
-- 5. DISTRIBUTOR 6 DECLINING SALES SCENARIO
-- ============================================

WITH performance AS (

    SELECT
        SUM(revenue) FILTER (
            WHERE sale_date >= DATE '2024-01-01'
              AND sale_date < DATE '2025-01-01'
        ) AS revenue_2024,

        SUM(revenue) FILTER (
            WHERE sale_date >= DATE '2025-01-01'
              AND sale_date < DATE '2026-01-01'
        ) AS revenue_2025

    FROM analytics.sales

    WHERE distributor_id = 6

)

SELECT
    revenue_2024,
    revenue_2025,
    ROUND(
        100.0 * (revenue_2025 - revenue_2024)
        / NULLIF(revenue_2024, 0),
        2
    ) AS yoy_growth_pct
FROM performance;