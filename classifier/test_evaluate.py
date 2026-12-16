import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from sklearn.metrics import f1_score

import evaluate
from model import DEFAULT_MODEL_PATH, REVIEW_THRESHOLD


class EvaluationTests(unittest.TestCase):
    def test_evaluate_predictions_summarizes_accuracy_and_errors(self):
        cases = [
            {"text": "早餐", "expected_type": "expense", "expected_category": "飲食"},
            {"text": "薪水", "expected_type": "income", "expected_category": "薪資"},
            {"text": "Netflix", "expected_type": "expense", "expected_category": "學習"},
        ]
        predictions = [
            {"text": "早餐", "type": "expense", "category": "飲食", "confidence": 0.9, "needs_review": False},
            {"text": "薪水", "type": "income", "category": "薪資", "confidence": 0.8, "needs_review": False},
            {"text": "Netflix", "type": "expense", "category": "娛樂", "confidence": 0.7, "needs_review": False},
        ]

        summary = evaluate.summarize_results(cases, predictions)

        self.assertEqual(summary["total"], 3)
        self.assertEqual(summary["correct"], 2)
        self.assertAlmostEqual(summary["accuracy"], 2 / 3)
        self.assertEqual(len(summary["errors"]), 1)
        self.assertEqual(summary["errors"][0]["text"], "Netflix")
        self.assertEqual(summary["by_category"]["expense::飲食"]["correct"], 1)

    def test_metrics_use_all_cases_as_denominator(self):
        expected = ["a", "a", "b", "b"]
        predictions = [("a", 0.9), ("b", 0.5), ("b", 0.8), ("a", 0.7)]
        cases = [
            {"text": str(i), "expected_type": "expense", "expected_category": label}
            for i, label in enumerate(expected)
        ]
        results = [
            {"label": f"expense::{label}", "confidence": score, "needs_review": score < REVIEW_THRESHOLD}
            for label, score in predictions
        ]

        summary = evaluate.summarize_results(cases, results)

        self.assertEqual(summary["accuracy"], 0.5)
        self.assertEqual(summary["review_rate"], 0.25)
        self.assertEqual(summary["confident_error_rate"], 0.25)
        self.assertEqual(summary["macro_f1"], f1_score(expected, ["a", "b", "b", "a"], average="macro"))

    def test_empty_or_mismatched_inputs_are_rejected(self):
        with self.assertRaises(ValueError):
            evaluate.summarize_results([], [])
        with self.assertRaises(ValueError):
            evaluate.summarize_results([{}], [])

    def test_gate_checks_both_limits_before_rounding(self):
        self.assertTrue(evaluate.passes_gate({"accuracy": 0.85, "confident_error_rate": 0.01}))
        self.assertFalse(evaluate.passes_gate({"accuracy": 0.84999, "confident_error_rate": 0.01}))
        self.assertFalse(evaluate.passes_gate({"accuracy": 0.85, "confident_error_rate": 0.01001}))

    def test_cli_exits_with_one_on_failed_gate(self):
        with tempfile.TemporaryDirectory() as directory:
            data = Path(directory) / "cases.csv"
            data.write_text("text,expected_type,expected_category\n早餐吃,expense,交通\n", encoding="utf-8")
            result = subprocess.run(
                [sys.executable, "evaluate.py", "--data", str(data), "--model", DEFAULT_MODEL_PATH],
                capture_output=True,
            )

        self.assertEqual(result.returncode, 1, result.stderr)
        self.assertTrue(result.stdout.rstrip().endswith(b"gate=FAIL"), result.stderr)
