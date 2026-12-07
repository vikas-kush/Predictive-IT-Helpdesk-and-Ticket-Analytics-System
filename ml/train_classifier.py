import os
import json
import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, classification_report, confusion_matrix, f1_score
from sklearn.model_selection import train_test_split
from sklearn.svm import LinearSVC

from preprocess import combine_ticket_text, create_tfidf_vectorizer

DATA_PATH = "ml/data/it_tickets_dataset.csv"
ARTIFACT_DIR = "ml/artifacts"


def train_and_evaluate():
    os.makedirs(ARTIFACT_DIR, exist_ok=True)
    df = pd.read_csv(DATA_PATH)

    # 1. NLP Feature Extraction
    df["clean_text"] = df.apply(
        lambda row: combine_ticket_text(str(row["title"]), str(row["description"])),
        axis=1,
    )

    X_train_text, X_test_text, y_train, y_test = train_test_split(
        df["clean_text"],
        df["category"],
        test_size=0.20,
        random_state=42,
        stratify=df["category"],
    )

    vectorizer = create_tfidf_vectorizer(max_features=1500)
    X_train = vectorizer.fit_transform(X_train_text)
    X_test = vectorizer.transform(X_test_text)

    # 2. Benchmark Multiple Classifiers (For Dissertation Model Comparison)
    models = {
        "LogisticRegression": LogisticRegression(max_iter=1000, random_state=42),
        "LinearSVC": LinearSVC(random_state=42),
        "RandomForest": RandomForestClassifier(n_estimators=150, random_state=42),
    }

    best_name = None
    best_model = None
    best_f1 = -1.0
    benchmark_results = {}

    print("=== Ticket Category Classification Benchmark ===\n")
    for name, clf in models.items():
        clf.fit(X_train, y_train)
        preds = clf.predict(X_test)
        acc = accuracy_score(y_test, preds)
        macro_f1 = f1_score(y_test, preds, average="macro")
        benchmark_results[name] = {
            "accuracy": round(acc, 4),
            "macro_f1": round(macro_f1, 4),
        }
        print(f"{name:20s} | Accuracy: {acc:.4f} | Macro F1: {macro_f1:.4f}")

        if macro_f1 > best_f1:
            best_f1 = macro_f1
            best_name = name
            best_model = clf

    # 3. Detailed Evaluation of Best Model
    print(f"\nSelected Best Classifier: {best_name} (Macro F1 = {best_f1:.4f})")
    best_preds = best_model.predict(X_test)
    print("\nClassification Report:\n", classification_report(y_test, best_preds))
    print("Confusion Matrix:\n", confusion_matrix(y_test, best_preds))

    # 4. Save Artifacts for FastAPI Integration (Week 12)
    joblib.dump(vectorizer, os.path.join(ARTIFACT_DIR, "category_tfidf.joblib"))
    joblib.dump(best_model, os.path.join(ARTIFACT_DIR, "category_classifier.joblib"))

    metrics_summary = {
        "best_model": best_name,
        "classes": list(best_model.classes_),
        "benchmarks": benchmark_results,
    }
    with open(os.path.join(ARTIFACT_DIR, "classifier_metrics.json"), "w") as f:
        json.dump(metrics_summary, f, indent=2)

    print(f"\nSaved artifacts to {ARTIFACT_DIR}/ (category_tfidf.joblib, category_classifier.joblib, classifier_metrics.json)")


if __name__ == "__main__":
    train_and_evaluate()
