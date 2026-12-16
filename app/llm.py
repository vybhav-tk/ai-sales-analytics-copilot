
from time import perf_counter

from openai import OpenAI

from app.config import load_llm_config


def test_llm_connection() -> None:
    """Verify OpenAI connectivity without using business data."""

    config = load_llm_config()

    with OpenAI(
        api_key=config.api_key,
        timeout=30.0,
        max_retries=0,
    ) as client:

        start_time = perf_counter()

        response = client.responses.create(
            model=config.model,
            instructions="You are a concise technical assistant.",
            input=(
                "Explain read-only database access "
                "in one sentence."
            ),
            reasoning={"effort": "none"},
            max_output_tokens=128,
            store=False,
        )

        elapsed_time = perf_counter() - start_time

    if (
        response.status != "completed"
        or not response.output_text.strip()
    ):
        raise RuntimeError(
            f"LLM request did not complete successfully: "
            f"{response.status}"
        )

    print("OpenAI API connection successful!")
    print(f"Requested model: {config.model}")
    print(f"Response model: {response.model}")
    print(f"Status: {response.status}")
    print(f"Latency: {elapsed_time:.2f} seconds")

    print("\nModel response:")
    print(response.output_text)

    if response.usage is not None:
        print("\nToken usage:")
        print(f"Input tokens: {response.usage.input_tokens}")
        print(f"Output tokens: {response.usage.output_tokens}")
        print(f"Total tokens: {response.usage.total_tokens}")


if __name__ == "__main__":
    test_llm_connection()
