-- case: Q01 | revenue | easy | What was our total revenue last month?

SELECT SUM(revenue) AS total_revenue
FROM analytics.sales
WHERE sale_date >= DATE '2025-12-01'
  AND sale_date < DATE '2026-01-01';


-- case: Q02 | distributor_performance | easy | Which five distributors generated the highest revenue in 2025?

SELECT
    d.distributor_id,
    d.distributor_code,
    d.distributor_name,
    SUM(s.revenue) AS total_revenue
FROM analytics.sales AS s
JOIN analytics.distributors AS d
    ON s.distributor_id = d.distributor_id
WHERE s.sale_date >= DATE '2025-01-01'
  AND s.sale_date < DATE '2026-01-01'
GROUP BY
    d.distributor_id,
    d.distributor_code,
    d.distributor_name
ORDER BY total_revenue DESC, d.distributor_id
LIMIT 5;


-- case: Q03 | regional_performance | easy | Which region generated the highest total revenue?

SELECT
    d.region,
    SUM(s.revenue) AS total_revenue
FROM analytics.sales AS s
JOIN analytics.distributors AS d
    ON s.distributor_id = d.distributor_id
GROUP BY d.region
ORDER BY total_revenue DESC, d.region
LIMIT 1;


-- case: Q04 | profitability | medium | What is the gross profit margin for each product category?

SELECT
    p.category,
    ROUND(
        100.0 * SUM(s.gross_profit)
        / NULLIF(SUM(s.revenue), 0),
        2
    ) AS gross_margin_pct
FROM analytics.sales AS s
JOIN analytics.products AS p
    ON s.product_id = p.product_id
GROUP BY p.category
ORDER BY p.category;


-- case: Q05 | inventory | medium | Which products are currently low on stock, and at how many distributors?

SELECT
    p.product_id,
    p.sku,
    p.product_name,
    COUNT(*) AS low_stock_distributors
FROM analytics.inventory AS i
JOIN analytics.products AS p
    ON i.product_id = p.product_id
WHERE i.stock_quantity <= i.reorder_level
  AND i.snapshot_date = DATE '2025-12-31'
GROUP BY
    p.product_id,
    p.sku,
    p.product_name
ORDER BY low_stock_distributors DESC, p.product_id;


-- case: Q06 | targets | medium | Which distributors failed their positive monthly targets in December 2025?

WITH actuals AS (

    SELECT
        distributor_id,
        SUM(revenue) AS actual_revenue
    FROM analytics.sales
    WHERE sale_date >= DATE '2025-12-01'
      AND sale_date < DATE '2026-01-01'
    GROUP BY distributor_id

)

SELECT
    d.distributor_id,
    d.distributor_code,
    d.distributor_name,
    COALESCE(a.actual_revenue, 0.00) AS actual_revenue,
    t.target_revenue,
    ROUND(
        100.0 * COALESCE(a.actual_revenue, 0.00)
        / NULLIF(t.target_revenue, 0),
        2
    ) AS target_achievement_pct
FROM analytics.sales_targets AS t
JOIN analytics.distributors AS d
    ON t.distributor_id = d.distributor_id
LEFT JOIN actuals AS a
    ON t.distributor_id = a.distributor_id
WHERE t.month_start = DATE '2025-12-01'
  AND t.target_revenue > 0
  AND COALESCE(a.actual_revenue, 0) < t.target_revenue
ORDER BY
    COALESCE(a.actual_revenue, 0) / t.target_revenue,
    d.distributor_id;


-- case: Q07 | time_series | medium | Show monthly revenue trends for the last 12 completed months.

WITH months AS (

    SELECT GENERATE_SERIES(
        TIMESTAMP '2025-01-01',
        TIMESTAMP '2025-12-01',
        INTERVAL '1 month'
    )::date AS month_start

),

actuals AS (

    SELECT
        DATE_TRUNC('month', sale_date::timestamp)::date
            AS month_start,
        SUM(revenue) AS monthly_revenue
    FROM analytics.sales
    WHERE sale_date >= DATE '2025-01-01'
      AND sale_date < DATE '2026-01-01'
    GROUP BY 1

)

SELECT
    m.month_start,
    COALESCE(a.monthly_revenue, 0.00) AS monthly_revenue
FROM months AS m
LEFT JOIN actuals AS a
    ON m.month_start = a.month_start
ORDER BY m.month_start;


-- case: Q08 | growth | hard | Which region achieved the highest YoY revenue growth in 2025?

WITH yearly_revenue AS (

    SELECT
        d.region,

        COALESCE(
            SUM(s.revenue) FILTER (
                WHERE s.sale_date >= DATE '2024-01-01'
                  AND s.sale_date < DATE '2025-01-01'
            ), 0
        ) AS revenue_2024,

        COALESCE(
            SUM(s.revenue) FILTER (
                WHERE s.sale_date >= DATE '2025-01-01'
                  AND s.sale_date < DATE '2026-01-01'
            ), 0
        ) AS revenue_2025

    FROM analytics.sales AS s
    JOIN analytics.distributors AS d
        ON s.distributor_id = d.distributor_id
    GROUP BY d.region

)

