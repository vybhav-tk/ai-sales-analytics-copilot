
import json

from collections import Counter
from pathlib import Path

from app.analytics_context import (
    ContextError,
    load_analytics_context,
)
from app.config import PROJECT_ROOT
from app.llm import LLMError
from app.text_to_sql import generate_sql_draft


GOLDEN_PATH = (
    PROJECT_ROOT / "evaluations" / "golden_dataset.json"
)

OUTPUT_PATH = (
    PROJECT_ROOT
    / "evaluations"
    / "runs"
    / "zero_shot_drafts.json"
)


def load_questions(path: Path) -> list[tuple[str, str]]:
    """Extract question IDs and questions without reference answers."""

    payload = json.loads(
        path.read_text(encoding="utf-8-sig")
    )

    if not isinstance(payload, dict):
        raise ValueError("Invalid golden dataset format.")

    cases = payload.get("cases")

    if not isinstance(cases, list) or not cases:
        raise ValueError("Golden dataset contains no cases.")

    questions = []
    seen_ids = set()

    for case in cases:

        if not isinstance(case, dict):
            raise ValueError("Invalid golden dataset case.")

        question_id = case.get("question_id")

        question = case.get("question")

        if question is None:
            question = case.get("question_text")

        if (
            not isinstance(question_id, str)
            or not question_id.strip()
        ):
            raise ValueError("Invalid question ID.")

        question_id = question_id.strip()

        if not isinstance(question, str) or not question.strip():
            raise ValueError(
                f"Missing natural language question: {question_id}"
            )

        if question_id in seen_ids:
            raise ValueError(
                f"Duplicate question ID: {question_id}"
            )

        seen_ids.add(question_id)

        questions.append(
            (question_id, question.strip())
        )

    return questions


def main() -> None:

    if OUTPUT_PATH.exists():
        print("Baseline draft file already exists.")
        print(f"Path: {OUTPUT_PATH}")
        print("Preserve or rename the existing file before rerunning.")
        raise SystemExit(1)

    try:
        questions = load_questions(GOLDEN_PATH)
        context = load_analytics_context()

        OUTPUT_PATH.parent.mkdir(
            parents=True,
            exist_ok=True,
        )

    except (OSError, ValueError, ContextError) as exc:
        print(f"Baseline setup failed: {exc}")
        raise SystemExit(1) from None

    records = []
    counts = Counter()

    print(f"Questions loaded: {len(questions)}")
    print(f"Context fingerprint: {context.fingerprint}")

    for question_id, question in questions:

        print(f"\nGenerating {question_id}...")

        try:
            result = generate_sql_draft(
                question,
                context=context,
            )

            record = result.to_record()
            record["question_id"] = question_id

            records.append(record)

            counts[result.draft.status] += 1

            print(f"Status: {result.draft.status}")
            print(f"Tokens: {result.metrics.total_tokens}")

        except (LLMError, ValueError) as exc:
            counts["error"] += 1

            records.append({
                "question_id": question_id,
                "question": question,
                "error": str(exc),
            })

            print(f"Generation failed: {exc}")

    output = {
        "evaluation_type": "zero_shot_generation_only",
        "context_fingerprint": context.fingerprint,
        "total_questions": len(questions),
        "status_counts": dict(counts),
        "records": records,
    }

    try:
        with OUTPUT_PATH.open(
            "x",
            encoding="utf-8",
        ) as file:

            json.dump(
                output,
                file,
                indent=2,
            )

            file.write("\n")

    except OSError as exc:
        print(f"Unable to save baseline: {exc}")
        raise SystemExit(1) from None

    print("\nBaseline generation completed.")

    for status, count in sorted(counts.items()):
        print(f"{status}: {count}")

    print(f"\nSaved to: {OUTPUT_PATH}")
    print("No generated SQL was executed.")
    print("Execution accuracy has not been measured.")

    if counts["error"] > 0:
        raise SystemExit(1)


if __name__ == "__main__":
    main()
