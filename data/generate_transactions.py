import csv
from calendar import monthrange
from collections import defaultdict
from datetime import date
from decimal import Decimal

import numpy as np

from generate_data import (
    OUTPUT_DIR,
    format_money,
    write_csv,
)


# ============================================
# CONFIGURATION
# ============================================

SEED = 43

NUM_SALES = 100_000
NUM_MISSING_TARGETS = 48

MONTHS = [
    date(year, month, 1)
    for year in (2024, 2025)
    for month in range(1, 13)
]

ZERO_SALES_KEY = (1, date(2025, 12, 1))

TIE_MONTH = date(2024, 1, 1)

TIE_KEYS = {
    (2, TIE_MONTH),
    (3, TIE_MONTH),
}

MISSING_TARGET_KEY = (4, date(2025, 12, 1))

ZERO_TARGET_KEY = (5, date(2025, 11, 1))


# ============================================
# READ MASTER DATA
# ============================================

def read_csv(filename):

    with (OUTPUT_DIR / filename).open(
        encoding="utf-8",
        newline="",
    ) as file:

        return list(csv.DictReader(file))


def to_paise(value):

    return int(Decimal(value) * 100)


def load_master_data():

    distributors = read_csv("distributors.csv")
    products = read_csv("products.csv")
    inventory = read_csv("inventory.csv")

    distributor_ids = [
        int(row["distributor_id"])
        for row in distributors
    ]

    prices = {
        int(row["product_id"]): (
            to_paise(row["standard_price"]),
            to_paise(row["standard_cost"]),
        )
        for row in products
    }

    assortments = defaultdict(list)

    for row in inventory:

        distributor_id = int(row["distributor_id"])
        product_id = int(row["product_id"])

        assortments[distributor_id].append(product_id)

    return distributor_ids, prices, assortments


# ============================================
# DEMAND PROBABILITIES
# ============================================

def build_demand_model(rng, distributor_ids):

    seasonality = np.array([
        0.90, 0.85, 1.05, 0.90,
        0.95, 1.00, 1.05, 1.15,
        1.20, 1.50, 1.40, 1.20,
    ])

    month_weights = np.concatenate([
        seasonality,
        seasonality * 1.15,
    ])

    month_probs = (
        month_weights / month_weights.sum()
    )

    base_weights = rng.lognormal(
        mean=0,
        sigma=0.45,
        size=len(distributor_ids),
    )

    performance_change = rng.uniform(
        0.75,
        1.30,
        size=len(distributor_ids),
    )

    # Introduce declining demand for Distributor 6.
    performance_change[
        distributor_ids.index(6)
    ] = 0.40

    weights_2024 = base_weights

    weights_2025 = (
        base_weights * performance_change
    )

    distributor_probs = [
        weights_2024 / weights_2024.sum(),
        weights_2025 / weights_2025.sum(),
    ]

    return month_probs, distributor_probs


# ============================================
# SALES GENERATION
# ============================================

def make_sale(
    distributor_id,
    product_id,
    sale_date,
    quantity,
    price_paise,
    cost_paise,
):

    return {
        "distributor_id": distributor_id,
        "product_id": product_id,
        "sale_date": sale_date.isoformat(),
        "quantity": quantity,
        "unit_selling_price": format_money(price_paise),
        "unit_cost": format_money(cost_paise),
    }


def generate_sales(
    rng,
    distributor_ids,
    prices,
    assortments,
    month_probs,
    distributor_probs,
):

    rows = []

    reserved_keys = TIE_KEYS | {ZERO_SALES_KEY}

    month_indices = rng.choice(
        len(MONTHS),
        size=NUM_SALES - 2,
        p=month_probs,
    )

    for month_index in month_indices:

        month_index = int(month_index)

        month = MONTHS[month_index]

        year_index = month.year - 2024

        distributor_id = int(
            rng.choice(
                distributor_ids,
                p=distributor_probs[year_index],
            )
        )

        while (distributor_id, month) in reserved_keys:

            distributor_id = int(
                rng.choice(
                    distributor_ids,
                    p=distributor_probs[year_index],
                )
            )

        product_id = int(
            rng.choice(assortments[distributor_id])
        )

        max_day = monthrange(
            month.year,
            month.month,
        )[1]

        sale_date = date(
            month.year,
            month.month,
            int(rng.integers(1, max_day + 1)),
        )

        quantity = int(rng.poisson(8)) + 1

        standard_price, standard_cost = prices[product_id]

        price_paise = (
            standard_price
            * int(rng.integers(85, 106))
            // 100
        )

        cost_paise = (
            standard_cost
            * int(rng.integers(95, 106))
            // 100
        )

        rows.append(
            make_sale(
                distributor_id,
                product_id,
                sale_date,
                quantity,
                price_paise,
                cost_paise,
            )
        )

    # Two controlled, identical-revenue sales lines.
    shared_product = 1

    price_paise, cost_paise = prices[shared_product]

    for distributor_id in (2, 3):

        rows.append(
            make_sale(
                distributor_id,
                shared_product,
                date(2024, 1, 15),
                10,
                price_paise,
                cost_paise,
            )
        )

    rows.sort(
        key=lambda row: (
            row["sale_date"],
            row["distributor_id"],
            row["product_id"],
        )
    )

    return rows


