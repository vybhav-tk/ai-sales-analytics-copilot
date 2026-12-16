
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from app.query_executor import QueryResult


NUMERIC_TOLERANCE = Decimal("0.01")


def values_match(expected, actual) -> bool:
    """Compare individual database result values."""

    if expected is None or actual is None:
        return expected is None and actual is None

    if isinstance(actual, bool):
        return isinstance(expected, bool) and expected == actual

    if isinstance(actual, (int, float, Decimal)):

        if isinstance(expected, bool):
            return False

        try:
            expected_number = Decimal(str(expected))
            actual_number = Decimal(str(actual))

        except (InvalidOperation, ValueError):
            return False

        if (
            not expected_number.is_finite()
            or not actual_number.is_finite()
        ):
            return False

        # Integer identifiers and counts require exact equality.
        if isinstance(actual, int):
            return expected_number == actual_number

        return (
            abs(expected_number - actual_number)
            <= NUMERIC_TOLERANCE
        )

    if isinstance(actual, (date, datetime)):
        return expected == actual.isoformat()

    return expected == actual


def rows_match(expected, actual) -> bool:
    """Compare two rows without silently ignoring columns."""

    if len(expected) != len(actual):
        return False

    return all(
        values_match(expected_value, actual_value)
        for expected_value, actual_value
        in zip(expected, actual)
    )


def unordered_rows_match(expected_rows, actual_rows) -> bool:
    """Compare rows independently of their ordering."""

    remaining = list(actual_rows)

    for expected_row in expected_rows:

        for index, actual_row in enumerate(remaining):

            if rows_match(expected_row, actual_row):
                remaining.pop(index)
                break

        else:
            return False

    return not remaining


def compare_results(
    expected_result: list,
    actual: QueryResult,
) -> str:
    """Compare a frozen golden result with a database result."""

    if not isinstance(expected_result, list):
        raise ValueError("Expected result must be a list.")

    if actual.truncated:
        return "truncated"

    if len(expected_result) != actual.row_count:
        return "row_count_mismatch"

    if not expected_result:
        return "match"

    actual_rows = list(actual.rows)

    if isinstance(expected_result[0], dict):

        expected_columns = list(expected_result[0].keys())

        for row in expected_result:

            if (
                not isinstance(row, dict)
                or set(row.keys()) != set(expected_columns)
            ):
                raise ValueError(
                    "Inconsistent golden result columns."
                )

        if len(expected_columns) != len(actual.columns):
            return "column_count_mismatch"

        expected_rows = [
            tuple(row[column] for column in expected_columns)
            for row in expected_result
        ]

        # Align by column name when all labels match.
        # Otherwise, compare columns in their original positions.
        if set(expected_columns) == set(actual.columns):

            indexes = [
                actual.columns.index(column)
                for column in expected_columns
            ]

            actual_rows = [
                tuple(row[index] for index in indexes)
                for row in actual_rows
            ]

    else:

        if not all(
            isinstance(row, (list, tuple))
            for row in expected_result
        ):
            raise ValueError(
                "Unsupported golden result row format."
            )

        expected_rows = [
            tuple(row)
            for row in expected_result
        ]

        if any(
            len(row) != len(actual.columns)
            for row in expected_rows
        ):
            return "column_count_mismatch"

    if all(
        rows_match(expected_row, actual_row)
        for expected_row, actual_row
        in zip(expected_rows, actual_rows)
    ):
        return "match"

    if unordered_rows_match(expected_rows, actual_rows):
        return "order_mismatch"

    return "value_mismatch"
