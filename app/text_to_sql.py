
import argparse
import json

from dataclasses import dataclass
from typing import Any

from app.analytics_context import (
    AnalyticsContext,
    ContextError,
    load_analytics_context,
)
from app.llm import LLMError, LLMResult
from app.schemas import SQLDraft
from app.sql_prompt import PROMPT_VERSION, draft_sql


@dataclass(frozen=True)
class SQLGenerationResult:
    """An unvalidated SQL draft and generation metadata."""

    question: str
    draft: SQLDraft
    metrics: LLMResult
    context_fingerprint: str
    prompt_version: str

    def to_record(self) -> dict[str, Any]:
        """Convert the generation result into a JSON-safe record."""

        cost = self.metrics.estimated_cost_usd

        return {
            "question": self.question,
            "response": self.draft.model_dump(mode="json"),
            "prompt_version": self.prompt_version,
            "context_fingerprint": self.context_fingerprint,
            "metrics": {
                "model": self.metrics.model,
                "latency_seconds": self.metrics.latency_seconds,
                "input_tokens": self.metrics.input_tokens,
                "output_tokens": self.metrics.output_tokens,
                "total_tokens": self.metrics.total_tokens,
                "estimated_cost_usd": (
                    str(cost) if cost is not None else None
                ),
            },
        }


def generate_sql_draft(
    question: str,
    *,
    context: AnalyticsContext | None = None,
) -> SQLGenerationResult:
    """Generate SQL using the actual analytics context."""

    question = question.strip()

    if not question:
        raise ValueError("Question cannot be empty.")

    if len(question) > 2000:
        raise ValueError(
            "Question cannot exceed 2000 characters."
        )

    if context is None:
        context = load_analytics_context()

    result = draft_sql(
        question,
        schema_context=context.schema_context,
        business_context=context.business_context,
    )

    return SQLGenerationResult(
        question=question,
        draft=result.data,
        metrics=result.metrics,
        context_fingerprint=context.fingerprint,
        prompt_version=PROMPT_VERSION,
    )


def main() -> None:
    """Generate a SQL draft from a command-line question."""

    parser = argparse.ArgumentParser(
        description="Generate unvalidated analytics SQL drafts."
    )

    parser.add_argument(
        "question",
        help="Natural language business question.",
    )

    args = parser.parse_args()

    try:
        result = generate_sql_draft(args.question)

    except (LLMError, ContextError, ValueError) as exc:
        print(f"SQL generation failed: {exc}")
        raise SystemExit(1) from None

    print("SQL generation request completed.")
    print("\nGeneration result:")

    print(
        json.dumps(
            result.to_record(),
            indent=2,
        )
    )

    print("\nWARNING: Generated SQL has not been validated.")
    print("No SQL query was executed.")


if __name__ == "__main__":
    main()
