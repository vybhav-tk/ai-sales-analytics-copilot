
import argparse
import json

from dataclasses import dataclass

from app.analytics_context import ContextError
from app.llm import LLMError
from app.query_executor import (
    QueryExecutionError,
    QueryResult,
    execute_sql,
)
from app.sql_validator import SQLValidationError
from app.text_to_sql import (
    SQLGenerationResult,
    generate_sql_draft,
)


@dataclass(frozen=True)
class AnalyticsResult:
    generation: SQLGenerationResult
    query_result: QueryResult | None


def run_analytics(question: str) -> AnalyticsResult:
    """Generate, validate and execute an analytics query."""

    generation = generate_sql_draft(question)

    # Never execute unsuccessful generation responses.
    if generation.draft.status != "success":
        return AnalyticsResult(
            generation=generation,
            query_result=None,
        )

    sql = generation.draft.sql

    if sql is None:
        raise SQLValidationError(
            "Successful generation did not contain SQL."
        )

    query_result = execute_sql(sql)

    return AnalyticsResult(
        generation=generation,
        query_result=query_result,
    )


def main() -> None:

    parser = argparse.ArgumentParser(
        description="AI-powered sales analytics copilot."
    )

    parser.add_argument(
        "question",
        help="Natural language analytics question.",
    )

    args = parser.parse_args()

    try:
        result = run_analytics(args.question)

    except (
        LLMError,
        ContextError,
        SQLValidationError,
        QueryExecutionError,
        ValueError,
    ) as exc:
        print(f"Analytics request failed: {exc}")
        raise SystemExit(1) from None

    draft = result.generation.draft

    print("\nQuestion:")
    print(result.generation.question)

    print(f"\nStatus: {draft.status}")

    print("\nMessage:")
    print(draft.message)

    if result.query_result is None:
        print("\nNo SQL query was executed.")
        return

    query = result.query_result

    print("\nValidated SQL:")
    print(query.sql)

    print("\nDatabase results:")

    print(
        json.dumps(
            {
                "columns": query.columns,
                "rows": query.rows,
                "row_count": query.row_count,
                "truncated": query.truncated,
            },
            indent=2,
            default=str,
        )
    )

    print("\nPerformance metrics:")

    print(
        f"LLM latency: "
        f"{result.generation.metrics.latency_seconds:.2f}s"
    )

    print(
        f"Database execution: "
        f"{query.execution_seconds:.3f}s"
    )

    print(
        f"Total tokens: "
        f"{result.generation.metrics.total_tokens}"
    )

    cost = result.generation.metrics.estimated_cost_usd

    if cost is not None:
        print(f"Estimated API cost: ${cost:.8f}")


if __name__ == "__main__":
    main()
