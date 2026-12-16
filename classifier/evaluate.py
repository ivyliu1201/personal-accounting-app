import argparse
import csv
from collections import defaultdict

from sklearn.metrics import f1_score

from model import DEFAULT_MODEL_PATH, combine_label
from predictor import load_predictor


DEFAULT_EVALUATION_DATA_PATH = "evaluation_data.csv"
MIN_ACCURACY = 0.85
MAX_CONFIDENT_ERROR_RATE = 0.01


def load_evaluation_data(csv_path):
    with open(csv_path, encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)

        if reader.fieldnames != ["text", "expected_type", "expected_category"]:
            raise ValueError("evaluation_data.csv 欄位必須固定為：text,expected_type,expected_category")

        rows = []
        for row in reader:
            text = row["text"].strip()
            expected_type = row["expected_type"].strip()
            expected_category = row["expected_category"].strip()

            if not text or not expected_type or not expected_category:
                continue

            rows.append({
                "text": text,
                "expected_type": expected_type,
                "expected_category": expected_category,
            })

    if not rows:
        raise ValueError("evaluation_data.csv 至少需要一筆驗收資料")

    return rows


def predict_cases(cases, model_path=DEFAULT_MODEL_PATH):
    predictor = load_predictor(model_path)
    return [predictor.predict(case["text"]) for case in cases]


def summarize_results(cases, predictions):
    total = len(cases)
    if not total or total != len(predictions):
        raise ValueError("期望與預測必須非空且筆數相同")

    expected_labels = []
    predicted_labels = []
    errors = []
    low_confidence = []
    by_category = defaultdict(lambda: {"total": 0, "correct": 0})

    for case, prediction in zip(cases, predictions):
        expected_label = combine_label(case["expected_type"], case["expected_category"])
        predicted_label = prediction.get("label") or combine_label(prediction["type"], prediction["category"])
        expected_labels.append(expected_label)
        predicted_labels.append(predicted_label)

        by_category[expected_label]["total"] += 1

        if expected_label == predicted_label:
            by_category[expected_label]["correct"] += 1
        else:
            errors.append({
                "text": case["text"],
                "expected": expected_label,
                "predicted": predicted_label,
                "confidence": prediction["confidence"],
                "needs_review": prediction["needs_review"],
            })

        if prediction["needs_review"]:
            low_confidence.append({
                "text": case["text"],
                "expected": expected_label,
                "predicted": predicted_label,
                "confidence": prediction["confidence"],
            })

    correct = total - len(errors)
    confident_errors = sum(not error["needs_review"] for error in errors)
    return {
        "total": total,
        "correct": correct,
        "accuracy": correct / total,
        "macro_f1": f1_score(expected_labels, predicted_labels, average="macro"),
        "review_rate": len(low_confidence) / total,
        "confident_error_rate": confident_errors / total,
        "errors": errors,
        "low_confidence": low_confidence,
        "by_category": dict(by_category),
    }


def passes_gate(summary):
    return (
        summary["accuracy"] >= MIN_ACCURACY
        and summary["confident_error_rate"] <= MAX_CONFIDENT_ERROR_RATE
    )


def print_summary(summary):
    print(f"total={summary['total']}")
    print(f"correct={summary['correct']}")
    for metric in ("accuracy", "macro_f1", "review_rate", "confident_error_rate"):
        print(f"{metric}={summary[metric]:.4f}")
    print(f"errors={len(summary['errors'])}")
    print(f"low_confidence={len(summary['low_confidence'])}")

    print("\nby_category:")
    for label in sorted(summary["by_category"]):
        item = summary["by_category"][label]
        category_accuracy = item["correct"] / item["total"]
        print(f"  {label}: {item['correct']}/{item['total']} ({category_accuracy:.4f})")

    if summary["errors"]:
        print("\nerrors:")
        for error in summary["errors"]:
            print(
                f"  {error['text']}: expected={error['expected']} "
                f"predicted={error['predicted']} confidence={error['confidence']} "
                f"needs_review={error['needs_review']}"
            )

    if summary["low_confidence"]:
        print("\nlow_confidence:")
        for item in summary["low_confidence"]:
            print(
                f"  {item['text']}: expected={item['expected']} "
                f"predicted={item['predicted']} confidence={item['confidence']}"
            )


def evaluate(csv_path=DEFAULT_EVALUATION_DATA_PATH, model_path=DEFAULT_MODEL_PATH):
    cases = load_evaluation_data(csv_path)
    predictions = predict_cases(cases, model_path)
    summary = summarize_results(cases, predictions)
    print_summary(summary)
    return summary


def parse_args():
    parser = argparse.ArgumentParser(description="Evaluate transaction classifier quality.")
    parser.add_argument("--data", default=DEFAULT_EVALUATION_DATA_PATH, help="驗收資料 CSV 路徑")
    parser.add_argument("--model", default=DEFAULT_MODEL_PATH, help="模型檔路徑")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    passed = passes_gate(evaluate(args.data, args.model))
    print("gate=PASS" if passed else "gate=FAIL")
    raise SystemExit(0 if passed else 1)
