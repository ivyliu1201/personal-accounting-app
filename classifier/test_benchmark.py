import io
import json
import tempfile
import unittest
from contextlib import chdir, redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

from sklearn.metrics import f1_score

import benchmark
import train


class MetricsTests(unittest.TestCase):
    def test_metrics(self):
        expected = ["a", "a", "b", "b"]
        predictions = [("a", 0.9, False), ("b", 0.5, True), ("b", 0.8, False), ("a", 0.7, False)]
        metrics = benchmark.compute_metrics(expected, predictions)
        self.assertEqual(metrics["accuracy"], 0.5)
        self.assertEqual(metrics["review_rate"], 0.25)
        self.assertEqual(metrics["confident_error_rate"], 0.25)
        self.assertEqual(metrics["macro_f1"], f1_score(expected, ["a", "b", "b", "a"], average="macro"))

    def test_review_follows_needs_review_flag_not_confidence(self):
        # embedding 覆寫會讓信心低於門檻的結果免確認，指標須以旗標為準。
        metrics = benchmark.compute_metrics(["a", "a"], [("b", 0.55, False), ("a", 0.9, True)])
        self.assertEqual(metrics["review_rate"], 0.5)
        self.assertEqual(metrics["confident_error_rate"], 0.5)
        correct = benchmark.compute_metrics(["a"], [("a", 0.9, False)])
        self.assertEqual(correct["confident_error_rate"], 0)

    def test_sklearn_review_threshold_is_inclusive(self):
        class Model:
            classes_ = ["a", "b"]

            def __init__(self, probability):
                self.probability = probability

            def predict_proba(self, texts):
                import numpy
                return numpy.array([[self.probability, 1 - self.probability]])

        self.assertFalse(benchmark.sklearn_prediction(Model(train.REVIEW_THRESHOLD))("x")[2])
        self.assertTrue(benchmark.sklearn_prediction(Model(0.6))("x")[2])

    def test_invalid_input(self):
        with self.assertRaises(ValueError):
            benchmark.compute_metrics([], [])
        with self.assertRaises(ValueError):
            benchmark.compute_metrics(["a"], [])


class BenchmarkTests(unittest.TestCase):
    def setUp(self):
        directory = self.enterContext(tempfile.TemporaryDirectory())
        self.enterContext(chdir(directory))
        Path("training_data.csv").write_text(
            "text,type,category\n"
            + "".join(f"{day} 早餐,expense,飲食\n{day} 薪水,income,薪資\n" for day in "一二三四五六"),
            encoding="utf-8",
        )
        self.evaluation = Path("evaluation_data.csv")
        self.evaluation.write_text(
            "text,expected_type,expected_category\n珍珠奶茶,expense,飲食\n薪水匯款,income,薪資\n",
            encoding="utf-8",
        )
        self.args = ["--epochs", "2", "--folds", "2", "--seed", "7"]

    def test_training_features_exclude_holdout_and_validation_texts(self):
        fit_pytorch = benchmark.fit_pytorch
        fit_sklearn = benchmark.fit_sklearn
        training, _ = train.load_training_data("training_data.csv")
        texts = {row["text"] for row in training}

        def check_pytorch(rows, seed, epochs):
            predictor = fit_pytorch(rows, seed, epochs)
            index = predictor.embedding_index
            fitted = {row["text"] for row in rows}
            self.assertEqual({row["text"] for row in index["rows"]}, fitted)
            self.assertNotIn("EMBED::珍珠", index["feature_idf"])
            for text in (texts - fitted) | {"珍珠奶茶", "薪水匯款"}:
                for prefix in ("FULL::", "KEYWORD::"):
                    self.assertNotIn(prefix + text, predictor.vocab)
                    self.assertNotIn(prefix + text, index["feature_idf"])
            return predictor

        def check_sklearn(rows, seed):
            model = fit_sklearn(rows, seed)
            vocab = model.named_steps["tfidf"].vocabulary_
            self.assertNotIn("珍珠", vocab)
            for text in texts - {row["text"] for row in rows}:
                self.assertNotIn(text, vocab)
            return model

        with (
            patch.object(benchmark, "fit_pytorch", side_effect=check_pytorch) as pytorch,
            patch.object(benchmark, "fit_sklearn", side_effect=check_sklearn) as sklearn,
            redirect_stdout(io.StringIO()) as stdout,
        ):
            benchmark.main(self.args)
        self.assertEqual(pytorch.call_count, 3)
        self.assertEqual(sklearn.call_count, 3)
        for model in (pytorch, sklearn):
            full, first, second = [call.args[0] for call in model.call_args_list]
            self.assertEqual(full, training)
            self.assertCountEqual(first + second, training)
        self.assertNotIn("epoch", stdout.getvalue())
        self.assertEqual({path.name for path in Path.cwd().iterdir()}, {"training_data.csv", "evaluation_data.csv"})

    def test_output_cannot_overwrite_model_or_data(self):
        model = Path(train.DEFAULT_MODEL_PATH)
        model.write_bytes(b"checkpoint")
        for path in (model, Path("training_data.csv"), self.evaluation):
            original = path.read_bytes()
            with self.subTest(path=path), redirect_stderr(io.StringIO()), self.assertRaises(SystemExit):
                benchmark.main([*self.args, "--output", str(path)])
            self.assertEqual(path.read_bytes(), original)

    def test_overlap_rejected_before_training_or_output(self):
        self.evaluation.write_text(
            "text,expected_type,expected_category\n 一   早餐 ,expense,飲食\n二 薪水,income,薪資\n",
            encoding="utf-8",
        )
        with (
            patch.object(benchmark, "fit_candidates") as fit,
            redirect_stdout(io.StringIO()) as stdout,
            redirect_stderr(io.StringIO()) as stderr,
            self.assertRaises(SystemExit) as exit_error,
        ):
            benchmark.main([*self.args, "--output", "result.json"])
        self.assertNotEqual(exit_error.exception.code, 0)
        self.assertIn("一 早餐", stderr.getvalue())
        self.assertIn("二 薪水", stderr.getvalue())
        fit.assert_not_called()
        self.assertEqual(stdout.getvalue(), "")
        self.assertFalse(Path("result.json").exists())

    def test_reproducible_scores_and_json_output(self):
        def run():
            with redirect_stdout(io.StringIO()) as stdout:
                benchmark.main([*self.args, "--output", "result.json"])
            self.assertIn("獨立評估集", stdout.getvalue())
            self.assertIn("2 折交叉驗證", stdout.getvalue())
            return json.loads(Path("result.json").read_text(encoding="utf-8"))

        first, second = run(), run()
        for section in ("holdout", "cross_validation"):
            self.assertEqual(set(first[section]), {"pytorch_ensemble", "pytorch_linear", "sklearn_logreg"})
            for name, scores in first[section].items():
                for metric in ("accuracy", "macro_f1"):
                    self.assertEqual(scores[metric], second[section][name][metric])
