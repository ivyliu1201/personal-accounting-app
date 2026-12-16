import argparse
import json
import statistics
import warnings
from contextlib import redirect_stdout
from pathlib import Path
from time import perf_counter

import torch
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, f1_score
from sklearn.model_selection import GridSearchCV, StratifiedKFold
from sklearn.pipeline import Pipeline

import evaluate
import train
from predictor import TransactionPredictor


def check_overlap(rows, cases):
    training = {train.normalize_text(row["text"]) for row in rows}
    evaluation = {train.normalize_text(case["text"]) for case in cases}
    overlap = sorted(training & evaluation)
    if overlap:
        raise ValueError("評估集與訓練資料重疊：" + "、".join(overlap))


def split_folds(rows, folds, seed):
    splitter = StratifiedKFold(n_splits=folds, shuffle=True, random_state=seed)
    for training, validation in splitter.split(rows, [row["label"] for row in rows]):
        yield [rows[i] for i in training], [rows[i] for i in validation]


def fit_pytorch(rows, seed, epochs):
    torch.manual_seed(seed)
    labels = list(dict.fromkeys(row["label"] for row in rows))
    # 訓練進度僅供 train.py 使用，保留 stdout 給比較表。
    with redirect_stdout(None):
        checkpoint = train.build_checkpoint(rows, labels, epochs)
    return TransactionPredictor(checkpoint)


def fit_sklearn(rows, seed):
    pipeline = Pipeline([
        ("tfidf", TfidfVectorizer(
            analyzer="char", ngram_range=(1, 4), sublinear_tf=True, preprocessor=train.normalize_text,
        )),
        ("logreg", LogisticRegression(max_iter=5000)),
    ])
    search = GridSearchCV(
        pipeline,
        {"logreg__C": [1, 10, 100]},
        cv=StratifiedKFold(n_splits=3, shuffle=True, random_state=seed),
        scoring="f1_macro",
    )
    # scikit-learn 1.6.1 傳入的 iprint 僅控制求解器日誌，新版 SciPy 已不支援。
    with warnings.catch_warnings():
        warnings.filterwarnings(
            "ignore", message="^Unknown solver options: iprint$", module=r"sklearn\.linear_model\._logistic$",
        )
        search.fit([row["text"] for row in rows], [row["label"] for row in rows])
    return search.best_estimator_


def pytorch_prediction(predict):
    def predict_label(text):
        result = predict(text)
        return result["label"], result["confidence"], result["needs_review"]

    return predict_label


def sklearn_prediction(model):
    def predict_label(text):
        probabilities = model.predict_proba([text])[0]
        index = probabilities.argmax()
        confidence = float(probabilities[index])
        return model.classes_[index], confidence, confidence < train.REVIEW_THRESHOLD

    return predict_label


def fit_candidates(rows, seed, epochs):
    start = perf_counter()
    predictor = fit_pytorch(rows, seed, epochs)
    pytorch_seconds = perf_counter() - start

    start = perf_counter()
    logreg = fit_sklearn(rows, seed)
    sklearn_seconds = perf_counter() - start
    return {
        "pytorch_ensemble": (pytorch_prediction(predictor.predict), pytorch_seconds),
        "pytorch_linear": (pytorch_prediction(predictor.predict_model_only), pytorch_seconds),
        "sklearn_logreg": (sklearn_prediction(logreg), sklearn_seconds),
    }


def compute_metrics(expected, predictions):
    if not expected or len(expected) != len(predictions):
        raise ValueError("期望與預測必須非空且筆數相同")

    labels = [label for label, _, _ in predictions]
    reviews = sum(needs_review for _, _, needs_review in predictions)
    # 免確認卻分錯的帳目會直接寫入，是使用者察覺不到的錯誤。
    confident_errors = sum(
        actual != label and not needs_review
        for actual, (label, _, needs_review) in zip(expected, predictions)
    )
    return {
        "accuracy": float(accuracy_score(expected, labels)),
        "macro_f1": float(f1_score(expected, labels, average="macro")),
        "review_rate": reviews / len(expected),
        "confident_error_rate": confident_errors / len(expected),
    }


def evaluate_split(training, validation, seed, epochs):
    expected = [row["label"] for row in validation]
    results = {}
    for name, (predict, fit_seconds) in fit_candidates(training, seed, epochs).items():
        start = perf_counter()
        predictions = [predict(row["text"]) for row in validation]
        elapsed = perf_counter() - start
        results[name] = {
            **compute_metrics(expected, predictions),
            "fit_seconds": fit_seconds,
            "predict_ms_per_item": elapsed * 1000 / len(validation),
        }
    return results


def summarize_folds(results):
    summary = {}
    for name, metrics in results[0].items():
        summary[name] = {}
        for metric in metrics:
            values = [fold[name][metric] for fold in results]
            summary[name][metric] = {
                "mean": statistics.mean(values),
                "std": statistics.pstdev(values),
            }
    return summary


def run_benchmark(rows, cases, folds, seed, epochs):
    check_overlap(rows, cases)
    holdout = [
        {"text": case["text"], "label": train.combine_label(case["expected_type"], case["expected_category"])}
        for case in cases
    ]
    independent = evaluate_split(rows, holdout, seed, epochs)
    fold_results = [
        evaluate_split(training, validation, seed, epochs)
        for training, validation in split_folds(rows, folds, seed)
    ]
    return {
        "training_size": len(rows),
        "evaluation_size": len(cases),
        "folds": folds,
        "seed": seed,
        "epochs": epochs,
        "holdout": independent,
        "cross_validation": summarize_folds(fold_results),
    }


def print_table(title, results):
    columns = list(next(iter(results.values())))
    print("| " + " | ".join([title, *columns]) + " |")
    print("| --- |" + " ---: |" * len(columns))
    for name, metrics in results.items():
        cells = []
        for column in columns:
            value = metrics[column]
            if isinstance(value, dict):
                cells.append(f"{value['mean']:.4f} ± {value['std']:.4f}")
            else:
                cells.append(f"{value:.4f}")
        print("| " + " | ".join([name, *cells]) + " |")


def main(argv=None):
    parser = argparse.ArgumentParser(description="比較記帳分類模型")
    parser.add_argument("--folds", type=int, default=5)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--epochs", type=int, default=train.DEFAULT_EPOCHS)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args(argv)
    if args.output:
        protected = (
            Path(train.DEFAULT_MODEL_PATH),
            Path(train.DEFAULT_TRAINING_DATA_PATH),
            Path(evaluate.DEFAULT_EVALUATION_DATA_PATH),
        )
        for path in protected:
            same_file = args.output.exists() and path.exists() and args.output.samefile(path)
            if same_file or args.output.resolve() == path.resolve():
                parser.error("輸出路徑不可覆寫模型或資料集")

    try:
        rows, _ = train.load_training_data(train.DEFAULT_TRAINING_DATA_PATH)
        cases = evaluate.load_evaluation_data(evaluate.DEFAULT_EVALUATION_DATA_PATH)
        report = run_benchmark(rows, cases, args.folds, args.seed, args.epochs)
    except ValueError as error:
        parser.error(str(error))

    print_table("獨立評估集", report["holdout"])
    print()
    print_table(f"{args.folds} 折交叉驗證", report["cross_validation"])
    if args.output:
        args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
