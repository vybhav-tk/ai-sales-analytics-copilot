from collections.abc import Iterator
from contextlib import contextmanager
from typing import Any

import psycopg
from psycopg.rows import dict_row

from app.config import load_database_config


@contextmanager
def get_reader_connection() -> Iterator[
    psycopg.Connection[dict[str, Any]]
]:
    config = load_database_config()

    with psycopg.connect(
        host=config.host,
        port=config.port,
        dbname=config.database,
        user=config.user,
        password=config.password,
        connect_timeout=5,
        row_factory=dict_row,
    ) as connection:

        connection.read_only = True

        yield connection


def check_database_connection() -> dict[str, Any]:
    with get_reader_connection() as connection:

        with connection.cursor() as cursor:

            cursor.execute("""
                SELECT
                    current_database() AS database_name,
                    current_user AS database_user,
                    current_setting('server_version')
                        AS server_version,
                    current_setting('transaction_read_only')
                        AS transaction_read_only,
                    current_setting('statement_timeout')
                        AS statement_timeout;
            """)

            result = cursor.fetchone()

            if result is None:
                raise RuntimeError(
                    "Database connectivity check returned no result"
                )

            if result["database_user"] != "copilot_reader":
                raise RuntimeError(
                    "Unexpected database user"
                )

            if result["transaction_read_only"] != "on":
                raise RuntimeError(
                    "Database transaction is not read-only"
                )

            return result


if __name__ == "__main__":
    result = check_database_connection()

    print("Database connection successful!")

    for key, value in result.items():
        print(f"{key}: {value}")