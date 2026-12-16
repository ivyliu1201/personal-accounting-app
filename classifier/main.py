import csv
import re
from pathlib import Path
from typing import Literal

import torch
from fastapi import FastAPI
from pydantic import BaseModel

from predictor import TransactionPredictor
from train import combine_label, normalize_text


# 建立 FastAPI 應用程式
# title 會顯示在 /docs 文件頁面上
app = FastAPI(title="Expense Category AI API")
MODEL_PATH = "transaction_classifier.pth"
FEEDBACK_DATA_PATH = "feedback_data.csv"
USER_PREFERENCES_PATH = "user_preferences.csv"
PREFERENCE_FIELDS = ["user_id", "normalized_text", "text", "type", "category", "label", "feedback_count"]


predictor = TransactionPredictor(torch.load(MODEL_PATH, map_location="cpu"))


# 定義 /predict API 接收的 JSON 格式
# 前端或測試工具要送：
# {
#   "text": "買衛生紙"
# }
class PredictRequest(BaseModel):
    text: str
    user_id: str | None = None


class ParseRequest(BaseModel):
    text: str
    user_id: str | None = None


class FeedbackRequest(BaseModel):
    user_id: str | None = None
    text: str
    predicted_type: Literal["expense", "income"]
    predicted_category: str
    correct_type: Literal["expense", "income"]
    correct_category: str


def clean_transaction_text(text):
    return re.sub(r"^[\s,，、;；/]+|[\s,，、;；/]+$", "", text).strip()


def parse_amount(value):
    amount = float(value)

    if amount.is_integer():
        return int(amount)

    return amount


def parse_transaction_text(text):
    parsed_items, _ = parse_transaction_segments(text)
    return [
        {
            "text": item["text"],
            "amount": item["amount"],
        }
        for item in parsed_items
    ]


def parse_transaction_segments(text):
    normalized_text = normalize_text(text)
    matches = list(re.finditer(r"(?P<description>.*?)(?P<amount>\d+(?:\.\d+)?)(?:\s*元)?", normalized_text))
    items = []
    last_match_end = 0

    for match in matches:
        description = clean_transaction_text(match.group("description"))
        last_match_end = match.end()

        if not description:
            continue

        amount = parse_amount(match.group("amount"))
        items.append({
            "text": description,
            "sourceText": f"{description}{amount}",
            "amount": amount,
        })

    trailing_text = clean_transaction_text(normalized_text[last_match_end:]) if matches else clean_transaction_text(normalized_text)
    unparsed_items = [trailing_text] if trailing_text else []

    return items, unparsed_items


# 首頁 API
# 用來確認服務有沒有正常啟動
@app.get("/")
def home():
    return {
        "message": "Expense Category AI API is running",
        "categories": predictor.label_names
    }


def ensure_parent_directory(path):
    output_path = Path(path)
    if output_path.parent != Path("."):
        output_path.parent.mkdir(parents=True, exist_ok=True)


def read_csv_rows(path):
    input_path = Path(path)
    if not input_path.exists() or input_path.stat().st_size == 0:
        return []

    with input_path.open(encoding="utf-8", newline="") as file:
        return list(csv.DictReader(file))


def write_csv_rows(path, fieldnames, rows):
    output_path = Path(path)
    if output_path.parent != Path("."):
        output_path.parent.mkdir(parents=True, exist_ok=True)

    with output_path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=fieldnames, lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


def find_user_preference(user_id, text, preference_path=USER_PREFERENCES_PATH):
    if not user_id:
        return None

    normalized_text = normalize_text(text)

    for row in read_csv_rows(preference_path):
        if row.get("user_id") == user_id and row.get("normalized_text") == normalized_text:
            return row

    return None


