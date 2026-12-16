import torch

from train import (
    REVIEW_THRESHOLD,
    ExpenseClassifier,
    find_embedding_neighbors,
    format_prediction,
    text_to_vector,
)


EMBEDDING_OVERRIDE_MIN_SCORE = 0.55
EMBEDDING_OVERRIDE_MARGIN = 0.08


class TransactionPredictor:
    def __init__(self, checkpoint):
        self.vocab = checkpoint["vocab"]
        self.word_to_id = checkpoint["word_to_id"]
        self.label_names = checkpoint["label_names"]
        self.id_to_label = checkpoint["id_to_label"]
        self.review_threshold = checkpoint.get("feature_config", {}).get("review_threshold", REVIEW_THRESHOLD)
        self.embedding_index = checkpoint.get("embedding_index")
        self.model = ExpenseClassifier(len(self.vocab), len(self.label_names))
        self.model.load_state_dict(checkpoint["model_state_dict"])
        self.model.eval()

    def predict(self, text):
        model_result = self.predict_model_only(text)
        embedding_result = self._build_embedding_prediction(text)
        return self._apply_embedding_prediction(model_result, embedding_result)

    def predict_model_only(self, text):
        vector = text_to_vector(text, self.word_to_id, self.vocab)

        with torch.no_grad():
            output = self.model(vector)
            probabilities = torch.softmax(output, dim=0)

        predicted_id = torch.argmax(probabilities).item()
        predicted_label = self.id_to_label[predicted_id]
        confidence = probabilities[predicted_id].item()
        scores = {
            self.id_to_label[i]: round(prob.item(), 4)
            for i, prob in enumerate(probabilities)
        }

        result = format_prediction(
            text=text,
            predicted_label=predicted_label,
            confidence=confidence,
            scores=scores,
            review_threshold=self.review_threshold,
        )
        result["source"] = "model"

        return result

    def _build_embedding_prediction(self, text):
        neighbors = find_embedding_neighbors(text, self.embedding_index, limit=5)
        if not neighbors:
            return None

        score_by_label = {}
        best_neighbor_by_label = {}
        for neighbor in neighbors:
            label = neighbor["label"]
            score_by_label[label] = score_by_label.get(label, 0.0) + neighbor["similarity"]
            if label not in best_neighbor_by_label or neighbor["similarity"] > best_neighbor_by_label[label]["similarity"]:
                best_neighbor_by_label[label] = neighbor

        ranked_labels = sorted(score_by_label.items(), key=lambda item: item[1], reverse=True)
        if not ranked_labels:
            return None

        top_label, top_score = ranked_labels[0]
        second_score = ranked_labels[1][1] if len(ranked_labels) > 1 else 0.0
        if top_score < EMBEDDING_OVERRIDE_MIN_SCORE or top_score - second_score < EMBEDDING_OVERRIDE_MARGIN:
            return None

        transaction_type, category = top_label.split("::", 1)
        return {
            "type": transaction_type,
            "category": category,
            "label": top_label,
            "confidence": min(1.0, top_score),
            "neighbors": neighbors,
            "matched_text": best_neighbor_by_label[top_label]["text"],
            "score": top_score,
        }

    def _apply_embedding_prediction(self, model_result, embedding_result):
        if not embedding_result:
            return model_result

        if embedding_result["label"] == model_result["label"]:
            confidence = max(float(model_result["confidence"]), float(embedding_result["confidence"]))
            return {
                **model_result,
                "confidence": round(confidence, 4),
                "needs_review": confidence < self.review_threshold,
                "source": "model_embedding",
                "embedding_label": embedding_result["label"],
                "embedding_confidence": round(float(embedding_result["confidence"]), 4),
                "embedding_matched_text": embedding_result["matched_text"],
            }

        if not model_result["needs_review"]:
            return model_result

        return {
            **model_result,
            "type": embedding_result["type"],
            "category": embedding_result["category"],
            "label": embedding_result["label"],
            "confidence": round(float(embedding_result["confidence"]), 4),
            "needs_review": False,
            "source": "embedding",
            "model_type": model_result["type"],
            "model_category": model_result["category"],
            "model_label": model_result["label"],
            "model_confidence": model_result["confidence"],
            "embedding_matched_text": embedding_result["matched_text"],
        }
