import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import Mock

import joblib
import sklearn

import train
from model import split_combined_label
from predictor import TransactionPredictor, load_predictor


class TrainScriptTests(unittest.TestCase):
    def setUp(self):
        self.directory = Path(self.enterContext(tempfile.TemporaryDirectory()))

    def write_csv(self, content):
        path = self.directory / "training.csv"
        path.write_text(content, encoding="utf-8")
        return path

    def test_load_training_data_uses_type_and_category_contract(self):
        csv_path = self.write_csv(
            "text,type,category\n"
            "早餐,expense,飲食\n"
            "薪水,income,薪資\n"
            "午餐,expense,飲食\n"
        )

        rows, label_names = train.load_training_data(csv_path)

        self.assertEqual(label_names, ["expense::飲食", "income::薪資"])
        self.assertEqual(rows[0], {"text": "早餐", "type": "expense", "category": "飲食", "label": "expense::飲食"})
        self.assertEqual(rows[1]["label"], "income::薪資")

    def test_load_training_data_rejects_old_schema(self):
        csv_path = self.write_csv("text,label\n早餐,飲食\n")

        with self.assertRaisesRegex(ValueError, "text,type,category"):
            train.load_training_data(csv_path)

    def test_load_training_data_rejects_unknown_type(self):
        csv_path = self.write_csv("text,type,category\n薪水,revenue,薪資\n")

        with self.assertRaisesRegex(ValueError, "type"):
            train.load_training_data(csv_path)

    def test_split_combined_label_returns_type_and_category(self):
        self.assertEqual(split_combined_label("income::薪資"), ("income", "薪資"))

    def test_load_training_data_skips_empty_fields(self):
        path = self.write_csv(
            "text,type,category\n"
            ",income,薪資\n"
            "早餐, ,飲食\n"
            "早餐,expense,\n"
            "午餐,expense\n"
            " 晚餐 , expense , 飲食 \n"
        )
        rows, labels = train.load_training_data(path)
        self.assertEqual(labels, ["expense::飲食"])
        self.assertEqual([row["text"] for row in rows], ["晚餐"])

    def test_load_training_data_rejects_all_empty_rows(self):
        path = self.write_csv("text,type,category\n,,\n , , \n")
        with self.assertRaisesRegex(ValueError, "至少需要一筆 text,type,category 訓練資料"):
            train.load_training_data(path)

    def test_train_and_reload_preserves_label_order(self):
        path = self.write_csv(
            "text,type,category\n"
            + "".join(f"{day}薪水,income,薪資\n{day}早餐,expense,飲食\n" for day in "一二三")
        )
        output = self.directory / "model.joblib"
        with redirect_stdout(io.StringIO()):
            train.train(path, output)

        predictor = load_predictor(output)
        self.assertEqual(predictor.label_names, ["income::薪資", "expense::飲食"])
        self.assertIn(predictor.predict("早餐")["label"], predictor.label_names)

    def test_model_version_must_match_runtime(self):
        path = self.directory / "model.joblib"
        joblib.dump({"sklearn_version": "0.0.1", "labels": [], "pipeline": None}, path)
        with self.assertRaises(ValueError) as error:
            load_predictor(path)
        self.assertIn("0.0.1", str(error.exception))
        self.assertIn(sklearn.__version__, str(error.exception))

    def test_review_threshold_uses_unrounded_probability_and_pipeline_order(self):
        pipeline = Mock(classes_=["expense::飲食", "income::薪資"])
        predictor = TransactionPredictor(pipeline, ["income::薪資", "expense::飲食"])
        for score, review in [(0.65, False), (0.6499, True), (0.64999, True)]:
            with self.subTest(score=score):
                pipeline.predict_proba.return_value = [[score, 1 - score]]
                result = predictor.predict("未知消費")
                self.assertEqual(result["type"], "expense")
                self.assertEqual(result["category"], "飲食")
                self.assertEqual(result["label"], "expense::飲食")
                self.assertEqual(result["confidence"], round(score, 4))
                self.assertEqual(result["scores"], {"expense::飲食": round(score, 4), "income::薪資": round(1 - score, 4)})
                self.assertIs(result["needs_review"], review)

    def test_default_model_path_describes_transaction_classifier(self):
        self.assertEqual(train.DEFAULT_MODEL_PATH, "transaction_classifier.joblib")

    def test_default_training_data_uses_new_contract_and_income_examples(self):
        rows, label_names = train.load_training_data("training_data.csv")

        self.assertIn("expense::飲食", label_names)
        self.assertIn("income::薪資", label_names)
        self.assertIn("income::投資收入", label_names)
        self.assertTrue(all(set(row) == {"text", "type", "category", "label"} for row in rows))
        self.assertEqual(
            [row for row in rows if row["text"] == "旅遊保險"][0]["label"],
            "expense::保險",
        )
        self.assertEqual(
            [row for row in rows if row["text"] == "停車月租"][0]["label"],
            "expense::交通",
        )
        self.assertEqual(
            [row for row in rows if row["text"] == "眼藥水"][0]["label"],
            "expense::醫療",
        )

    def test_default_training_data_has_no_duplicate_rows(self):
        rows, _ = train.load_training_data("training_data.csv")
        row_keys = [(row["text"], row["type"], row["category"]) for row in rows]

        self.assertEqual(len(row_keys), len(set(row_keys)))


if __name__ == "__main__":
    unittest.main()
