
from dataclasses import dataclass

import sqlglot

from sqlglot import exp
from sqlglot.errors import ErrorLevel, SqlglotError
from sqlglot.optimizer.scope import Scope, traverse_scope

from app.analytics_context import APPROVED_TABLES


class SQLValidationError(ValueError):
    """Raised when a SQL draft violates validation policy."""


@dataclass(frozen=True)
class ValidatedSQL:
    sql: str
    tables: tuple[str, ...]


# Conservative AST allowlist for analytical PostgreSQL queries.
ALLOWED_NODE_TYPES = {
    # Query structure
    "Select", "Union", "Intersect", "Except",
    "From", "Join", "Where", "Group", "Having",
    "Order", "Ordered", "Limit", "Offset", "Fetch",
    "With", "CTE", "Subquery", "Distinct",

    # Identifiers and references
    "Table", "TableAlias", "Column", "Identifier",
    "Alias", "Star", "Var",

    # Literals and expressions
    "Literal", "Null", "Boolean", "Paren", "Neg",

    # Comparisons and conditions
    "EQ", "NEQ", "GT", "GTE", "LT", "LTE",
    "And", "Or", "Not", "Is", "In", "Between",
    "Like", "ILike", "Exists",

    # Arithmetic
    "Add", "Sub", "Mul", "Div", "Mod",

    # Aggregations and conditional calculations
    "Sum", "Count", "Avg", "Min", "Max",
    "Round", "Abs", "Floor", "Ceil",
    "Coalesce", "Nullif", "Case", "If",
    "Greatest", "Least", "Filter",

    # Dates and approved casting
    "Cast", "DataType", "DataTypeParam",
    "Date", "Timestamp", "DateTrunc",
    "TimestampTrunc", "Extract", "Interval",

    # Analytical window functions
    "Window", "WindowSpec",
    "RowNumber", "Rank", "DenseRank",
    "Lag", "Lead",
}


ALLOWED_CAST_TYPES = {
    "DATE",
    "TIMESTAMP",
    "TIMESTAMPTZ",
    "INT",
    "BIGINT",
    "SMALLINT",
    "DECIMAL",
    "NUMERIC",
    "FLOAT",
    "DOUBLE",
    "TEXT",
    "VARCHAR",
    "BOOLEAN",
}


def validate_tables(
    query: exp.Expression,
) -> tuple[str, ...]:
    """Resolve actual tables separately from CTE references."""

    approved = set(APPROVED_TABLES)
    referenced_tables = set()
    checked_table_nodes = set()

    for scope in traverse_scope(query):

        for node, source in scope.selected_sources.values():

            if not isinstance(node, exp.Table):
                continue

            checked_table_nodes.add(id(node))

            if not isinstance(node.this, exp.Identifier):
                raise SQLValidationError(
                    "Table-valued functions are not permitted."
                )

            # A CTE reference is not a physical table.
            if isinstance(source, Scope):

                if node.db or node.catalog:
                    raise SQLValidationError(
                        "Invalid qualified CTE reference."
                    )

                continue

            if not isinstance(source, exp.Table):
                raise SQLValidationError(
                    "Unsupported table source."
                )

            if node.catalog:
                raise SQLValidationError(
                    "Catalog-qualified tables are not permitted."
                )

            qualified_name = f"{node.db}.{node.name}"

            if qualified_name not in approved:
                raise SQLValidationError(
                    f"Table not permitted: {qualified_name}"
                )

            referenced_tables.add(qualified_name)

    # Fail closed if any table reference could not be resolved.
    for table in query.find_all(exp.Table):

        if id(table) not in checked_table_nodes:
            raise SQLValidationError(
                "Unresolved table reference."
            )

    if not referenced_tables:
        raise SQLValidationError(
            "Query must reference an approved analytics table."
        )

    return tuple(sorted(referenced_tables))


def validate_sql(sql: str) -> ValidatedSQL:
    """Validate a SQL draft without accessing the database."""

    if not isinstance(sql, str) or not sql.strip():
        raise SQLValidationError("SQL cannot be empty.")

    if len(sql) > 20000:
        raise SQLValidationError(
            "SQL exceeds the permitted length."
        )

    try:
        statements = sqlglot.parse(
            sql,
            read="postgres",
            error_level=ErrorLevel.RAISE,
        )

        if len(statements) != 1 or statements[0] is None:
            raise SQLValidationError(
                "Exactly one SQL statement is permitted."
            )

        query = statements[0]

        if not isinstance(
            query,
            (exp.Select, exp.Union, exp.Intersect, exp.Except),
        ):
            raise SQLValidationError(
                "Only analytical SELECT queries are permitted."
            )

        for node in query.walk():

            node_type = type(node).__name__

            if node_type not in ALLOWED_NODE_TYPES:
                raise SQLValidationError(
                    f"Unsupported SQL feature: {node_type}"
                )

            if isinstance(node, exp.With):

                if node.args.get("recursive"):
                    raise SQLValidationError(
                        "Recursive CTEs are not permitted."
                    )

            if isinstance(node, exp.DataType):

                cast_type = str(node.this).split(".")[-1]

                if cast_type not in ALLOWED_CAST_TYPES:
                    raise SQLValidationError(
                        f"Unsupported SQL data type: {cast_type}"
                    )

        tables = validate_tables(query)

        # Serialize the inspected tree rather than forwarding
        # the original, untrusted SQL string.
        normalized_sql = query.sql(
            dialect="postgres",
            comments=False,
            unsupported_level=ErrorLevel.RAISE,
        )

        return ValidatedSQL(
            sql=normalized_sql,
            tables=tables,
        )

    except (SqlglotError, RecursionError):
        raise SQLValidationError(
            "SQL could not be safely parsed or normalized."
        ) from None