# ============================================
# MONTHLY SALES TARGETS
# ============================================

def generate_targets(
    rng,
    distributor_ids,
    prices,
    assortments,
    month_probs,
    distributor_probs,
):

    rows = []

    all_keys = [
        (distributor_id, month)
        for distributor_id in distributor_ids
        for month in MONTHS
    ]

    protected_keys = {
        ZERO_SALES_KEY,
        ZERO_TARGET_KEY,
        MISSING_TARGET_KEY,
    }

    candidates = [
        key
        for key in all_keys
        if key not in protected_keys
    ]

    missing_indices = rng.choice(
        len(candidates),
        size=NUM_MISSING_TARGETS - 1,
        replace=False,
    )

    missing_keys = {MISSING_TARGET_KEY}

    missing_keys.update(
        candidates[int(index)]
        for index in missing_indices
    )

    for dist_index, distributor_id in enumerate(
        distributor_ids
    ):

        average_price = sum(
            prices[product_id][0]
            for product_id in assortments[distributor_id]
        ) / len(assortments[distributor_id])

        for month_index, month in enumerate(MONTHS):

            key = (distributor_id, month)

            if key in missing_keys:
                continue

            year_index = month.year - 2024

            expected_sales_lines = (
                NUM_SALES
                * month_probs[month_index]
                * distributor_probs[year_index][dist_index]
            )

            expected_revenue_paise = (
                expected_sales_lines
                * 9
                * average_price
                * 0.95
            )

            target_factor = float(
                rng.uniform(0.85, 1.20)
            )

            target_paise = max(
                10_000,
                round(
                    expected_revenue_paise
                    * target_factor
                    / 10_000
                ) * 10_000,
            )

            if key == ZERO_TARGET_KEY:
                target_paise = 0

            rows.append({
                "distributor_id": distributor_id,
                "month_start": month.isoformat(),
                "target_revenue": format_money(target_paise),
            })

    return rows


# ============================================
# VALIDATION
# ============================================

def validate_transactions(
    sales,
    targets,
    distributor_ids,
    assortments,
):

    assert len(sales) == NUM_SALES

    assert len(targets) == (
        len(distributor_ids) * len(MONTHS)
        - NUM_MISSING_TARGETS
    )

    valid_pairs = {
        (distributor_id, product_id)
        for distributor_id, product_ids in assortments.items()
        for product_id in product_ids
    }

    monthly_revenue = defaultdict(int)

    for row in sales:

        distributor_id = row["distributor_id"]
        product_id = row["product_id"]

        assert (
            distributor_id,
            product_id,
        ) in valid_pairs

        assert row["quantity"] > 0

        assert to_paise(row["unit_selling_price"]) >= 0
        assert to_paise(row["unit_cost"]) >= 0

        month = date.fromisoformat(
            row["sale_date"]
        ).replace(day=1)

        assert month in MONTHS

        monthly_revenue[
            (distributor_id, month)
        ] += (
            row["quantity"]
            * to_paise(row["unit_selling_price"])
        )

    target_map = {
        (
            row["distributor_id"],
            date.fromisoformat(row["month_start"]),
        ): to_paise(row["target_revenue"])
        for row in targets
    }

    assert len(target_map) == len(targets)

    assert all(
        target >= 0
        for target in target_map.values()
    )

    assert ZERO_SALES_KEY not in monthly_revenue

    assert target_map[ZERO_SALES_KEY] > 0

    assert MISSING_TARGET_KEY not in target_map

    assert target_map[ZERO_TARGET_KEY] == 0

    assert (
        monthly_revenue[(2, TIE_MONTH)]
        == monthly_revenue[(3, TIE_MONTH)]
        > 0
    )

    assert {
        month
        for _, month in monthly_revenue
    } == set(MONTHS)

    print("Transaction data validation passed.")

    print("Controlled zero-sales case verified.")
    print("Controlled missing-target case verified.")
    print("Controlled zero-target case verified.")
    print("Controlled tied-revenue case verified.")


# ============================================
# MAIN EXECUTION
# ============================================

def main():

    rng = np.random.default_rng(SEED)

    (
        distributor_ids,
        prices,
        assortments,
    ) = load_master_data()

    (
        month_probs,
        distributor_probs,
    ) = build_demand_model(
        rng,
        distributor_ids,
    )

    sales = generate_sales(
        rng,
        distributor_ids,
        prices,
        assortments,
        month_probs,
        distributor_probs,
    )

    targets = generate_targets(
        rng,
        distributor_ids,
        prices,
        assortments,
        month_probs,
        distributor_probs,
    )

    validate_transactions(
        sales,
        targets,
        distributor_ids,
        assortments,
    )

    write_csv("sales.csv", sales)

    write_csv("sales_targets.csv", targets)

    print(f"Missing targets: {NUM_MISSING_TARGETS}")

    print("Transaction generation completed.")


if __name__ == "__main__":
    main()