
from types import SimpleNamespace
from unittest.mock import Mock

import pytest

import app.analytics_service as service

from app.schemas import SQLDraft


def test_successful_generation_is_executed(monkeypatch):

    draft = SQLDraft(
        status="success",
        sql="SELECT SUM(revenue) FROM analytics.sales",
        message="Calculates total revenue.",
        assumptions=[],
    )

    generation = SimpleNamespace(draft=draft)

    mock_generate = Mock(return_value=generation)

    expected_result = object()

    mock_execute = Mock(
        return_value=expected_result
    )

    monkeypatch.setattr(
        service,
        "generate_sql_draft",
        mock_generate,
    )

    monkeypatch.setattr(
        service,
        "execute_sql",
        mock_execute,
    )

    result = service.run_analytics(
        "What is total revenue?"
    )

    mock_execute.assert_called_once_with(draft.sql)

    assert result.query_result is expected_result


@pytest.mark.parametrize(
    "status",
    [
        "clarification_required",
        "unsupported",
    ],
)
def test_non_success_response_does_not_execute(
    monkeypatch,
    status,
):

    draft = SQLDraft(
        status=status,
        sql=None,
        message="Example non-success response.",
        assumptions=[],
    )

    mock_generate = Mock(
        return_value=SimpleNamespace(draft=draft)
    )

    mock_execute = Mock()

    monkeypatch.setattr(
        service,
        "generate_sql_draft",
        mock_generate,
    )

    monkeypatch.setattr(
        service,
        "execute_sql",
        mock_execute,
    )

    result = service.run_analytics(
        "Example business question"
    )

    assert result.query_result is None

    mock_execute.assert_not_called()
