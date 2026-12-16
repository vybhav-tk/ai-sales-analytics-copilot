from decimal import Decimal

import pandas as pd
import streamlit as st

from app.analytics_context import ContextError
from app.analytics_service import run_analytics
from app.llm import LLMError
from app.query_executor import QueryExecutionError
from app.sql_validator import SQLValidationError


st.set_page_config(
    page_title="Sales Analytics Copilot",
    page_icon="📊",
    layout="wide",
)


def display_value(value):
    """Preserve the precision of database decimal values."""
    if isinstance(value, Decimal):
        return str(value)

    return value


def build_dataframe(query_result):
    """Convert database results into a displayable table."""
    columns = list(query_result.columns)

    # Avoid duplicate column names in the display layer.
    if len(set(columns)) != len(columns):
        columns = [
            f"{column}_{index + 1}"
            for index, column in enumerate(columns)
        ]

    rows = [
        [display_value(value) for value in row]
        for row in query_result.rows
    ]

    return pd.DataFrame(rows, columns=columns)


def display_result(result):
    """Render a completed analytics request."""

    generation = result.generation
    draft = generation.draft
    metrics = generation.metrics
    query_result = result.query_result

    st.divider()

    st.subheader("Question")
    st.text(generation.question)

    if draft.status == "clarification_required":
        st.info("More information is required.")
        st.text(draft.message)
        st.caption("No SQL query was executed.")

    elif draft.status == "unsupported":
        st.warning("This request is not supported.")
        st.text(draft.message)
        st.caption("No SQL query was executed.")

    elif draft.status == "success" and query_result is not None:
        st.success("Query executed successfully.")

        st.subheader("Query interpretation")
        st.text(draft.message)

        st.subheader("Results")

        if query_result.row_count == 0:
            st.info("No matching records were found.")

        else:
            dataframe = build_dataframe(query_result)

            st.dataframe(
                dataframe,
                width="stretch",
                hide_index=True,
            )

        st.caption(
            f"{query_result.row_count} result row(s) returned."
        )

        if query_result.truncated:
            st.warning(
                "The result exceeded the display limit. "
                "Only the permitted number of rows is shown."
            )

        with st.expander("Validated SQL"):
            st.code(
                query_result.sql,
                language="sql",
            )

    else:
        st.error("The request returned an unexpected result.")

    if draft.assumptions:
        with st.expander("Business assumptions"):
            for assumption in draft.assumptions:
                st.text(assumption)

    with st.expander("Request metrics"):
        st.text(f"Model: {metrics.model}")

        col1, col2, col3, col4 = st.columns(4)

        col1.metric(
            "LLM latency",
            f"{metrics.latency_seconds:.2f}s",
        )

        col2.metric(
            "Database execution",
            (
                f"{query_result.execution_seconds:.3f}s"
                if query_result is not None
                else "Not executed"
            ),
        )

        col3.metric(
            "Total tokens",
            (
                str(metrics.total_tokens)
                if metrics.total_tokens is not None
                else "N/A"
            ),
        )

        col4.metric(
            "Estimated API cost",
            (
                f"${metrics.estimated_cost_usd:.8f}"
                if metrics.estimated_cost_usd is not None
                else "N/A"
            ),
        )

        st.caption(
            f"Prompt version: {generation.prompt_version}"
        )


# --------------------------------------------------
# Application header
# --------------------------------------------------

st.title("AI-Powered Sales Analytics Copilot")

st.caption(
    "Ask business questions in natural language "
    "and analyze sales, profitability, inventory "
    "and distributor performance."
)

with st.sidebar:
    st.header("Dataset")

    st.write("**Data:** Synthetic sales and distribution data")
    st.write("**Currency:** INR")
    st.write("**Sales history:** 2024–2025")
    st.write("**Reference date:** 1 January 2026")
    st.write("**Sales records:** 100,000")

    st.divider()

    st.header("Example questions")

    st.write(
        "- What was the total revenue in 2025?\n"
        "- Show the top 5 distributors by revenue in 2025.\n"
        "- What is the monthly revenue trend for 2025?\n"
        "- Which products have low stock?"
    )

    st.divider()

    st.write("**Database access:** Read-only")
    st.write("**Query timeout:** 5 seconds")
    st.write("**Maximum result rows:** 200")


# --------------------------------------------------
# Session state
# --------------------------------------------------

if "last_result" not in st.session_state:
    st.session_state.last_result = None

if "request_error" not in st.session_state:
    st.session_state.request_error = None


# --------------------------------------------------
# Business question form
# --------------------------------------------------

with st.form("analytics_question_form"):

    question = st.text_area(
        "Enter your business question",
        placeholder="What was the total revenue in 2025?",
        height=120,
        max_chars=2000,
    )

    submitted = st.form_submit_button(
        "Analyze",
        type="primary",
    )


# --------------------------------------------------
# Analytics execution
# --------------------------------------------------

if submitted:

    st.session_state.last_result = None
    st.session_state.request_error = None

    if not question.strip():
        st.session_state.request_error = (
            "Please enter a business question."
        )

    else:

        with st.spinner(
            "Generating, validating and executing the query..."
        ):
            try:
                st.session_state.last_result = run_analytics(
                    question.strip()
                )

            except SQLValidationError:
                st.session_state.request_error = (
                    "The generated SQL did not satisfy "
                    "the application's security policy."
                )

            except QueryExecutionError:
                st.session_state.request_error = (
                    "The database query could not be completed. "
                    "Try rephrasing your question."
                )

            except LLMError:
                st.session_state.request_error = (
                    "The AI request could not be completed. "
                    "Please try again."
                )

            except ContextError:
                st.session_state.request_error = (
                    "The analytics context could not be loaded."
                )

            except ValueError:
                st.session_state.request_error = (
                    "The request contains invalid input."
                )


# --------------------------------------------------
# Render the latest result
# --------------------------------------------------

if st.session_state.request_error:
    st.error(st.session_state.request_error)

if st.session_state.last_result is not None:
    display_result(st.session_state.last_result)