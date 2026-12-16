import csv
import io
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import Mock

import joblib
import sklearn

import main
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

    def test_service_import_does_not_load_torch(self):
        subprocess.run([sys.executable, "-c", "import main, sys; assert 'torch' not in sys.modules"], check=True)

    def test_home_returns_labels_in_training_order(self):
        rows, _ = train.load_training_data(train.DEFAULT_TRAINING_DATA_PATH)
        result = main.home()
        self.assertIn("message", result)
        self.assertEqual(result["categories"], list(dict.fromkeys(row["label"] for row in rows)))

    def test_predict_endpoint_returns_new_api_contract(self):
        result = main.predict(main.PredictRequest(text="今天早餐吃麥當勞"))

        self.assertEqual(result["text"], "今天早餐吃麥當勞")
        self.assertIn(result["type"], ["expense", "income"])
        self.assertIn("category", result)
        self.assertIn("label", result)
        self.assertIn("confidence", result)
        self.assertIn("needs_review", result)
        self.assertIn("scores", result)
        self.assertEqual(result["source"], "model")
        self.assertEqual(set(result), {
            "text", "type", "category", "label", "confidence", "needs_review", "scores", "source",
        })
        self.assertEqual(set(result["scores"]), set(main.home()["categories"]))

    def test_append_feedback_writes_correction_csv(self):
        feedback_path = self.directory / "feedback.csv"
        request = main.FeedbackRequest(
            text="今天收到薪水",
            predicted_type="income",
            predicted_category="其他收入",
            correct_type="income",
            correct_category="薪資",
        )

        saved = main.append_feedback(request, feedback_path)

        with open(feedback_path, encoding="utf-8", newline="") as file:
            rows = list(csv.DictReader(file))

        self.assertEqual(saved["correct_label"], "income::薪資")
        self.assertEqual(rows[0]["text"], "今天收到薪水")
        self.assertEqual(rows[0]["predicted_label"], "income::其他收入")
        self.assertEqual(rows[0]["correct_label"], "income::薪資")

    def test_append_feedback_with_user_id_writes_user_preference(self):
        feedback_path = self.directory / "feedback.csv"
        preference_path = self.directory / "preferences.csv"
        request = main.FeedbackRequest(
            user_id="user_1",
            text="Netflix",
            predicted_type="expense",
            predicted_category="娛樂",
            correct_type="expense",
            correct_category="學習",
        )

        saved = main.append_feedback(request, feedback_path, preference_path)

        with open(preference_path, encoding="utf-8", newline="") as file:
            preference_rows = list(csv.DictReader(file))

        self.assertEqual(saved["user_id"], "user_1")
        self.assertEqual(saved["correct_label"], "expense::學習")
        self.assertEqual(preference_rows[0]["user_id"], "user_1")
        self.assertEqual(preference_rows[0]["normalized_text"], "Netflix")
        self.assertEqual(preference_rows[0]["label"], "expense::學習")
        self.assertEqual(preference_rows[0]["feedback_count"], "1")

    def test_user_preference_overrides_model_prediction(self):
        preference_path = self.directory / "preferences.csv"
        with open(preference_path, "w", encoding="utf-8", newline="") as file:
            writer = csv.DictWriter(
                file,
                fieldnames=["user_id", "normalized_text", "text", "type", "category", "label", "feedback_count"],
                lineterminator="\n",
            )
            writer.writeheader()
            writer.writerow({
                "user_id": "user_1",
                "normalized_text": "Netflix",
                "text": "Netflix",
                "type": "expense",
                "category": "學習",
                "label": "expense::學習",
                "feedback_count": "3",
            })

        result = main.predict_transaction(
            main.PredictRequest(user_id="user_1", text="Netflix"),
            preference_path=preference_path,
        )

        self.assertEqual(result["type"], "expense")
        self.assertEqual(result["category"], "學習")
        self.assertEqual(result["label"], "expense::學習")
        self.assertEqual(result["source"], "user_preference")
        self.assertIn("model_label", result)
        self.assertEqual(result["confidence"], 1.0)
        self.assertFalse(result["needs_review"])
        self.assertEqual(result["preference_feedback_count"], 3)

    def test_parse_transaction_text_splits_multiple_amount_items(self):
        items = main.parse_transaction_text("早餐吃100 搭高鐵1200 跟朋友聚會花1000")

        self.assertEqual(len(items), 3)
        self.assertEqual(items[0], {"text": "早餐吃", "amount": 100})
        self.assertEqual(items[1], {"text": "搭高鐵", "amount": 1200})
        self.assertEqual(items[2], {"text": "跟朋友聚會花", "amount": 1000})

    def test_parse_endpoint_classifies_each_parsed_item(self):
        result = main.parse(main.ParseRequest(text="早餐吃100 搭高鐵1200"))

        self.assertEqual(result["text"], "早餐吃100 搭高鐵1200")
        self.assertEqual(len(result["items"]), 2)
        self.assertEqual(result["items"][0]["amount"], 100)
        self.assertEqual(result["items"][0]["category"], "飲食")
        self.assertEqual(result["items"][1]["amount"], 1200)
        self.assertEqual(result["items"][1]["category"], "交通")
        self.assertIn("needs_review", result["items"][0])
        self.assertEqual(result["items"][0]["source"], "model")

    def test_parse_endpoint_returns_accounting_app_contract_fields(self):
        result = main.parse(main.ParseRequest(text="早餐吃100 搭高鐵1200 沒有金額"))

        self.assertEqual(result["unparsedItems"], ["沒有金額"])
        self.assertEqual(result["items"][0]["sourceText"], "早餐吃100")
        self.assertEqual(result["items"][0]["itemText"], "早餐吃")
        self.assertEqual(result["items"][0]["amount"], 100)
        self.assertEqual(result["items"][0]["modelType"], "EXPENSE")
        self.assertEqual(result["items"][0]["modelCategory"], "飲食")
        self.assertEqual(result["items"][0]["modelLabel"], "expense::飲食")
        self.assertIn("confidence", result["items"][0])
        self.assertIn("needsReview", result["items"][0])

    def test_parse_endpoint_preserves_chinese_text(self):
        result = main.parse(main.ParseRequest(text="今天吃飯100 搭公車20"))

        self.assertEqual(result["text"], "今天吃飯100 搭公車20")
        self.assertEqual(result["items"][0]["sourceText"], "今天吃飯100")
        self.assertEqual(result["items"][0]["itemText"], "今天吃飯")
        self.assertEqual(result["items"][0]["category"], "飲食")
        self.assertEqual(result["items"][1]["sourceText"], "搭公車20")
        self.assertEqual(result["items"][1]["itemText"], "搭公車")
        self.assertEqual(result["items"][1]["category"], "交通")


if __name__ == "__main__":
    unittest.main()
