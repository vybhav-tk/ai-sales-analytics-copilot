
from unittest.mock import Mock

import pytest
from pydantic import ValidationError

import app.sql_prompt as sql_prompt
from app.schemas import SQLDraft


@pytest.mark.parametrize(
    "status, sql",
    [
        (
            "success",
            "SELECT SUM(revenue) FROM training.sales_summary;",
        ),
        (
            "clarification_required",
            None,
        ),
        (
            "unsupported",
            None,
        ),
    ],
)
def test_valid_response_contract(status, sql):

    result = SQLDraft(
        status=status,
        sql=sql,
        message="Example response.",
        assumptions=[],
    )

    assert result.status == status
    assert result.sql == sql


@pytest.mark.parametrize(
    "status, sql",
    [
        (
            "success",
            None,
        ),
        (
            "success",
            "   ",
        ),
        (
            "clarification_required",
            "SELECT 1;",
        ),
        (
            "unsupported",
            "DELETE FROM training.sales_summary;",
        ),
    ],
)
def test_invalid_response_contract(status, sql):

    with pytest.raises(ValidationError):
        SQLDraft(
            status=status,
            sql=sql,
            message="Invalid response.",
            assumptions=[],
        )


def test_build_sql_instructions():

    instructions = sql_prompt.build_sql_instructions(
        schema_context="Table: training.sales_summary",
        business_context="Revenue means SUM(revenue).",
    )

    assert "training.sales_summary" in instructions
    assert "Revenue means SUM(revenue)." in instructions
    assert "clarification_required" in instructions
    assert "unsupported" in instructions
    assert "SQL must be null" in instructions
    assert "Never access system catalogs" in instructions


@pytest.mark.parametrize(
    "schema_context, business_context",
    [
        (
            "",
            "Revenue means SUM(revenue).",
        ),
        (
            "Table: training.sales_summary",
            "",
        ),
    ],
)
def test_empty_prompt_context(schema_context, business_context):

    with pytest.raises(ValueError):
        sql_prompt.build_sql_instructions(
            schema_context=schema_context,
            business_context=business_context,
        )


def test_draft_sql_delegates_to_structured_client(monkeypatch):

    expected_result = object()

    mock_generate = Mock(
        return_value=expected_result
    )

    monkeypatch.setattr(
        sql_prompt,
        "generate_structured",
        mock_generate,
    )

    question = "What was total revenue in 2025?"

    result = sql_prompt.draft_sql(
        question,
        schema_context="Table: training.sales_summary",
        business_context="Revenue means SUM(revenue).",
    )

    assert result is expected_result

    mock_generate.assert_called_once()

    arguments = mock_generate.call_args.kwargs

    assert arguments["prompt"] == question
    assert arguments["schema"] is SQLDraft
    assert arguments["max_output_tokens"] == 512
    assert "training.sales_summary" in arguments["instructions"]
