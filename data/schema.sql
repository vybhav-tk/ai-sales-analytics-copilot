-- ============================================
-- AI Sales Analytics Copilot
-- Database schema
-- ============================================


-- 1. DISTRIBUTORS DIMENSION

CREATE TABLE analytics.distributors (

    distributor_id INTEGER
        GENERATED ALWAYS AS IDENTITY
        PRIMARY KEY,

    distributor_code VARCHAR(20)
        NOT NULL UNIQUE,

    distributor_name VARCHAR(150)
        NOT NULL,

    region VARCHAR(30)
        NOT NULL
        CHECK (
            region IN (
                'North',
                'South',
                'East',
                'West',
                'Central',
                'Northeast'
            )
        ),

    state VARCHAR(50) NOT NULL,

    city VARCHAR(100) NOT NULL

);


-- 2. PRODUCTS DIMENSION

CREATE TABLE analytics.products (

    product_id INTEGER
        GENERATED ALWAYS AS IDENTITY
        PRIMARY KEY,

    sku VARCHAR(30)
        NOT NULL UNIQUE,

    product_name VARCHAR(150)
        NOT NULL,

    category VARCHAR(60)
        NOT NULL,

    standard_price NUMERIC(12, 2)
        NOT NULL
        CHECK (standard_price >= 0),

    standard_cost NUMERIC(12, 2)
        NOT NULL
        CHECK (standard_cost >= 0)

);


-- 3. SALES FACT

CREATE TABLE analytics.sales (

    sales_id BIGINT
        GENERATED ALWAYS AS IDENTITY
        PRIMARY KEY,

    distributor_id INTEGER
        NOT NULL
        REFERENCES analytics.distributors(distributor_id),

    product_id INTEGER
        NOT NULL
        REFERENCES analytics.products(product_id),

    sale_date DATE NOT NULL,

    quantity INTEGER
        NOT NULL
        CHECK (quantity > 0),

    unit_selling_price NUMERIC(12, 2)
        NOT NULL
        CHECK (unit_selling_price >= 0),

    unit_cost NUMERIC(12, 2)
        NOT NULL
        CHECK (unit_cost >= 0),

    revenue NUMERIC(18, 2)
        GENERATED ALWAYS AS (
            quantity * unit_selling_price
        ) STORED,

    cogs NUMERIC(18, 2)
        GENERATED ALWAYS AS (
            quantity * unit_cost
        ) STORED,

    gross_profit NUMERIC(18, 2)
        GENERATED ALWAYS AS (
            quantity * (unit_selling_price - unit_cost)
        ) STORED

);


-- 4. INVENTORY SNAPSHOT FACT

CREATE TABLE analytics.inventory (

    distributor_id INTEGER
        NOT NULL
        REFERENCES analytics.distributors(distributor_id),

    product_id INTEGER
        NOT NULL
        REFERENCES analytics.products(product_id),

    snapshot_date DATE NOT NULL,

    stock_quantity INTEGER
        NOT NULL
        CHECK (stock_quantity >= 0),

    reorder_level INTEGER
        NOT NULL
        CHECK (reorder_level >= 0),

    PRIMARY KEY (
        distributor_id,
        product_id
    )

);


-- 5. MONTHLY SALES TARGET FACT

CREATE TABLE analytics.sales_targets (

    distributor_id INTEGER
        NOT NULL
        REFERENCES analytics.distributors(distributor_id),

    month_start DATE
        NOT NULL
        CHECK (
            EXTRACT(DAY FROM month_start) = 1
        ),

    target_revenue NUMERIC(18, 2)
        NOT NULL
        CHECK (target_revenue >= 0),

    PRIMARY KEY (
        distributor_id,
        month_start
    )

);


-- ============================================
-- INDEXES
-- ============================================

CREATE INDEX idx_sales_date
    ON analytics.sales(sale_date);

CREATE INDEX idx_sales_distributor_date
    ON analytics.sales(distributor_id, sale_date);

CREATE INDEX idx_sales_product_date
    ON analytics.sales(product_id, sale_date);

CREATE INDEX idx_inventory_product
    ON analytics.inventory(product_id);

CREATE INDEX idx_sales_targets_month
    ON analytics.sales_targets(month_start);


-- ============================================
-- BUSINESS METADATA
-- ============================================

COMMENT ON TABLE analytics.distributors IS
    'Distributor dimension. One row per distributor.';

COMMENT ON TABLE analytics.products IS
    'Product dimension. One row per product SKU.';

COMMENT ON TABLE analytics.sales IS
    'Transaction fact. One row per sales line. Monetary values in INR.';

COMMENT ON TABLE analytics.inventory IS
    'Inventory snapshot fact. One row per stocked distributor-product combination.';

COMMENT ON TABLE analytics.sales_targets IS
    'Monthly revenue target fact. One row per distributor per month. Missing rows indicate missing targets.';

COMMENT ON COLUMN analytics.sales.revenue IS
    'Quantity multiplied by actual unit selling price.';

COMMENT ON COLUMN analytics.sales.cogs IS
    'Quantity multiplied by historical unit cost.';

COMMENT ON COLUMN analytics.sales.gross_profit IS
    'Revenue minus cost of goods sold.';

COMMENT ON COLUMN analytics.inventory.snapshot_date IS
    'Date at which the inventory position was measured.';