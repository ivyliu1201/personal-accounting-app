import unittest
from collections import Counter

import evaluate
import train


class EvaluationDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, cls.labels = train.load_training_data(train.DEFAULT_TRAINING_DATA_PATH)
        cls.cases = evaluate.load_evaluation_data(evaluate.DEFAULT_EVALUATION_DATA_PATH)

    def test_evaluation_texts_do_not_overlap_training(self):
        training = {train.normalize_text(row["text"]) for row in self.rows}
        evaluation = {train.normalize_text(case["text"]) for case in self.cases}
        self.assertEqual(training & evaluation, set())

    def test_evaluation_covers_all_training_labels(self):
        counts = Counter(
            train.combine_label(case["expected_type"], case["expected_category"])
            for case in self.cases
        )
        self.assertEqual(set(counts), set(self.labels))
        for label, count in counts.items():
            with self.subTest(label=label):
                self.assertGreaterEqual(count, 5)
