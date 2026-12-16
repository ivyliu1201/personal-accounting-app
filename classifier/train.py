import argparse
import csv
import warnings

import joblib
import sklearn
from sklearn.model_selection import GridSearchCV, StratifiedKFold

from model import DEFAULT_MODEL_PATH, VALID_TRANSACTION_TYPES, build_pipeline, combine_label


DEFAULT_TRAINING_DATA_PATH = "training_data.csv"


def load_training_data(csv_path):
    rows = []
    with open(csv_path, encoding="utf-8-sig", newline="") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames != ["text", "type", "category"]:
            raise ValueError("training_data.csv 欄位必須固定為：text,type,category")

        for row in reader:
            text, transaction_type, category = ((row[key] or "").strip() for key in reader.fieldnames)
            if not text or not transaction_type or not category:
                continue
            rows.append({
                "text": text,
                "type": transaction_type,
                "category": category,
                "label": combine_label(transaction_type, category),
            })

    invalid_types = sorted({row["type"] for row in rows} - VALID_TRANSACTION_TYPES)
    if invalid_types:
        raise ValueError(f"training_data.csv type 只能是：expense,income；錯誤值：{invalid_types}")
    if not rows:
        raise ValueError("training_data.csv 至少需要一筆 text,type,category 訓練資料")

    return rows, list(dict.fromkeys(row["label"] for row in rows))


def train(csv_path=DEFAULT_TRAINING_DATA_PATH, model_path=DEFAULT_MODEL_PATH):
    rows, labels = load_training_data(csv_path)
    search = GridSearchCV(
        build_pipeline(c=1),
        {"logreg__C": [1, 10, 100]},
        cv=StratifiedKFold(n_splits=3, shuffle=True, random_state=42),
        scoring="f1_macro",
    )
    # scikit-learn 1.6.1 傳入的 iprint 僅控制求解器日誌，新版 SciPy 已不支援。
    with warnings.catch_warnings():
        warnings.filterwarnings(
            "ignore", message="^Unknown solver options: iprint$", module=r"sklearn\.linear_model\._logistic$",
        )
        search.fit([row["text"] for row in rows], [row["label"] for row in rows])

    checkpoint = {
        "pipeline": search.best_estimator_,
        "labels": labels,
        "sklearn_version": sklearn.__version__,
    }
    joblib.dump(checkpoint, model_path)
    print(f"C={search.best_params_['logreg__C']}")
    print(f"cv_macro_f1={search.best_score_:.4f}")
    print(f"model={model_path}")
    return checkpoint


def parse_args():
    parser = argparse.ArgumentParser(description="Train transaction classifier from CSV data.")
    parser.add_argument("--data", default=DEFAULT_TRAINING_DATA_PATH, help="訓練資料 CSV 路徑")
    parser.add_argument("--output", default=DEFAULT_MODEL_PATH, help="輸出的模型檔路徑")
    return parser.parse_args()


if __name__ == "__main__":
    args = parse_args()
    train(csv_path=args.data, model_path=args.output)
