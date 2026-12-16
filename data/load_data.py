from getpass import getpass
from pathlib import Path
from time import perf_counter

import psycopg
from psycopg import sql

from app.config import load_database_config


# ============================================
# CONFIGURATION
# ============================================

DATA_DIR = Path(__file__).resolve().parent / "generated"

BLOCK_SIZE = 64 * 1024

ADMIN_USER = "copilot_admin"

EXPECTED_DATABASE = "sales_copilot"


# Table name, CSV columns, expected number of records.
TABLE_SPECS = [
    (
        "distributors",
        (
            "distributor_id",
            "distributor_code",
            "distributor_name",
            "region",
            "state",
            "city",
        ),
        100,
    ),
    (
        "products",
        (
            "product_id",
            "sku",
            "product_name",
            "category",
            "standard_price",
            "standard_cost",
        ),
        200,
    ),
    (
        "sales",
        (
            "distributor_id",
            "product_id",
            "sale_date",
            "quantity",
            "unit_selling_price",
            "unit_cost",
        ),
        100_000,
    ),
    (
        "inventory",
        (
            "distributor_id",
            "product_id",
            "snapshot_date",
            "stock_quantity",
            "reorder_level",
        ),
        5_000,
    ),
    (
        "sales_targets",
        (
            "distributor_id",
            "month_start",
            "target_revenue",
        ),
        2_352,
    ),
]


# ============================================
# VALIDATE SOURCE FILES
# ============================================

def validate_source_files():

    for table_name, _, _ in TABLE_SPECS:

        path = DATA_DIR / f"{table_name}.csv"

        if not path.is_file():

            raise FileNotFoundError(
                f"Required CSV file not found: {path}"
            )

    print("All source CSV files found.")


# ============================================
# TABLE ROW COUNTS
# ============================================

def get_table_count(cursor, table_name):

    query = sql.SQL(
        "SELECT COUNT(*) FROM {}"
    ).format(
        sql.Identifier("analytics", table_name)
    )

    cursor.execute(query)

    return cursor.fetchone()[0]


# ============================================
# PREVENT DUPLICATE LOADING
# ============================================

def ensure_empty_tables(cursor):

    tables = sql.SQL(", ").join(
        sql.Identifier("analytics", table_name)
        for table_name, _, _ in TABLE_SPECS
    )

    cursor.execute(
        sql.SQL(
            "LOCK TABLE {} IN ACCESS EXCLUSIVE MODE"
        ).format(tables)
    )

    for table_name, _, _ in TABLE_SPECS:

        if get_table_count(cursor, table_name) != 0:

            raise RuntimeError(
                f"Refusing to load: {table_name} "
                "already contains data."
            )

    print("All destination tables are empty.")


# ============================================
# COPY CSV INTO POSTGRESQL
# ============================================

def copy_table(cursor, table_name, columns):

    path = DATA_DIR / f"{table_name}.csv"

    statement = sql.SQL("""
        COPY {} ({})
        FROM STDIN
        WITH (
            FORMAT CSV,
            HEADER MATCH,
            ENCODING 'UTF8'
        )
    """).format(

        sql.Identifier("analytics", table_name),

        sql.SQL(", ").join(
            sql.Identifier(column)
            for column in columns
        ),
    )

    with path.open("rb") as file:

        with cursor.copy(statement) as copy:

            while chunk := file.read(BLOCK_SIZE):

                copy.write(chunk)


# ============================================
# SYNCHRONIZE DIMENSION IDENTITY SEQUENCES
# ============================================

def reset_identity(cursor, table_name, id_column):

    cursor.execute(
        sql.SQL("""
            SELECT COALESCE(MAX({}), 0) + 1
            FROM {}
        """).format(
            sql.Identifier(id_column),
            sql.Identifier("analytics", table_name),
        )
    )

    next_id = cursor.fetchone()[0]

    cursor.execute(
        sql.SQL("""
            ALTER TABLE {}
            ALTER COLUMN {}
            RESTART WITH {}
        """).format(
            sql.Identifier("analytics", table_name),
            sql.Identifier(id_column),
            sql.Literal(next_id),
        )
    )


# ============================================
# MAIN EXECUTION
# ============================================

def main():

    validate_source_files()

    config = load_database_config()

    if (
        config.database != EXPECTED_DATABASE
        or config.host not in {
            "localhost",
            "127.0.0.1",
            "::1",
        }
        or config.port != 5432
    ):

        raise RuntimeError(
            "Unexpected destination. "
            "Only the local sales_copilot database is allowed."
        )

    admin_password = getpass(
        "Enter copilot_admin database password: "
    )

    start_time = perf_counter()

    loaded_counts = {}

    with psycopg.connect(
        host=config.host,
        port=config.port,
        dbname=config.database,
        user=ADMIN_USER,
        password=admin_password,
        connect_timeout=5,
    ) as connection:

        with connection.cursor() as cursor:

            cursor.execute(
                "SELECT current_user, current_database()"
            )

            if cursor.fetchone() != (
                ADMIN_USER,
                EXPECTED_DATABASE,
            ):

                raise RuntimeError(
                    "Unexpected database identity"
                )

            cursor.execute(
                "SET LOCAL lock_timeout = '5s'"
            )

            ensure_empty_tables(cursor)

            for table_name, columns, expected_count in TABLE_SPECS:

                print(f"Loading {table_name}...")

                copy_table(
                    cursor,
                    table_name,
                    columns,
                )

                actual_count = get_table_count(
                    cursor,
                    table_name,
                )

                if actual_count != expected_count:

                    raise RuntimeError(
                        f"Row count mismatch for {table_name}: "
                        f"expected {expected_count}, "
                        f"received {actual_count}"
                    )

                loaded_counts[table_name] = actual_count

            reset_identity(
                cursor,
                "distributors",
                "distributor_id",
            )

            reset_identity(
                cursor,
                "products",
                "product_id",
            )

    elapsed_time = perf_counter() - start_time

    print("\nData loading successfully committed.")

    for table_name, count in loaded_counts.items():

        print(f"{table_name}: {count:,} rows")

    print(
        f"Total records loaded: "
        f"{sum(loaded_counts.values()):,}"
    )

    print(f"Elapsed time: {elapsed_time:.2f} seconds")


if __name__ == "__main__":
    main()