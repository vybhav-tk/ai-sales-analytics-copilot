# Business Metrics and Semantic Rules

## Dataset Context

- All business data is synthetic.
- Currency: INR.
- Sales history: 2024-01-01 to 2025-12-31.
- Business reference date: 2026-01-01.
- Inventory snapshot date: 2025-12-31.

## Metric Definitions

- Revenue: SUM(sales.revenue)
- Units sold: SUM(sales.quantity)
- COGS: SUM(sales.cogs)
- Gross profit: SUM(sales.gross_profit)
- Gross profit margin:
  100 * SUM(gross_profit) / NULLIF(SUM(revenue), 0)
- Target achievement:
  100 * actual_revenue / NULLIF(target_revenue, 0)
- Low stock: stock_quantity <= reorder_level
- Year-over-year growth:
  100 * (current_revenue - prior_revenue)
  / NULLIF(prior_revenue, 0)

## Date Rules

- Last month means December 2025.
- Last 12 completed months means January–December 2025.
- Last completed year means 2025.
- When no period is specified for general sales totals,
  use the full available sales history.
- Clarify unspecified target comparison periods.

## Aggregation Rules

- Aggregate sales to distributor-month grain before
  joining monthly sales targets.
- Do not average sales-line profit margins.
- Missing targets must not be treated as zero targets.
- Include zero-sales distributors with positive targets.
- Target achievement is undefined for zero targets.
- Regional target achievement must use the same eligible
  distributor-month combinations for both actual revenue
  and target revenue.
- Eligible distributor-month combinations have a positive target.
- Include eligible distributors with zero sales by treating their
  actual revenue as zero.
- Calculate matched actual revenue by summing actual revenue
  for eligible distributor-month combinations only.
- Calculate matched target revenue by summing their positive targets.
- Regional target achievement is:
  100 * matched_actual_revenue / NULLIF(matched_target_revenue, 0)
- Total actual revenue includes all sales, even when a target
  is missing or zero. Report this separately from matched actual revenue.
- Never use total actual revenue as the numerator when calculating
  matched regional target achievement.
- Report missing and zero-target coverage separately.
- Current inventory refers to the single stored snapshot.
- Use stable identifiers to break ties when exactly N
  ranked results are requested.
- Clarify ambiguous requests such as "best performance"
  when no performance metric is specified.