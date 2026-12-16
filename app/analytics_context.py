
from dataclasses import dataclass
from hashlib import sha256
from pathlib import Path

from app.config import PROJECT_ROOT


APPROVED_TABLES = (
    "analytics.distributors",
    "analytics.products",
    "analytics.sales",
    "analytics.inventory",
    "analytics.sales_targets",
)


class ContextError(RuntimeError):
    """Raised when analytics context cannot be loaded."""


@dataclass(frozen=True)
class AnalyticsContext:
    """Trusted schema and business context for SQL generation."""

    schema_context: str
    business_context: str
    fingerprint: str


def read_context_file(path: Path) -> str:
    """Read and validate a required context file."""

    try:
        content = path.read_text(
            encoding="utf-8-sig"
        ).strip()

    except (OSError, UnicodeError):
        raise ContextError(
            f"Unable to read context file: {path.name}"
        ) from None

    if not content:
        raise ContextError(
            f"Context file is empty: {path.name}"
        )

    return content


def load_analytics_context(
    project_root: Path = PROJECT_ROOT,
) -> AnalyticsContext:
    """Load version-controlled schema and business definitions."""

    schema_path = project_root / "data" / "schema.sql"

    business_path = (
        project_root / "docs" / "business_metrics.md"
    )

    schema_definition = read_context_file(schema_path)

    business_definition = read_context_file(business_path)

    approved_tables = "\n".join(
        f"- {table}" for table in APPROVED_TABLES
    )

    schema_context = f"""
Database engine: PostgreSQL

Approved analytics tables:
{approved_tables}

The following SQL file is a reference definition of the
database structure.

Use it only to understand tables, columns, relationships,
constraints and generated columns.

Do not execute or reproduce its DDL statements.

SCHEMA DEFINITION

{schema_definition}
""".strip()

    business_context = business_definition

    fingerprint_content = (
        schema_context + "\0" + business_context
    )

    fingerprint = sha256(
        fingerprint_content.encode("utf-8")
    ).hexdigest()

    return AnalyticsContext(
        schema_context=schema_context,
        business_context=business_context,
        fingerprint=fingerprint,
    )


def main() -> None:
    """Verify the analytics grounding context."""

    try:
        context = load_analytics_context()

    except ContextError as exc:
        print(f"Context loading failed: {exc}")
        raise SystemExit(1) from None

    print("Analytics context loaded successfully.")

    print("\nApproved tables:")

    for table in APPROVED_TABLES:
        print(f"  - {table}")

    print("\nContext statistics:")

    print(
        f"Schema context: "
        f"{len(context.schema_context):,} characters"
    )

    print(
        f"Business context: "
        f"{len(context.business_context):,} characters"
    )

    print(
        f"Total context: "
        f"{len(context.schema_context) + len(context.business_context):,}"
        f" characters"
    )

    print(f"\nContext fingerprint: {context.fingerprint}")

    print("\nNo LLM requests were made.")
    print("No database queries were executed.")


if __name__ == "__main__":
    main()
