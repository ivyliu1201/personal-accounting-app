import os
import subprocess
import sys
import unittest
from unittest.mock import Mock, call

from fastapi.testclient import TestClient

import train
from api import create_app
from auth import load_service_token
from model import DEFAULT_MODEL_PATH
from predictor import load_predictor


TOKEN = "local-test-token"
HEADERS = {"Authorization": f"Bearer {TOKEN}"}
ENDPOINTS = ("/parse", "/predict")


class ServiceConfigurationTests(unittest.TestCase):
    def test_missing_or_blank_token(self):
        for environ in ({}, {"AI_CATEGORY_SERVICE_TOKEN": ""}, {"AI_CATEGORY_SERVICE_TOKEN": " \t "}):
            with self.subTest(environ=environ), self.assertRaises(RuntimeError) as error:
                load_service_token(environ)
            self.assertEqual(str(error.exception), "缺少 AI_CATEGORY_SERVICE_TOKEN")

    def test_trim_configured_token(self):
        self.assertEqual(load_service_token({"AI_CATEGORY_SERVICE_TOKEN": f" {TOKEN}\n"}), TOKEN)

    def test_service_import_requires_token(self):
        env = os.environ.copy()
        env.pop("AI_CATEGORY_SERVICE_TOKEN", None)
        result = subprocess.run([sys.executable, "-c", "import main"], env=env, capture_output=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn(b"AI_CATEGORY_SERVICE_TOKEN", result.stderr)


class ApiTests(unittest.TestCase):
    def setUp(self):
        self.predictor = Mock(label_names=["expense::飲食"])
        self.predictor.predict.return_value = {
            "text": "早餐", "type": "expense", "category": "飲食", "label": "expense::飲食",
            "confidence": 1.0, "needs_review": False, "scores": {"expense::飲食": 1.0}, "source": "model",
        }
        self.app = create_app(self.predictor, TOKEN)
        self.client = self.enterContext(TestClient(self.app))

    def test_home_is_public(self):
        response = self.client.get("/")
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json(), {
            "message": "Expense Category AI API is running",
            "categories": self.predictor.label_names,
        })

    def test_unauthorized_requests_are_rejected_before_validation_or_predict(self):
        for path in ENDPOINTS:
            for header in (None, "Basic xxx", "Bearer", "Bearer wrong"):
                for body in ({"text": "早餐100"}, {"text": ""}, {}):
                    with self.subTest(path=path, header=header, body=body):
                        headers = {"Authorization": header} if header else {}
                        response = self.client.post(path, headers=headers, json=body)
                        self.assertEqual(response.status_code, 401)
                        self.assertEqual(response.json(), {"detail": "Unauthorized"})
                        self.assertEqual(response.headers["WWW-Authenticate"], "Bearer")
        self.predictor.predict.assert_not_called()

    def test_bearer_scheme_is_case_insensitive(self):
        for path in ENDPOINTS:
            for scheme in ("Bearer", "bearer"):
                with self.subTest(path=path, scheme=scheme):
                    headers = {"Authorization": f"{scheme} {TOKEN}"}
                    response = self.client.post(path, headers=headers, json={"text": "早餐100"})
                    self.assertEqual(response.status_code, 200)

    def test_invalid_json_or_content_type(self):
        for path in ENDPOINTS:
            for media_type, body in (("application/json", "{"), ("text/plain", '{"text":"早餐100"}')):
                with self.subTest(path=path, media_type=media_type):
                    headers = {**HEADERS, "Content-Type": media_type}
                    response = self.client.post(path, headers=headers, content=body)
                    self.assertEqual(response.status_code, 422)
        self.predictor.predict.assert_not_called()

    def test_invalid_text(self):
        for path in ENDPOINTS:
            for body in ({}, {"text": ""}, {"text": " \t\n"}, {"text": "字" * 1001}, {"text": 42}):
                with self.subTest(path=path, body=body):
                    response = self.client.post(path, headers=HEADERS, json=body)
                    self.assertEqual(response.status_code, 422)
        self.predictor.predict.assert_not_called()

    def test_trim_before_checking_limit(self):
        text = "字" * 999 + "1"
        for path in ENDPOINTS:
            for value in (text, f"  {text}\n"):
                with self.subTest(path=path, length=len(value)):
                    response = self.client.post(path, headers=HEADERS, json={"text": value})
                    self.assertEqual(response.status_code, 200)
                    if path == "/parse":
                        self.assertEqual(response.json()["text"], text)
                    else:
                        self.predictor.predict.assert_called_with(text)

    def test_feedback_is_not_registered(self):
        self.assertEqual(self.client.post("/feedback", headers=HEADERS, json={}).status_code, 404)

    def test_parse_ignores_user_id(self):
        body = {"text": "早餐100"}
        original = self.client.post("/parse", headers=HEADERS, json=body)
        extra = self.client.post("/parse", headers=HEADERS, json={**body, "user_id": "user_1"})
        self.assertEqual(extra.status_code, 200)
        self.assertEqual(extra.json(), original.json())
        self.assertEqual(self.predictor.predict.call_args_list, [call("早餐"), call("早餐")])

    def test_parse_preserves_date_in_source_only(self):
        response = self.client.post("/parse", headers=HEADERS, json={"text": "12/1唱歌400"})

        self.assertEqual(response.status_code, 200)
        items = response.json()["items"]
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["sourceText"], "12/1唱歌400")
        self.assertEqual(items[0]["itemText"], "唱歌")
        self.predictor.predict.assert_called_once_with("唱歌")

    def test_parse_stops_when_prediction_fails(self):
        self.predictor.predict.side_effect = [self.predictor.predict.return_value, RuntimeError("預測失敗")]
        with self.assertRaisesRegex(RuntimeError, "預測失敗"):
            self.client.post("/parse", headers=HEADERS, json={"text": "早餐100 公車20 午餐150"})
        self.assertEqual(self.predictor.predict.call_args_list, [call("早餐"), call("公車")])


class ModelContractTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        app = create_app(load_predictor(DEFAULT_MODEL_PATH), TOKEN)
        cls.client = cls.enterClassContext(TestClient(app))

    def post_text(self, path, text):
        response = self.client.post(path, headers=HEADERS, json={"text": text})
        self.assertEqual(response.status_code, 200)
        return response.json()

    def test_home_returns_labels_in_training_order(self):
        rows, _ = train.load_training_data(train.DEFAULT_TRAINING_DATA_PATH)
        result = self.client.get("/").json()
        self.assertIn("message", result)
        self.assertEqual(result["categories"], list(dict.fromkeys(row["label"] for row in rows)))

    def test_predict_endpoint_returns_new_api_contract(self):
        result = self.post_text("/predict", "今天早餐吃麥當勞")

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
        self.assertEqual(set(result["scores"]), set(self.client.get("/").json()["categories"]))

    def test_parse_endpoint_classifies_each_parsed_item(self):
        result = self.post_text("/parse", "早餐吃100 搭高鐵1200")

        self.assertEqual(result["text"], "早餐吃100 搭高鐵1200")
        self.assertEqual(len(result["items"]), 2)
        self.assertEqual(result["items"][0]["amount"], 100)
        self.assertEqual(result["items"][0]["category"], "飲食")
        self.assertEqual(result["items"][1]["amount"], 1200)
        self.assertEqual(result["items"][1]["category"], "交通")
        self.assertIn("needs_review", result["items"][0])
        self.assertEqual(result["items"][0]["source"], "model")

    def test_parse_endpoint_returns_accounting_app_contract_fields(self):
        result = self.post_text("/parse", "早餐吃100 搭高鐵1200 沒有金額")

        self.assertEqual(set(result), {"text", "items", "unparsedItems"})
        self.assertEqual(result["text"], "早餐吃100 搭高鐵1200 沒有金額")
        self.assertEqual(len(result["items"]), 2)
        for item in result["items"]:
            self.assertEqual({key: type(value) for key, value in item.items()}, {
                "text": str, "type": str, "category": str, "label": str,
                "confidence": float, "needs_review": bool, "scores": dict, "source": str,
                "sourceText": str, "itemText": str, "amount": int, "modelType": str,
                "modelCategory": str, "modelLabel": str, "needsReview": bool,
            })
            self.assertTrue(all(isinstance(score, float) for score in item["scores"].values()))
            self.assertEqual(item["needsReview"], item["needs_review"])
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
        result = self.post_text("/parse", "今天吃飯100 搭公車20")

        self.assertEqual(result["text"], "今天吃飯100 搭公車20")
        self.assertEqual(result["items"][0]["sourceText"], "今天吃飯100")
        self.assertEqual(result["items"][0]["itemText"], "今天吃飯")
        self.assertEqual(result["items"][0]["category"], "飲食")
        self.assertEqual(result["items"][1]["sourceText"], "搭公車20")
        self.assertEqual(result["items"][1]["itemText"], "搭公車")
        self.assertEqual(result["items"][1]["category"], "交通")


if __name__ == "__main__":
    unittest.main()
