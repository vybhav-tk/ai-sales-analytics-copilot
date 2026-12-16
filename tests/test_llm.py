
from decimal import Decimal
from types import SimpleNamespace
from unittest.mock import MagicMock

import openai
import pytest

import app.llm as llm


@pytest.fixture
def mock_client(monkeypatch):
    """Replace configuration and OpenAI with test doubles."""

    config = SimpleNamespace(
        model="gpt-6-luna",
        api_key="test-key",
    )

    monkeypatch.setattr(
        llm,
        "load_llm_config",
        lambda: config,
    )

    client = MagicMock()

    client.__enter__.return_value = client

    client.responses.create.return_value = SimpleNamespace(
        model="gpt-6-luna",
        status="completed",
        output_text="Gross profit is revenue minus COGS.",
        usage=SimpleNamespace(
            input_tokens=26,
            output_tokens=26,
            total_tokens=52,
        ),
    )

    monkeypatch.setattr(
        llm,
        "OpenAI",
        lambda **kwargs: client,
    )

    return client


def test_estimate_cost():
    cost = llm.estimate_cost("gpt-6-luna", 26, 26)

    assert cost == Decimal("0.0000156")


def test_unknown_model_pricing():
    cost = llm.estimate_cost("unknown-model", 26, 26)

    assert cost is None


def test_generate_text_success(mock_client):
    result = llm.generate_text("What is gross profit?")

    assert result.text == "Gross profit is revenue minus COGS."
    assert result.model == "gpt-6-luna"
    assert result.input_tokens == 26
    assert result.output_tokens == 26
    assert result.total_tokens == 52
    assert result.latency_seconds >= 0

    assert result.estimated_cost_usd == Decimal("0.0000156")

    mock_client.responses.create.assert_called_once_with(
        model="gpt-6-luna",
        instructions="You are a concise technical assistant.",
        input="What is gross profit?",
        reasoning={"effort": "none"},
        max_output_tokens=256,
        store=False,
    )


def test_missing_usage(mock_client):
    mock_client.responses.create.return_value.usage = None

    result = llm.generate_text("Explain revenue.")

    assert result.input_tokens is None
    assert result.output_tokens is None
    assert result.total_tokens is None
    assert result.estimated_cost_usd is None


def test_incomplete_response(mock_client):
    mock_client.responses.create.return_value.status = "incomplete"

    with pytest.raises(llm.LLMError, match="incomplete"):
        llm.generate_text("Explain revenue.")


def test_empty_prompt(mock_client):
    with pytest.raises(ValueError, match="Prompt cannot be empty"):
        llm.generate_text("   ")

    mock_client.responses.create.assert_not_called()


def test_api_timeout(mock_client):
    mock_client.responses.create.side_effect = (
        openai.APITimeoutError(request=MagicMock())
    )

    with pytest.raises(llm.LLMError, match="timed out"):
        llm.generate_text("Explain revenue.")
