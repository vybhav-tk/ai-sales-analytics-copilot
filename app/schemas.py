
from typing import Literal

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    field_validator,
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
