import json
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path

from app.database import get_reader_connection


EVALUATIONS_DIR = Path(__file__).resolve().parent

REFERENCE_FILE = (
    EVALUATIONS_DIR / "reference_queries.sql"
)

OUTPUT_FILE = (
    EVALUATIONS_DIR / "golden_dataset.json"
)


def load_reference_cases():

    cases = []

    current_case = None
    sql_lines = []

    lines = REFERENCE_FILE.read_text(
        encoding="utf-8"
    ).splitlines()

    for line in lines:

        if line.startswith("-- case: "):

            if current_case is not None:

                current_case["expected_sql"] = (
                    "\n".join(sql_lines).strip()
                )

                cases.append(current_case)

            metadata = line.removeprefix("-- case: ")

            question_id, category, difficulty, question = [
                value.strip()
                for value in metadata.split("|", 3)
            ]

            current_case = {
                "question_id": question_id,
                "question": question,
                "category": category,
                "difficulty": difficulty,
                "expected_behavior": "query",
            }

            sql_lines = []

        elif current_case is not None:

            sql_lines.append(line)

    if current_case is not None:

        current_case["expected_sql"] = (
            "\n".join(sql_lines).strip()
        )

        cases.append(current_case)

    if (
        len(cases) != 12
        or len({case["question_id"] for case in cases}) != 12
        or any(not case["expected_sql"] for case in cases)
    ):

        raise ValueError(
            "Expected exactly 12 unique reference cases"
        )

    return cases


def serialize_value(value):

    if isinstance(value, Decimal):

        return str(value)

    if isinstance(value, (date, datetime)):

        return value.isoformat()

    raise TypeError(
        f"Unsupported JSON value: {type(value).__name__}"
    )


def verify_known_results(cases):

    results = {
        case["question_id"]: case["expected_result"]
        for case in cases
    }

    # Cross-check against previously executed profile.sql.
    top_region = results["Q03"][0]

    assert top_region["region"] == "Central"

    assert top_region["total_revenue"] == Decimal(
        "34344545.37"
    )

    expected_margins = {
        "Personal Care": Decimal("25.66"),
        "Household Care": Decimal("28.42"),
        "Food": Decimal("27.54"),
        "Packaged Goods": Decimal("26.52"),
        "Beverages": Decimal("27.76"),
    }

    actual_margins = {
        row["category"]: row["gross_margin_pct"]
        for row in results["Q04"]
    }

    assert actual_margins == expected_margins

    assert results["Q12"][0]["total_revenue"] == Decimal(
        "162507046.29"
    )

    # Zero-sales distributor with a positive target.
    assert any(
        row["distributor_code"] == "DIST001"
        and row["actual_revenue"] == 0
        and row["target_revenue"] > 0
        for row in results["Q06"]
    )

    print("Known-result cross-checks passed.")


def main():

    if OUTPUT_FILE.exists():

        raise FileExistsError(
            "Golden dataset already exists. "
            "Review the existing baseline before regenerating."
        )

    cases = load_reference_cases()

    with get_reader_connection() as connection:

        for case in cases:

            rows = connection.execute(
                case["expected_sql"]
            ).fetchall()

            case["expected_result"] = rows

            print(
                f"Captured {case['question_id']}: "
                f"{len(rows)} result rows"
            )

    verify_known_results(cases)

    dataset = {
        "business_reference_date": "2026-01-01",
        "cases": cases,
    }

    OUTPUT_FILE.write_text(
        json.dumps(
            dataset,
            indent=2,
            ensure_ascii=False,
            default=serialize_value,
        ),
        encoding="utf-8",
    )

    print(f"\nGolden dataset created: {OUTPUT_FILE}")

    print(f"Total cases: {len(cases)}")


if __name__ == "__main__":
    main()