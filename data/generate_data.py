import csv
from pathlib import Path

import numpy as np
from faker import Faker


# ============================================
# CONFIGURATION
# ============================================

SEED = 42

NUM_DISTRIBUTORS = 100
NUM_PRODUCTS = 200
PRODUCTS_PER_DISTRIBUTOR = 50

SNAPSHOT_DATE = "2025-12-31"

OUTPUT_DIR = Path(__file__).resolve().parent / "generated"


# Region, state, city
LOCATIONS = [
    ("North", "Delhi", "New Delhi"),
    ("North", "Rajasthan", "Jaipur"),
    ("South", "Karnataka", "Bengaluru"),
    ("South", "Tamil Nadu", "Chennai"),
    ("East", "West Bengal", "Kolkata"),
    ("East", "Odisha", "Bhubaneswar"),
    ("West", "Maharashtra", "Mumbai"),
    ("West", "Gujarat", "Ahmedabad"),
    ("Central", "Madhya Pradesh", "Bhopal"),
    ("Central", "Chhattisgarh", "Raipur"),
    ("Northeast", "Assam", "Guwahati"),
    ("Northeast", "Meghalaya", "Shillong"),
]


# Category, product types, minimum and maximum price in INR
CATEGORIES = [
    (
        "Personal Care",
        ["Shampoo", "Soap", "Face Wash", "Toothpaste"],
        80,
        500,
    ),
    (
        "Food",
        ["Rice", "Biscuits", "Noodles", "Snacks"],
        30,
        250,
    ),
    (
        "Beverages",
        ["Juice", "Tea", "Coffee", "Soft Drink"],
        20,
        180,
    ),
    (
        "Household Care",
        ["Detergent", "Floor Cleaner", "Dishwash", "Disinfectant"],
        70,
        450,
    ),
    (
        "Packaged Goods",
        ["Tissues", "Foil", "Storage Bags", "Paper Cups"],
        40,
        300,
    ),
]


# ============================================
# UTILITY FUNCTIONS
# ============================================

def format_money(paise: int) -> str:
    """Convert integer paise into a decimal currency string."""

    return f"{paise // 100}.{paise % 100:02d}"


def write_csv(filename, rows):
    """Write a list of dictionaries to a CSV file."""

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

    path = OUTPUT_DIR / filename

    with path.open(
        mode="w",
        newline="",
        encoding="utf-8",
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=list(rows[0].keys()),
            lineterminator="\n",
        )

        writer.writeheader()
        writer.writerows(rows)

    print(f"{filename}: {len(rows):,} rows generated")


# ============================================
# GENERATE DISTRIBUTORS
# ============================================

def generate_distributors(fake):

    rows = []

    for distributor_id in range(1, NUM_DISTRIBUTORS + 1):

        region, state, city = LOCATIONS[
            (distributor_id - 1) % len(LOCATIONS)
        ]

        company_name = fake.company()[:115]

        rows.append({
            "distributor_id": distributor_id,
            "distributor_code": f"DIST{distributor_id:03d}",
            "distributor_name": (
                f"{company_name} Distribution {distributor_id:03d}"
            ),
            "region": region,
            "state": state,
            "city": city,
        })

    return rows


# ============================================
# GENERATE PRODUCTS
# ============================================

def generate_products(rng):

    rows = []

    products_per_category = NUM_PRODUCTS // len(CATEGORIES)

    for category, product_types, min_price, max_price in CATEGORIES:

        for index in range(products_per_category):

            product_id = len(rows) + 1

            product_type = product_types[
                index % len(product_types)
            ]

            variant = index // len(product_types) + 1

            price_paise = int(
                rng.integers(
                    min_price * 100,
                    max_price * 100 + 1,
                )
            )

            cost_percentage = int(
                rng.integers(55, 86)
            )

            cost_paise = (
                price_paise * cost_percentage // 100
            )

            rows.append({
                "product_id": product_id,
                "sku": f"SKU{product_id:04d}",
                "product_name": (
                    f"{product_type} - Variant {variant:02d}"
                ),
                "category": category,
                "standard_price": format_money(price_paise),
                "standard_cost": format_money(cost_paise),
            })

    return rows


# ============================================
# GENERATE INVENTORY
# ============================================

def generate_inventory(rng, distributors, products):

    rows = []

    # SKU001 equivalent is stocked by all distributors.
    shared_product_id = products[0]["product_id"]

    remaining_product_ids = [
        product["product_id"]
        for product in products[1:]
    ]

    for distributor in distributors:

        selected_products = rng.choice(
            remaining_product_ids,
            size=PRODUCTS_PER_DISTRIBUTOR - 1,
            replace=False,
        ).tolist()

        product_ids = [
            shared_product_id,
            *sorted(selected_products),
        ]

        for product_id in product_ids:

            reorder_level = int(
                rng.integers(15, 81)
            )

            stock_quantity = int(
                rng.integers(0, 251)
            )

            # Guarantee an out-of-stock example.
            if len(rows) == 0:
                stock_quantity = 0

            # Guarantee a stock-at-reorder-level example.
            elif len(rows) == 1:
                stock_quantity = reorder_level

            rows.append({
                "distributor_id": distributor["distributor_id"],
                "product_id": product_id,
                "snapshot_date": SNAPSHOT_DATE,
                "stock_quantity": stock_quantity,
                "reorder_level": reorder_level,
            })

    return rows


# ============================================
# DATA VALIDATION
# ============================================

def validate_master_data(distributors, products, inventory):

    assert len(distributors) == NUM_DISTRIBUTORS

    assert len(products) == NUM_PRODUCTS

    assert len(inventory) == (
        NUM_DISTRIBUTORS * PRODUCTS_PER_DISTRIBUTOR
    )

    distributor_ids = {
        row["distributor_id"]
        for row in distributors
    }

    product_ids = {
        row["product_id"]
        for row in products
    }

    inventory_keys = {
        (row["distributor_id"], row["product_id"])
        for row in inventory
    }

    assert len(distributor_ids) == NUM_DISTRIBUTORS
    assert len(product_ids) == NUM_PRODUCTS

    assert len(inventory_keys) == len(inventory)

    assert all(
        row["distributor_id"] in distributor_ids
        and row["product_id"] in product_ids
        for row in inventory
    )

    assert all(
        row["stock_quantity"] >= 0
        and row["reorder_level"] >= 0
        for row in inventory
    )

    print("Master data validation passed.")


# ============================================
# MAIN EXECUTION
# ============================================

def main():

    rng = np.random.default_rng(SEED)

    fake = Faker("en_IN")
    fake.seed_instance(SEED)

    distributors = generate_distributors(fake)

    products = generate_products(rng)

    inventory = generate_inventory(
        rng,
        distributors,
        products,
    )

    validate_master_data(
        distributors,
        products,
        inventory,
    )

    write_csv("distributors.csv", distributors)

    write_csv("products.csv", products)

    write_csv("inventory.csv", inventory)

    low_stock_count = sum(
        row["stock_quantity"] <= row["reorder_level"]
        for row in inventory
    )

    print(f"Low-stock combinations: {low_stock_count:,}")

    print(f"\nOutput directory: {OUTPUT_DIR}")

    print("Master data generation completed.")


if __name__ == "__main__":
    main()