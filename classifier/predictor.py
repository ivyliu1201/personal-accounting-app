import joblib
import sklearn

from model import REVIEW_THRESHOLD, split_combined_label


def load_predictor(path):
    checkpoint = joblib.load(path)
    version = checkpoint["sklearn_version"]
    if version != sklearn.__version__:
        raise ValueError(f"scikit-learn 版本不符，模型為 {version}，執行環境為 {sklearn.__version__}")
    return TransactionPredictor(checkpoint["pipeline"], checkpoint["labels"])


class TransactionPredictor:
    def __init__(self, pipeline, labels):
        self.pipeline = pipeline
        self.label_names = labels

    def predict(self, text):
        probabilities = self.pipeline.predict_proba([text])[0]
        scores = {
            str(name): float(probability)
            for name, probability in zip(self.pipeline.classes_, probabilities)
        }
        label = max(scores, key=scores.get)
        confidence = scores[label]
        transaction_type, category = split_combined_label(label)
        return {
            "text": text,
            "type": transaction_type,
            "category": category,
            "label": label,
            "confidence": round(confidence, 4),
            "needs_review": confidence < REVIEW_THRESHOLD,
            "scores": {name: round(score, 4) for name, score in scores.items()},
            "source": "model",
        }
