import asyncio
import csv
import logging
from pathlib import Path
from typing import Any, Dict, List

from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
)

from app.services.expense_parser import parse_expense
from app.services.expense_classifier import classify_expense


PROJECT_ROOT = Path(__file__).resolve().parents[1]
INPUT_PATH = PROJECT_ROOT / "data" / "raw" / "test_dataset_categories.csv"
OUTPUT_CSV = PROJECT_ROOT / "data" / "processed" / "eval_results.csv"
OUTPUT_REPORT = PROJECT_ROOT / "data" / "processed" / "classification_report.txt"

logger = logging.getLogger(__name__)


async def evaluate() -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
    )

    if not INPUT_PATH.exists():
        raise FileNotFoundError(f"Input dataset not found: {INPUT_PATH}")

    with INPUT_PATH.open("r", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        rows = list(reader)

    total = len(rows)
    results: List[Dict[str, Any]] = []
    expected_labels: List[str] = []
    predicted_labels: List[str] = []

    for idx, row in enumerate(rows):
        user_text = row.get("user_text", "")
        expected = row.get("expected_category", "") or "other"
        print(f"Processing {idx + 1}/{total}...")

        try:
            parsed = await parse_expense(user_text)
        except Exception:  # noqa: BLE001
            logger.exception("Failed to parse expense")
            parsed = {"error": "parse_failed"}

        if parsed.get("error"):
            predicted = "other"
        else:
            try:
                predicted = await classify_expense(user_text, parsed)
            except Exception:  # noqa: BLE001
                logger.exception("Failed to classify expense")
                predicted = "other"

        match = predicted == expected
        results.append(
            {
                "user_text": user_text,
                "expected": expected,
                "predicted": predicted,
                "match": match,
            }
        )
        expected_labels.append(expected)
        predicted_labels.append(predicted)

        await asyncio.sleep(0.5)

    OUTPUT_CSV.parent.mkdir(parents=True, exist_ok=True)
    with OUTPUT_CSV.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["user_text", "expected", "predicted", "match"])
        writer.writeheader()
        writer.writerows(results)

    accuracy = accuracy_score(expected_labels, predicted_labels)
    macro_f1 = f1_score(expected_labels, predicted_labels, average="macro", zero_division=0)
    weighted_f1 = f1_score(expected_labels, predicted_labels, average="weighted", zero_division=0)
    report = classification_report(
        expected_labels,
        predicted_labels,
        digits=4,
        zero_division=0,
    )
    conf_matrix = confusion_matrix(expected_labels, predicted_labels)

    correct = sum(r["match"] for r in results)
    print("=== EVALUATION RESULTS ===")
    print(f"Total: {total}")
    print(f"Correct: {correct}")
    print(f"Accuracy: {accuracy * 100:.2f}%")
    print(f"Macro F1: {macro_f1:.4f}")
    print(f"Weighted F1: {weighted_f1:.4f}\n")

    print("=== PER-CATEGORY REPORT ===")
    print(report)

    print("=== CONFUSION MATRIX ===")
    print(conf_matrix)

    print("=== ERRORS ===")
    errors = [r for r in results if not r["match"]]
    if errors:
        for err in errors:
            print(f'{err["user_text"]} | expected={err["expected"]} | predicted={err["predicted"]}')
    else:
        print("None")

    OUTPUT_REPORT.write_text(
        "\n".join(
            [
                "=== EVALUATION RESULTS ===",
                f"Total: {total}",
                f"Correct: {correct}",
                f"Accuracy: {accuracy * 100:.2f}%",
                f"Macro F1: {macro_f1:.4f}",
                f"Weighted F1: {weighted_f1:.4f}",
                "",
                "=== PER-CATEGORY REPORT ===",
                report,
                "",
                "=== CONFUSION MATRIX ===",
                str(conf_matrix),
                "",
                "=== ERRORS ===",
                "\n".join(
                    f'{err["user_text"]} | expected={err["expected"]} | predicted={err["predicted"]}'
                    for err in errors
                )
                or "None",
            ]
        ),
        encoding="utf-8",
    )


def main() -> None:
    asyncio.run(evaluate())


if __name__ == "__main__":
    main()
