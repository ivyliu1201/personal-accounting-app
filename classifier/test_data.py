import unittest
from collections import Counter

import evaluate
import train
from model import combine_label, normalize_text


class EvaluationDataTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, cls.labels = train.load_training_data(train.DEFAULT_TRAINING_DATA_PATH)
        cls.cases = evaluate.load_evaluation_data(evaluate.DEFAULT_EVALUATION_DATA_PATH)

    def test_normalized_training_text_has_one_label(self):
        labels = {}
        for row in self.rows:
            text = normalize_text(row["text"])
            self.assertEqual(labels.setdefault(text, row["label"]), row["label"], text)

    def test_evaluation_texts_do_not_overlap_training(self):
        training = {normalize_text(row["text"]) for row in self.rows}
        evaluation = {normalize_text(case["text"]) for case in self.cases}
        self.assertEqual(training & evaluation, set())

    def test_evaluation_covers_all_training_labels(self):
        counts = Counter(
            combine_label(case["expected_type"], case["expected_category"])
            for case in self.cases
        )
        self.assertEqual(set(counts), set(self.labels))
        for label, count in counts.items():
            with self.subTest(label=label):
                self.assertGreaterEqual(count, 5)
