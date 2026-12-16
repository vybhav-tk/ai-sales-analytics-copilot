
from dataclasses import dataclass
from decimal import Decimal
from time import perf_counter
from typing import Literal

import openai
from openai import OpenAI
from pydantic import BaseModel

from app.config import load_llm_config


# Standard uncached text pricing in USD per million tokens.
# Update these rates when provider pricing changes.
MODEL_PRICING = {
    "gpt-6-luna": (
        Decimal("0.10"),
        Decimal("0.50"),
    ),
}


ReasoningEffort = Literal["none", "low", "medium", "high"]


class LLMError(RuntimeError):
    """Application-level error for LLM request failures."""


class LLMRefusalError(LLMError):
    """The model refused to fulfill the request."""


@dataclass(frozen=True)
class LLMResult:
    text: str
    model: str
    latency_seconds: float
    input_tokens: int | None
    output_tokens: int | None
    total_tokens: int | None
    estimated_cost_usd: Decimal | None


def estimate_cost(
    model: str,
    input_tokens: int,
    output_tokens: int,
) -> Decimal | None:
    """Estimate standard uncached token costs in USD."""

    if input_tokens < 0 or output_tokens < 0:
        raise ValueError("Token counts cannot be negative.")

    pricing = MODEL_PRICING.get(model)

    if pricing is None:
        return None

    input_rate, output_rate = pricing

    return (
        input_tokens * input_rate
        + output_tokens * output_rate
    ) / Decimal("1000000")


def generate_text(
    prompt: str,
    *,
    instructions: str = "You are a concise technical assistant.",
    reasoning_effort: ReasoningEffort = "none",
    max_output_tokens: int = 256,
    response_schema: type[BaseModel] | None = None,
) -> LLMResult:
    """Generate text and capture request performance metrics.

    Optionally constrain the output using a Pydantic schema.
    """

    # Validate request parameters.
    if not prompt.strip():
        raise ValueError("Prompt cannot be empty.")

    if not 1 <= max_output_tokens <= 4096:
        raise ValueError("Output token limit must be 1-4096.")

    if reasoning_effort not in ("none", "low", "medium", "high"):
        raise ValueError("Unsupported reasoning effort.")

    config = load_llm_config()

    # Configure optional structured output.
    request_options = {}

    if response_schema is not None:
        request_options["text"] = {
            "format": {
                "type": "json_schema",
                "name": response_schema.__name__,
                "schema": response_schema.model_json_schema(),
                "strict": True,
            }
        }

    start_time = perf_counter()

    # Execute the OpenAI API request.
    try:
        with OpenAI(
            api_key=config.api_key,
            timeout=30.0,
            max_retries=1,
        ) as client:

            response = client.responses.create(
                model=config.model,
                instructions=instructions,
                input=prompt,
                reasoning={"effort": reasoning_effort},
                max_output_tokens=max_output_tokens,
                store=False,
                **request_options,
            )

    # Handle provider-specific exceptions.
    except openai.APITimeoutError:
        raise LLMError(
            "OpenAI request timed out."
        ) from None

    except openai.APIConnectionError:
        raise LLMError(
            "Unable to connect to OpenAI."
        ) from None

    except openai.AuthenticationError:
        raise LLMError(
            "Invalid OpenAI API credentials."
        ) from None

    except openai.PermissionDeniedError:
        raise LLMError(
            "OpenAI API permission denied."
        ) from None

    except openai.RateLimitError:
        raise LLMError(
            "OpenAI rate limit or API quota exceeded."
        ) from None

    except openai.APIStatusError as exc:
        raise LLMError(
            f"OpenAI API returned HTTP {exc.status_code}."
        ) from None

    except openai.APIError:
        raise LLMError(
            "An OpenAI API error occurred."
        ) from None

    latency = perf_counter() - start_time

    # Reject incomplete or unsuccessful responses.
    if response.status != "completed":
        raise LLMError(
            f"LLM response status: {response.status}."
        )

    # Detect refusals in structured responses.
    if response_schema is not None:
        for item in response.output:

            if item.type != "message":
                continue

            for content in item.content:

                if content.type == "refusal":
                    raise LLMRefusalError(
                        "The model refused to fulfill the request."
                    )

    # Extract the generated text.
    output = response.output_text.strip()

    if not output:
        raise LLMError("LLM returned no text.")

    # Extract token usage and estimate request cost.
    usage = response.usage

    if usage is not None:
        input_tokens = usage.input_tokens
        output_tokens = usage.output_tokens
        total_tokens = usage.total_tokens

        cost = estimate_cost(
            response.model,
            input_tokens,
            output_tokens,
        )

    else:
        input_tokens = None
        output_tokens = None
        total_tokens = None
        cost = None

    # Return the response and request metrics.
    return LLMResult(
        text=output,
        model=response.model,
        latency_seconds=latency,
        input_tokens=input_tokens,
        output_tokens=output_tokens,
        total_tokens=total_tokens,
        estimated_cost_usd=cost,
    )


def main() -> None:
    """Run a standalone test of the LLM client."""

    try:
        result = generate_text(
            "What is the difference between "
            "revenue and gross profit?"
        )

    except (LLMError, ValueError) as exc:
        print(f"LLM request failed: {exc}")
        raise SystemExit(1) from None

    print("LLM request completed successfully.")
    print(f"Model: {result.model}")

    print("\nResponse:")
    print(result.text)

    print("\nRequest metrics:")
    print(f"Latency: {result.latency_seconds:.2f} seconds")
    print(f"Input tokens: {result.input_tokens}")
    print(f"Output tokens: {result.output_tokens}")
    print(f"Total tokens: {result.total_tokens}")

    if result.estimated_cost_usd is not None:
        print(
            f"Estimated cost: "
            f"${result.estimated_cost_usd:.8f}"
        )

    else:
        print("Estimated cost: unavailable")


if __name__ == "__main__":
    main()
