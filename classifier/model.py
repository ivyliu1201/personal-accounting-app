import re

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import Pipeline


DEFAULT_MODEL_PATH = "transaction_classifier.joblib"
REVIEW_THRESHOLD = 0.65
LABEL_SEPARATOR = "::"
VALID_TRANSACTION_TYPES = {"expense", "income"}


def normalize_text(text):
    return re.sub(r"\s+", " ", str(text).strip())


def combine_label(transaction_type, category):
    return f"{transaction_type}{LABEL_SEPARATOR}{category}"


def split_combined_label(label):
    transaction_type, _, category = label.partition(LABEL_SEPARATOR)
    if transaction_type not in VALID_TRANSACTION_TYPES or not category:
        raise ValueError(f"label 必須使用 type{LABEL_SEPARATOR}category 格式")
    return transaction_type, category


def build_pipeline(c):
    return Pipeline([
        ("tfidf", TfidfVectorizer(
            analyzer="char", ngram_range=(1, 4), sublinear_tf=True, preprocessor=normalize_text,
        )),
        ("logreg", LogisticRegression(C=c, max_iter=5000)),
    ])
