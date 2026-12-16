
from dataclasses import dataclass
from time import perf_counter
from typing import Any

import psycopg

from app.config import load_database_config
from app.sql_validator import validate_sql


MAX_RESULT_ROWS = 200


class QueryExecutionError(RuntimeError):
    """Raised when a validated SQL query cannot be executed."""


@dataclass(frozen=True)
class QueryResult:
    columns: tuple[str, ...]
    rows: tuple[tuple[Any, ...], ...]
    truncated: bool
    execution_seconds: float
    sql: str

    @property
    def row_count(self) -> int:
        return len(self.rows)


def execute_sql(
    sql: str,
    *,
    max_rows: int = MAX_RESULT_ROWS,
) -> QueryResult:
    """Validate and execute an analytics query securely."""

    if not 1 <= max_rows <= MAX_RESULT_ROWS:
        raise ValueError(
            f"Row limit must be between 1 and {MAX_RESULT_ROWS}."
        )

    # Validate SQL before opening the database connection.
    validated = validate_sql(sql)

    config = load_database_config()

    if config.user != "copilot_reader":
        raise QueryExecutionError(
            "Queries must use the copilot_reader role."
        )

    start_time = perf_counter()

    try:
        with psycopg.connect(
            host=config.host,
            port=config.port,
            dbname=config.database,
            user=config.user,
            password=config.password,
            connect_timeout=5,
            autocommit=False,
        ) as connection:

            # Configure the transaction using trusted SQL.
            with connection.cursor() as cursor:

                cursor.execute(
                    "SET TRANSACTION READ ONLY"
                )

                cursor.execute(
                    "SET LOCAL statement_timeout = '5s'"
                )

                cursor.execute(
                    "SET LOCAL lock_timeout = '1s'"
                )

                cursor.execute(
                    "SET LOCAL search_path = pg_catalog"
                )

                # Verify the effective database security settings.
                cursor.execute(
                    """
                    SELECT
                        current_user,
                        current_database(),
                        current_setting('transaction_read_only')
                    """
                )

                database_user, database_name, read_only = (
                    cursor.fetchone()
                )

                if (
                    database_user != "copilot_reader"
                    or database_name != config.database
                    or read_only != "on"
                ):
                    raise QueryExecutionError(
                        "Database security settings are invalid."
                    )

            # Retrieve a bounded result using a server-side cursor.
            with connection.cursor(
                name="copilot_result",
                scrollable=False,
            ) as cursor:

                cursor.execute(validated.sql)

                # Retrieve one extra row to detect truncation.
                records = cursor.fetchmany(max_rows + 1)

                if cursor.description is None:
                    raise QueryExecutionError(
                        "Query did not return a result set."
                    )

                columns = tuple(
                    column.name
                    for column in cursor.description
                )

                truncated = len(records) > max_rows

                rows = tuple(
                    tuple(record)
                    for record in records[:max_rows]
                )

    except psycopg.errors.QueryCanceled:
        raise QueryExecutionError(
            "Query execution timed out."
        ) from None

    except psycopg.errors.LockNotAvailable:
        raise QueryExecutionError(
            "Query exceeded the database lock timeout."
        ) from None

    except psycopg.Error as exc:
        raise QueryExecutionError(
            f"Database query failed (SQLSTATE: {exc.sqlstate})."
        ) from None

    return QueryResult(
        columns=columns,
        rows=rows,
        truncated=truncated,
        execution_seconds=perf_counter() - start_time,
        sql=validated.sql,
    )
