import json
import os
import pickle
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.model_selection import train_test_split
from sklearn.metrics import classification_report, f1_score

DATASET = [
    # greeting
    ("hello", "greeting"), ("hi there", "greeting"), ("hey", "greeting"),
    ("good morning", "greeting"), ("good evening", "greeting"), ("howdy", "greeting"),
    ("greetings", "greeting"), ("what's up", "greeting"), ("nice to meet you", "greeting"),
    
    # farewell
    ("bye", "farewell"), ("goodbye", "farewell"), ("see you later", "farewell"),
    ("talk to you soon", "farewell"), ("good night", "farewell"), ("have a good day", "farewell"),
    ("catch you later", "farewell"), ("farewell", "farewell"), ("exit chat", "farewell"),

    # help
    ("help me", "help"), ("what can you do", "help"), ("how does this work", "help"),
    ("can you assist me", "help"), ("features of this bot", "help"), ("guide me", "help"),
    ("i need support", "help"), ("show commands", "help"), ("instructions please", "help"),

    # weather_query
    ("what is the weather today", "weather_query"), ("is it raining outside", "weather_query"),
    ("how hot is it", "weather_query"), ("current temperature", "weather_query"),
    ("forecast for tomorrow", "weather_query"), ("will it snow", "weather_query"),
    ("is it sunny in New York", "weather_query"), ("humidity levels", "weather_query"),

    # general_question
    ("who is the president of france", "general_question"), ("explain quantum mechanics", "general_question"),
    ("how do airplanes fly", "general_question"), ("what is python programming", "general_question"),
    ("tell me about space exploration", "general_question"), ("how to bake sourdough", "general_question"),
    ("who wrote Romeo and Juliet", "general_question"), ("what is machine learning", "general_question")
]

def train_and_save():
    model_dir = os.path.dirname(os.path.abspath(__file__))
    texts = [item[0] for item in DATASET]
    labels = [item[1] for item in DATASET]

    vectorizer = TfidfVectorizer(ngram_range=(1, 2), lowercase=True)
    X = vectorizer.fit_transform(texts)
    y = np.array(labels)

    clf = MultinomialNB(alpha=0.5)
    clf.fit(X, y)

    # Evaluate
    preds = clf.predict(X)
    score = f1_score(y, preds, average='macro')
    print(f"Intent Classifier Training Complete. Macro F1 Score: {score:.4f}")
    print(classification_report(y, preds))

    # Save artifacts
    with open(os.path.join(model_dir, "tfidf_vectorizer.pkl"), "wb") as f:
        pickle.dump(vectorizer, f)
    with open(os.path.join(model_dir, "intent_classifier.pkl"), "wb") as f:
        pickle.dump(clf, f)
    print(f"Model and Vectorizer saved to {model_dir}")

if __name__ == "__main__":
    train_and_save()