SELECT
    region,
    revenue_2024,
    revenue_2025,
    ROUND(
        100.0 * (revenue_2025 - revenue_2024)
        / NULLIF(revenue_2024, 0),
        2
    ) AS yoy_growth_pct
FROM yearly_revenue
WHERE revenue_2024 > 0
ORDER BY
    (revenue_2025 - revenue_2024) / revenue_2024 DESC,
    region
LIMIT 1;


-- case: Q09 | product_performance | easy | Which ten products generated the most revenue across all available history?

SELECT
    p.product_id,
    p.sku,
    p.product_name,
    SUM(s.revenue) AS total_revenue
FROM analytics.sales AS s
JOIN analytics.products AS p
    ON s.product_id = p.product_id
GROUP BY
    p.product_id,
    p.sku,
    p.product_name
ORDER BY total_revenue DESC, p.product_id
LIMIT 10;


-- case: Q10 | targets | hard | Compare actual revenue against target revenue by region for December 2025.

WITH actuals AS (

    SELECT
        distributor_id,
        SUM(revenue) AS actual_revenue
    FROM analytics.sales
    WHERE sale_date >= DATE '2025-12-01'
      AND sale_date < DATE '2026-01-01'
    GROUP BY distributor_id

),

matched AS (

    SELECT
        d.region,
        COALESCE(a.actual_revenue, 0.00) AS actual_revenue,
        t.target_revenue
    FROM analytics.distributors AS d
    LEFT JOIN actuals AS a
        ON d.distributor_id = a.distributor_id
    LEFT JOIN analytics.sales_targets AS t
        ON d.distributor_id = t.distributor_id
        AND t.month_start = DATE '2025-12-01'

),

regional AS (

    SELECT
        region,
        SUM(actual_revenue) AS total_actual_revenue,

        COALESCE(
            SUM(actual_revenue)
                FILTER (WHERE target_revenue > 0),
            0.00
        ) AS matched_actual_revenue,

        SUM(target_revenue)
            FILTER (WHERE target_revenue > 0)
            AS matched_target_revenue,

        COUNT(*) FILTER (
            WHERE target_revenue > 0
        ) AS eligible_distributors,

        COUNT(*) FILTER (
            WHERE target_revenue IS NULL
        ) AS missing_target_distributors,

        COUNT(*) FILTER (
            WHERE target_revenue = 0
        ) AS zero_target_distributors

    FROM matched

    GROUP BY region

)

SELECT
    region,
    total_actual_revenue,
    matched_actual_revenue,
    matched_target_revenue,
    ROUND(
        100.0 * matched_actual_revenue
        / NULLIF(matched_target_revenue, 0),
        2
    ) AS target_achievement_pct,
    eligible_distributors,
    missing_target_distributors,
    zero_target_distributors
FROM regional
ORDER BY region;


-- case: Q11 | growth | hard | Which distributors experienced declining annual revenue in 2025?

WITH yearly_revenue AS (

    SELECT
        d.distributor_id,
        d.distributor_code,
        d.distributor_name,

        COALESCE(
            SUM(s.revenue) FILTER (
                WHERE s.sale_date >= DATE '2024-01-01'
                  AND s.sale_date < DATE '2025-01-01'
            ), 0
        ) AS revenue_2024,

        COALESCE(
            SUM(s.revenue) FILTER (
                WHERE s.sale_date >= DATE '2025-01-01'
                  AND s.sale_date < DATE '2026-01-01'
            ), 0
        ) AS revenue_2025

    FROM analytics.distributors AS d
    LEFT JOIN analytics.sales AS s
        ON d.distributor_id = s.distributor_id
    GROUP BY
        d.distributor_id,
        d.distributor_code,
        d.distributor_name

)

SELECT
    distributor_id,
    distributor_code,
    distributor_name,
    revenue_2024,
    revenue_2025,
    ROUND(
        100.0 * (revenue_2025 - revenue_2024)
        / NULLIF(revenue_2024, 0),
        2
    ) AS yoy_growth_pct
FROM yearly_revenue
WHERE revenue_2024 > 0
  AND revenue_2025 < revenue_2024
ORDER BY
    (revenue_2025 - revenue_2024) / revenue_2024,
    distributor_id;


-- case: Q12 | product_concentration | hard | What percentage of total revenue comes from the top ten products?

WITH product_revenue AS (

    SELECT
        product_id,
        SUM(revenue) AS total_revenue
    FROM analytics.sales
    GROUP BY product_id

),

top_products AS (

    SELECT total_revenue
    FROM product_revenue
    ORDER BY total_revenue DESC, product_id
    LIMIT 10

),

total AS (

    SELECT SUM(total_revenue) AS total_revenue
    FROM product_revenue

),

top_total AS (

    SELECT SUM(total_revenue) AS top_10_revenue
    FROM top_products

)

SELECT
    total.total_revenue,
    top_total.top_10_revenue,
    ROUND(
        100.0 * top_total.top_10_revenue
        / NULLIF(total.total_revenue, 0),
        2
    ) AS top_10_revenue_pct
FROM total
CROSS JOIN top_total;