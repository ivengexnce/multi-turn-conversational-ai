import os
import pickle
import numpy as np

class IntentService:
    def __init__(self):
        base_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        model_dir = os.path.join(base_dir, "model")
        vec_path = os.path.join(model_dir, "tfidf_vectorizer.pkl")
        clf_path = os.path.join(model_dir, "intent_classifier.pkl")

        if os.path.exists(vec_path) and os.path.exists(clf_path):
            with open(vec_path, "rb") as f:
                self.vectorizer = pickle.load(f)
            with open(clf_path, "rb") as f:
                self.clf = pickle.load(f)
        else:
            self.vectorizer = None
            self.clf = None

    def predict(self, text: str):
        if not self.vectorizer or not self.clf:
            return {"intent": "general_question", "confidence": 0.5, "bypass": True}

        features = self.vectorizer.transform([text])
        probabilities = self.clf.predict_proba(features)[0]
        max_idx = int(np.argmax(probabilities))
        confidence = float(probabilities[max_idx])
        intent = self.clf.classes_[max_idx]

        # If confidence is below 0.6, route directly to Gemini LLM
        bypass = confidence < 0.60

        return {
            "intent": intent,
            "confidence": round(confidence, 4),
            "bypass": bypass
        }
