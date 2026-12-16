
from typing import Literal, Self

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
    model_validator,
)


class MetricExplanation(BaseModel):
    """Structured explanation of a business metric."""

    model_config = ConfigDict(
        extra="forbid",
        strict=True,
    )

    metric: str = Field(
        description="Name of the business metric."
    )

    definition: str = Field(
        description="Concise explanation of the metric."
    )

    formula: str = Field(
        description="Formula used to calculate the metric."
    )

    unit: Literal[
        "currency",
        "percentage",
        "count",
        "ratio",
    ] = Field(
        description="Measurement unit of the metric."
    )

    @field_validator("metric", "definition", "formula")
    @classmethod
    def validate_non_empty(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Field cannot be empty.")

        return value


class SQLDraft(BaseModel):
    """Structured response from the sales analytics copilot."""

    model_config = ConfigDict(
        extra="forbid",
        strict=True,
    )

    status: Literal[
        "success",
        "clarification_required",
        "unsupported",
    ] = Field(
        description="Outcome of interpreting the user question."
    )

    sql: str | None = Field(
        description=(
            "PostgreSQL query when status is success. "
            "Must be null otherwise."
        )
    )

    message: str = Field(
        description=(
            "Concise query explanation, clarification question, "
            "or reason the request is unsupported."
        )
    )

    assumptions: list[str] = Field(
        description=(
            "Business assumptions applied to the question. "
            "Use an empty list if none are needed."
        )
    )

    @field_validator("message")
    @classmethod
    def validate_message(cls, value: str) -> str:
        value = value.strip()

        if not value:
            raise ValueError("Message cannot be empty.")

        return value

    @field_validator("sql")
    @classmethod
    def validate_sql(cls, value: str | None) -> str | None:

        if value is None:
            return None

        value = value.strip()

        if not value:
            raise ValueError("SQL cannot be empty.")

        return value

    @model_validator(mode="after")
    def validate_response_contract(self) -> Self:
        """Enforce consistency between status and SQL."""

        if self.status == "success":

            if self.sql is None:
                raise ValueError(
                    "A successful response must contain SQL."
                )

        elif self.sql is not None:
            raise ValueError(
                "Non-success responses must not contain SQL."
            )

        return self
