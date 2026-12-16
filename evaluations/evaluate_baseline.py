
import json

from collections import Counter

from app.analytics_context import load_analytics_context
from app.config import PROJECT_ROOT
from app.query_executor import (
    QueryExecutionError,
    execute_sql,
)
from app.sql_validator import SQLValidationError

from evaluations.result_comparator import compare_results


GOLDEN_PATH = (
    PROJECT_ROOT / "evaluations" / "golden_dataset.json"
)

BASELINE_PATH = (
    PROJECT_ROOT
    / "evaluations"
    / "runs"
    / "zero_shot_drafts.json"
)

REPORT_PATH = (
    PROJECT_ROOT
    / "evaluations"
    / "runs"
    / "execution_evaluation.json"
)


def main() -> None:

    golden = json.loads(
        GOLDEN_PATH.read_text(encoding="utf-8-sig")
    )

    baseline = json.loads(
        BASELINE_PATH.read_text(encoding="utf-8-sig")
    )

    context = load_analytics_context()

    if baseline["context_fingerprint"] != context.fingerprint:
        raise ValueError(
            "Baseline context does not match current context."
        )

    golden_cases = {
        case["question_id"]: case
        for case in golden["cases"]
    }

    baseline_records = {
        record["question_id"]: record
        for record in baseline["records"]
    }

    if (
        len(golden_cases) != len(golden["cases"])
        or len(baseline_records) != len(baseline["records"])
        or set(golden_cases) != set(baseline_records)
    ):
        raise ValueError(
            "Golden and baseline question IDs do not match."
        )

    # Verify that the saved drafts correspond to the same questions.
    for question_id, case in golden_cases.items():

        saved_question = baseline_records[question_id]["question"]

        if saved_question.strip() != case["question"].strip():
            raise ValueError(
                f"Baseline question mismatch: {question_id}"
            )

    records = []
    counts = Counter()

    print(f"Evaluating {len(golden_cases)} golden questions.")
    print("No OpenAI requests will be made.\n")

    for question_id, case in golden_cases.items():

        generated = baseline_records[question_id]
        response = generated.get("response", {})

        record = {
            "question_id": question_id,
            "question": case["question"],
            "executed": False,
            "validation_passed": False,
            "generation_metrics": generated.get("metrics"),
        }

        if (
            response.get("status") != "success"
            or not response.get("sql")
        ):
            record["status"] = "no_draft"

        else:

            try:
                actual = execute_sql(response["sql"])

                record["executed"] = True
                record["validation_passed"] = True

                record["status"] = compare_results(
                    case["expected_result"],
                    actual,
                )

                record["validated_sql"] = actual.sql
                record["actual_columns"] = actual.columns
                record["actual_row_count"] = actual.row_count

                record["expected_row_count"] = len(
                    case["expected_result"]
                )

                record["execution_seconds"] = (
                    actual.execution_seconds
                )

                record["truncated"] = actual.truncated

                # Retain a small sample for diagnosing mismatches.
                record["expected_sample"] = (
                    case["expected_result"][:3]
                )

                record["actual_sample"] = actual.rows[:3]

            except SQLValidationError as exc:
                record["status"] = "validation_error"
                record["error"] = str(exc)

            except QueryExecutionError as exc:
                record["validation_passed"] = True
                record["status"] = "execution_error"
                record["error"] = str(exc)

        counts[record["status"]] += 1
        records.append(record)

        print(f"{question_id}: {record['status'].upper()}")

    total = len(records)

    validated = sum(
        record["validation_passed"]
        for record in records
    )

    executed = sum(
        record["executed"]
        for record in records
    )

    matched = counts["match"]

    summary = {
        "total_questions": total,
        "validation_rate": 100 * validated / total,
        "execution_success_rate": 100 * executed / total,
        "execution_accuracy": 100 * matched / total,
        "status_counts": dict(counts),
    }

    report = {
        "evaluation_type": "zero_shot_execution",
        "context_fingerprint": context.fingerprint,
        "summary": summary,
        "records": records,
    }

    REPORT_PATH.parent.mkdir(
        parents=True,
        exist_ok=True,
    )

    REPORT_PATH.write_text(
        json.dumps(
            report,
            indent=2,
            default=str,
        ),
        encoding="utf-8",
    )

    print("\nEvaluation summary")

    print(f"Total questions: {total}")
    print(f"Validation rate: {summary['validation_rate']:.2f}%")
    print(
        f"Execution success rate: "
        f"{summary['execution_success_rate']:.2f}%"
    )
    print(
        f"Execution accuracy: "
        f"{summary['execution_accuracy']:.2f}%"
    )

    print("\nResult categories:")

    for status, count in sorted(counts.items()):
        print(f"{status}: {count}")

    print(f"\nReport saved to: {REPORT_PATH}")


if __name__ == "__main__":
    main()
