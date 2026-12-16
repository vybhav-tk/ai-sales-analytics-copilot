
import pytest

from app.analytics_context import (
    APPROVED_TABLES,
    ContextError,
    load_analytics_context,
)


@pytest.fixture
def context_files(tmp_path):
    """Create isolated context files for unit tests."""

    data_dir = tmp_path / "data"
    docs_dir = tmp_path / "docs"

    data_dir.mkdir()
    docs_dir.mkdir()

    schema_path = data_dir / "schema.sql"

    schema_path.write_text(
        "CREATE TABLE analytics.sales (revenue NUMERIC);",
        encoding="utf-8-sig",
    )

    business_path = docs_dir / "business_metrics.md"

    business_path.write_text(
        "# Business Metrics\nRevenue means SUM(revenue).",
        encoding="utf-8-sig",
    )

    return tmp_path


def test_load_analytics_context(context_files):

    context = load_analytics_context(context_files)

    assert "CREATE TABLE analytics.sales" in context.schema_context

    assert (
        "Revenue means SUM(revenue)."
        in context.business_context
    )

    assert all(
        table in context.schema_context
        for table in APPROVED_TABLES
    )

    assert "\ufeff" not in context.schema_context

    assert len(context.fingerprint) == 64


def test_context_fingerprint_reproducible(context_files):

    first = load_analytics_context(context_files)
    second = load_analytics_context(context_files)

    assert first.fingerprint == second.fingerprint


def test_context_fingerprint_changes(context_files):

    before = load_analytics_context(context_files)

    business_path = (
        context_files / "docs" / "business_metrics.md"
    )

    business_path.write_text(
        "Gross profit means SUM(gross_profit).",
        encoding="utf-8",
    )

    after = load_analytics_context(context_files)

    assert before.fingerprint != after.fingerprint


@pytest.mark.parametrize(
    "relative_path",
    [
        "data/schema.sql",
        "docs/business_metrics.md",
    ],
)
def test_missing_context_file(context_files, relative_path):

    missing_file = context_files / relative_path

    missing_file.unlink()

    with pytest.raises(ContextError, match="Unable to read"):
        load_analytics_context(context_files)


@pytest.mark.parametrize(
    "relative_path",
    [
        "data/schema.sql",
        "docs/business_metrics.md",
    ],
)
def test_empty_context_file(context_files, relative_path):

    empty_file = context_files / relative_path

    empty_file.write_text(
        "   ",
        encoding="utf-8",
    )

    with pytest.raises(ContextError, match="Context file is empty"):
        load_analytics_context(context_files)


def test_real_project_context():

    context = load_analytics_context()

    assert len(APPROVED_TABLES) == 5

    assert "CREATE TABLE" in context.schema_context.upper()

    assert "revenue" in context.business_context.lower()

    assert len(context.fingerprint) == 64

