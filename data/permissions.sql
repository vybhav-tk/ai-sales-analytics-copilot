-- ============================================
-- Explicit table-level reader permissions
-- ============================================

REVOKE ALL PRIVILEGES ON TABLE
    analytics.distributors,
    analytics.products,
    analytics.sales,
    analytics.inventory,
    analytics.sales_targets
FROM PUBLIC, copilot_reader;


GRANT SELECT ON TABLE
    analytics.distributors,
    analytics.products,
    analytics.sales,
    analytics.inventory,
    analytics.sales_targets
TO copilot_reader;