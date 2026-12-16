
import json

from decimal import Decimal
from unittest.mock import Mock

import pytest

import app.text_to_sql as text_to_sql

from app.analytics_context import AnalyticsContext
from app.llm import LLMResult
from app.schemas import SQLDraft
from app.structured_llm import StructuredLLMResult

from evaluations.generate_draft_baseline import load_questions


@pytest.fixture
def mock_generation(monkeypatch):

    context = AnalyticsContext(
        schema_context="Table: analytics.sales",
        business_context="Revenue means SUM(revenue).",
        fingerprint="test-fingerprint",
    )

    draft = SQLDraft(
        status="success",
        sql="SELECT SUM(revenue) FROM analytics.sales;",
        message="Calculates total revenue.",
        assumptions=[],
    )

    metrics = LLMResult(
        text=draft.model_dump_json(),
        model="gpt-6-luna",
        latency_seconds=0.5,
        input_tokens=100,
        output_tokens=20,
        total_tokens=120,
        estimated_cost_usd=Decimal("0.000020"),
    )

    mock_draft = Mock(
        return_value=StructuredLLMResult(
            data=draft,
            metrics=metrics,
        )
    )

    mock_context_loader = Mock(
        return_value=context
    )

    monkeypatch.setattr(
        text_to_sql,
        "draft_sql",
        mock_draft,
    )

    monkeypatch.setattr(
        text_to_sql,
        "load_analytics_context",
        mock_context_loader,
    )

    return context, mock_draft, mock_context_loader


def test_generate_sql_draft_with_context(mock_generation):

    context, mock_draft, mock_loader = mock_generation

    result = text_to_sql.generate_sql_draft(
        "  What is total revenue?  ",
        context=context,
    )

    assert result.question == "What is total revenue?"
    assert result.draft.status == "success"
    assert result.context_fingerprint == context.fingerprint

    mock_loader.assert_not_called()

    mock_draft.assert_called_once_with(
        "What is total revenue?",
        schema_context=context.schema_context,
        business_context=context.business_context,
    )


def test_generate_sql_draft_default_context(mock_generation):

    context, mock_draft, mock_loader = mock_generation

    result = text_to_sql.generate_sql_draft(
        "What is total revenue?"
    )

    mock_loader.assert_called_once_with()
    mock_draft.assert_called_once()

    assert result.context_fingerprint == context.fingerprint


@pytest.mark.parametrize(
    "question",
    [
        "   ",
        "a" * 2001,
    ],
)
def test_invalid_question(mock_generation, question):

    _, mock_draft, mock_loader = mock_generation

    with pytest.raises(ValueError):
        text_to_sql.generate_sql_draft(question)

    mock_loader.assert_not_called()
    mock_draft.assert_not_called()


def test_generation_record(mock_generation):

    result = text_to_sql.generate_sql_draft(
        "What is total revenue?"
    )

    record = result.to_record()

    assert record["response"]["status"] == "success"
    assert record["metrics"]["total_tokens"] == 120
    assert record["metrics"]["estimated_cost_usd"] == "0.000020"

    assert "schema_context" not in record
    assert "business_context" not in record

    # Verify the record is JSON-serializable.
    json.dumps(record)


def test_load_questions_excludes_reference_answers(tmp_path):

    path = tmp_path / "golden.json"

    path.write_text(
        json.dumps({
            "cases": [
                {
                    "question_id": "Q01",
                    "question": "Total revenue?",
                    "reference_sql": "SELECT SECRET_REFERENCE;",
                    "expected_result": [{"revenue": 123}],
                },
                {
                    "question_id": "Q02",
                    "question_text": "Total gross profit?",
                    "expected_result": [{"profit": 456}],
                },
            ],
        }),
        encoding="utf-8",
    )

    assert load_questions(path) == [
        ("Q01", "Total revenue?"),
        ("Q02", "Total gross profit?"),
    ]


def test_duplicate_question_id(tmp_path):

    path = tmp_path / "golden.json"

    path.write_text(
        json.dumps({
            "cases": [
                {
                    "question_id": "Q01",
                    "question": "First question",
                },
                {
                    "question_id": "Q01",
                    "question": "Second question",
                },
            ],
        }),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="Duplicate question ID"):
        load_questions(path)


def test_missing_question(tmp_path):

    path = tmp_path / "golden.json"

    path.write_text(
        json.dumps({
            "cases": [
                {
                    "question_id": "Q01",
                },
            ],
        }),
        encoding="utf-8",
    )

    with pytest.raises(ValueError, match="Missing natural language"):
        load_questions(path)