def upsert_user_preference(feedback, preference_path=USER_PREFERENCES_PATH):
    if not feedback.user_id:
        return None

    normalized_text = normalize_text(feedback.text)
    rows = read_csv_rows(preference_path)
    preference_row = {
        "user_id": feedback.user_id.strip(),
        "normalized_text": normalized_text,
        "text": feedback.text.strip(),
        "type": feedback.correct_type,
        "category": feedback.correct_category.strip(),
        "label": combine_label(feedback.correct_type, feedback.correct_category.strip()),
        "feedback_count": "1",
    }

    updated = False
    for row in rows:
        if row.get("user_id") == preference_row["user_id"] and row.get("normalized_text") == normalized_text:
            existing_count = int(row.get("feedback_count") or 0)
            row.update(preference_row)
            row["feedback_count"] = str(existing_count + 1)
            updated = True
            break

    if not updated:
        rows.append(preference_row)

    write_csv_rows(preference_path, PREFERENCE_FIELDS, rows)

    return preference_row


def append_feedback(feedback, feedback_path=FEEDBACK_DATA_PATH, preference_path=USER_PREFERENCES_PATH):
    output_path = Path(feedback_path)
    if output_path.parent != Path("."):
        output_path.parent.mkdir(parents=True, exist_ok=True)

    row = {
        "user_id": (feedback.user_id or "").strip(),
        "normalized_text": normalize_text(feedback.text),
        "text": feedback.text.strip(),
        "predicted_type": feedback.predicted_type,
        "predicted_category": feedback.predicted_category.strip(),
        "predicted_label": combine_label(feedback.predicted_type, feedback.predicted_category.strip()),
        "correct_type": feedback.correct_type,
        "correct_category": feedback.correct_category.strip(),
        "correct_label": combine_label(feedback.correct_type, feedback.correct_category.strip()),
    }

    file_exists = output_path.exists() and output_path.stat().st_size > 0

    with output_path.open("a", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=list(row.keys()), lineterminator="\n")

        if not file_exists:
            writer.writeheader()

        writer.writerow(row)

    upsert_user_preference(feedback, preference_path)

    return row


def apply_user_preference(model_result, user_id, preference):
    if not preference:
        return model_result

    return {
        **model_result,
        "type": preference["type"],
        "category": preference["category"],
        "label": preference["label"],
        "confidence": 1.0,
        "needs_review": False,
        "source": "user_preference",
        "preference_feedback_count": int(preference.get("feedback_count") or 0),
        "model_type": model_result["type"],
        "model_category": model_result["category"],
        "model_label": model_result["label"],
        "user_id": user_id,
    }


def predict_transaction(req, preference_path=USER_PREFERENCES_PATH):
    model_result = predictor.predict(req.text)
    preference = find_user_preference(req.user_id, req.text, preference_path)

    return apply_user_preference(model_result, req.user_id, preference)


def parse_transactions(req, preference_path=USER_PREFERENCES_PATH):
    parsed_items, unparsed_items = parse_transaction_segments(req.text)
    classified_items = []

    for item in parsed_items:
        prediction = predict_transaction(
            PredictRequest(text=item["text"], user_id=req.user_id),
            preference_path=preference_path,
        )
        model_type = prediction.get("model_type", prediction["type"])
        model_category = prediction.get("model_category", prediction["category"])
        model_label = prediction.get("model_label", prediction["label"])
        classified_items.append({
            **prediction,
            "sourceText": item["sourceText"],
            "itemText": item["text"],
            "amount": item["amount"],
            "modelType": model_type.upper(),
            "modelCategory": model_category,
            "modelLabel": model_label,
            "needsReview": prediction["needs_review"],
        })

    return {
        "text": req.text,
        "items": classified_items,
        "unparsedItems": unparsed_items,
    }


# 預測分類 API
# 使用者送一段消費描述，模型回傳預測分類與信心分數
@app.post("/predict")
def predict(req: PredictRequest):
    return predict_transaction(req)


@app.post("/parse")
def parse(req: ParseRequest):
    return parse_transactions(req)


@app.post("/feedback")
def feedback(req: FeedbackRequest):
    saved = append_feedback(req)

    return {
        "saved": True,
        "feedback": saved,
    }
