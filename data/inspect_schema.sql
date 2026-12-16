
-- Inspect approved analytics tables.
SELECT
    table_name,
    COUNT(*) AS column_count
FROM information_schema.columns
WHERE table_schema = 'analytics'
  AND table_name IN (
      'distributors',
      'products',
      'sales',
      'inventory',
      'sales_targets'
  )
GROUP BY table_name
ORDER BY table_name;


-- Inspect column names and types.
SELECT
    table_name,
    column_name,
    data_type,
    is_nullable,
    is_generated
FROM information_schema.columns
WHERE table_schema = 'analytics'
  AND table_name IN (
      'distributors',
      'products',
      'sales',
      'inventory',
      'sales_targets'
  )
ORDER BY
    table_name,
    ordinal_position;
