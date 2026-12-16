
from dataclasses import dataclass
from typing import Generic, TypeVar

from pydantic import BaseModel, ValidationError

from app.llm import (
    LLMError,
    LLMResult,
    ReasoningEffort,
    generate_text,
)
from app.schemas import MetricExplanation


T = TypeVar("T", bound=BaseModel)


@dataclass(frozen=True)
class StructuredLLMResult(Generic[T]):
    """Validated model output and request metrics."""

    data: T
    metrics: LLMResult


def generate_structured(
    prompt: str,
    schema: type[T],
    *,
    instructions: str = "You are a concise technical assistant.",
    reasoning_effort: ReasoningEffort = "none",
    max_output_tokens: int = 256,
) -> StructuredLLMResult[T]:
    """Generate and validate a structured LLM response."""

    result = generate_text(
        prompt,
        instructions=instructions,
        reasoning_effort=reasoning_effort,
        max_output_tokens=max_output_tokens,
        response_schema=schema,
    )

    try:
        validated_data = schema.model_validate_json(
            result.text
        )

    except ValidationError:
        raise LLMError(
            "LLM output failed schema validation."
        ) from None

    return StructuredLLMResult(
        data=validated_data,
        metrics=result,
    )


def main() -> None:
    try:
        result = generate_structured(
            prompt="Explain the gross profit margin metric.",
            schema=MetricExplanation,
            instructions=(
                "You are a business analytics assistant. "
                "Provide concise and accurate metric definitions. "
                "Express percentage formulas using multiplication "
                "by 100."
            ),
        )

    except (LLMError, ValueError) as exc:
        print(f"Structured request failed: {exc}")
        raise SystemExit(1) from None

    print("Structured LLM request successful!")

    print("\nValidated JSON:")
    print(result.data.model_dump_json(indent=2))

    print("\nPython object type:")
    print(type(result.data).__name__)

    print("\nIndividual fields:")

    print(f"Metric: {result.data.metric}")
    print(f"Definition: {result.data.definition}")
    print(f"Formula: {result.data.formula}")
    print(f"Unit: {result.data.unit}")

    print("\nRequest metrics:")
    print(f"Model: {result.metrics.model}")
    print(f"Latency: {result.metrics.latency_seconds:.2f}s")
    print(f"Input tokens: {result.metrics.input_tokens}")
    print(f"Output tokens: {result.metrics.output_tokens}")
    print(f"Total tokens: {result.metrics.total_tokens}")

    cost = result.metrics.estimated_cost_usd

    if cost is not None:
        print(f"Estimated cost: ${cost:.8f}")


if __name__ == "__main__":
    main()
