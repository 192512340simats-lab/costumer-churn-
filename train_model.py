"""
train_model.py
----------------
Trains a Decision Tree Classifier on data/customer_churn.csv and saves:
  - model/churn_model.pkl        (trained DecisionTreeClassifier)
  - model/encoders.pkl           (LabelEncoders for each categorical column + feature column order)
  - model/metrics.json           (accuracy, precision, recall, f1, confusion matrix, feature importance)
  - model/dashboard_stats.json   (dataset-level stats used by the Dashboard / Analytics pages)

Run this whenever you add a new/updated data/customer_churn.csv:
    python train_model.py

No prediction values, probabilities, or evaluation metrics in this project are
hard-coded — every number below is computed from the actual dataset and the
actual trained model on an actual held-out test split.
"""

import json
import os

import joblib
import numpy as np
import pandas as pd
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import LabelEncoder
from sklearn.tree import DecisionTreeClassifier

DATA_PATH = os.path.join("data", "customer_churn.csv")
MODEL_DIR = "model"
MODEL_PATH = os.path.join(MODEL_DIR, "churn_model.pkl")
ENCODERS_PATH = os.path.join(MODEL_DIR, "encoders.pkl")
METRICS_PATH = os.path.join(MODEL_DIR, "metrics.json")
DASHBOARD_STATS_PATH = os.path.join(MODEL_DIR, "dashboard_stats.json")

# The feature columns the model is trained on (excludes customerID and the label)
CATEGORICAL_COLUMNS = [
    "gender",
    "Partner",
    "Dependents",
    "PhoneService",
    "MultipleLines",
    "InternetService",
    "OnlineSecurity",
    "OnlineBackup",
    "DeviceProtection",
    "TechSupport",
    "StreamingTV",
    "StreamingMovies",
    "Contract",
    "PaperlessBilling",
    "PaymentMethod",
]
NUMERIC_COLUMNS = ["SeniorCitizen", "tenure", "MonthlyCharges", "TotalCharges"]
FEATURE_COLUMNS = CATEGORICAL_COLUMNS + NUMERIC_COLUMNS
TARGET_COLUMN = "Churn"


def load_and_clean(path=DATA_PATH):
    if not os.path.exists(path):
        raise FileNotFoundError(
            f"Could not find dataset at '{path}'.\n"
            f"Place a customer_churn.csv file at {path} with these columns:\n"
            f"customerID, {', '.join(CATEGORICAL_COLUMNS)}, {', '.join(NUMERIC_COLUMNS)}, {TARGET_COLUMN}\n"
            f"(or run: python generate_sample_data.py  to create a sample dataset)"
        )

    df = pd.read_csv(path)

    missing_cols = [c for c in FEATURE_COLUMNS + [TARGET_COLUMN] if c not in df.columns]
    if missing_cols:
        raise ValueError(
            f"Dataset is missing required column(s): {missing_cols}. "
            f"Expected columns: {FEATURE_COLUMNS + [TARGET_COLUMN]}"
        )

    # --- Handle missing / invalid values ---
    # TotalCharges sometimes arrives as blank strings (e.g. brand-new customers) or
    # otherwise non-numeric; coerce to numeric and impute with tenure * MonthlyCharges
    # as a sensible estimate, falling back to the column median.
    df["TotalCharges"] = pd.to_numeric(df["TotalCharges"], errors="coerce")
    estimated = df["tenure"] * df["MonthlyCharges"]
    df["TotalCharges"] = df["TotalCharges"].fillna(estimated)
    df["TotalCharges"] = df["TotalCharges"].fillna(df["TotalCharges"].median())

    df["MonthlyCharges"] = pd.to_numeric(df["MonthlyCharges"], errors="coerce")
    df["MonthlyCharges"] = df["MonthlyCharges"].fillna(df["MonthlyCharges"].median())

    df["tenure"] = pd.to_numeric(df["tenure"], errors="coerce")
    df["tenure"] = df["tenure"].fillna(df["tenure"].median())

    df["SeniorCitizen"] = pd.to_numeric(df["SeniorCitizen"], errors="coerce").fillna(0).astype(int)

    for col in CATEGORICAL_COLUMNS:
        df[col] = df[col].fillna("Unknown").astype(str).str.strip()

    df[TARGET_COLUMN] = df[TARGET_COLUMN].astype(str).str.strip()
    df = df[df[TARGET_COLUMN].isin(["Yes", "No"])].reset_index(drop=True)

    return df


def build_features(df, encoders=None, fit=True):
    """Encode categorical columns with LabelEncoder. If fit=False, reuse encoders
    and safely map unseen categories to a fallback value (0)."""
    df = df.copy()
    if encoders is None:
        encoders = {}

    for col in CATEGORICAL_COLUMNS:
        if fit:
            le = LabelEncoder()
            df[col] = le.fit_transform(df[col])
            encoders[col] = le
        else:
            le = encoders[col]
            known = set(le.classes_)
            df[col] = df[col].apply(lambda v: v if v in known else le.classes_[0])
            df[col] = le.transform(df[col])

    X = df[FEATURE_COLUMNS]
    return X, encoders


def train():
    os.makedirs(MODEL_DIR, exist_ok=True)
    df = load_and_clean()

    X, encoders = build_features(df, fit=True)
    y = (df[TARGET_COLUMN] == "Yes").astype(int)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    # DecisionTreeClassifier — depth/leaf constraints chosen to reduce overfitting
    # while keeping the tree interpretable (a stated capstone goal).
    model = DecisionTreeClassifier(
        criterion="gini",
        max_depth=6,
        min_samples_leaf=20,
        min_samples_split=10,
        random_state=42,
    )
    model.fit(X_train, y_train)

    y_pred = model.predict(X_test)

    accuracy = accuracy_score(y_test, y_pred)
    precision = precision_score(y_test, y_pred, zero_division=0)
    recall = recall_score(y_test, y_pred, zero_division=0)
    f1 = f1_score(y_test, y_pred, zero_division=0)
    cm = confusion_matrix(y_test, y_pred).tolist()  # [[TN, FP], [FN, TP]]

    feature_importance = sorted(
        zip(FEATURE_COLUMNS, model.feature_importances_.tolist()),
        key=lambda x: x[1],
        reverse=True,
    )

    metrics = {
        "accuracy": round(accuracy, 4),
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "f1_score": round(f1, 4),
        "confusion_matrix": {
            "true_negative": cm[0][0],
            "false_positive": cm[0][1],
            "false_negative": cm[1][0],
            "true_positive": cm[1][1],
        },
        "feature_importance": [
            {"feature": f, "importance": round(imp, 4)} for f, imp in feature_importance
        ],
        "train_size": int(len(X_train)),
        "test_size": int(len(X_test)),
        "tree_depth": int(model.get_depth()),
        "tree_leaves": int(model.get_n_leaves()),
        "model_type": "DecisionTreeClassifier",
    }

    joblib.dump(model, MODEL_PATH)
    joblib.dump({"encoders": encoders, "feature_columns": FEATURE_COLUMNS}, ENCODERS_PATH)
    with open(METRICS_PATH, "w") as f:
        json.dump(metrics, f, indent=2)

    # --- Dashboard / analytics stats, computed straight from the dataset ---
    total_customers = int(len(df))
    churned = int((df[TARGET_COLUMN] == "Yes").sum())
    not_churned = total_customers - churned
    churn_rate = round(churned / total_customers * 100, 2) if total_customers else 0

    # High-risk customers = model predicts churn probability >= 0.6 on the FULL dataset
    full_probs = model.predict_proba(X)[:, 1]
    high_risk_count = int((full_probs >= 0.6).sum())

    def churn_rate_by(col):
        grouped = df.groupby(col)[TARGET_COLUMN].apply(
            lambda s: round((s == "Yes").mean() * 100, 2)
        )
        return grouped.to_dict()

    def counts_by(col):
        return df[col].value_counts().to_dict()

    tenure_bins = pd.cut(
        df["tenure"], bins=[-1, 12, 24, 36, 48, 60, 200],
        labels=["0-12", "13-24", "25-36", "37-48", "49-60", "60+"],
    )
    churn_by_tenure = (
        df.assign(tenure_bin=tenure_bins)
        .groupby("tenure_bin", observed=True)[TARGET_COLUMN]
        .apply(lambda s: round((s == "Yes").mean() * 100, 2))
        .to_dict()
    )

    charge_bins = pd.cut(
        df["MonthlyCharges"], bins=[0, 35, 60, 85, 200],
        labels=["Low (<$35)", "Medium ($35-60)", "High ($60-85)", "Very High ($85+)"],
    )
    churn_by_charges = (
        df.assign(charge_bin=charge_bins)
        .groupby("charge_bin", observed=True)[TARGET_COLUMN]
        .apply(lambda s: round((s == "Yes").mean() * 100, 2))
        .to_dict()
    )

    dashboard_stats = {
        "total_customers": total_customers,
        "churned_customers": churned,
        "non_churned_customers": not_churned,
        "churn_rate": churn_rate,
        "high_risk_customers": high_risk_count,
        "churn_by_contract": churn_rate_by("Contract"),
        "churn_by_internet_service": churn_rate_by("InternetService"),
        "churn_by_tenure_group": {str(k): v for k, v in churn_by_tenure.items()},
        "churn_by_monthly_charges_group": {str(k): v for k, v in churn_by_charges.items()},
        "customers_by_contract": counts_by("Contract"),
        "churn_vs_no_churn": {
            "Churn": churned,
            "No Churn": not_churned,
        },
    }
    with open(DASHBOARD_STATS_PATH, "w") as f:
        json.dump(dashboard_stats, f, indent=2)

    print("Training complete.")
    print(f"  Accuracy:  {accuracy:.4f}")
    print(f"  Precision: {precision:.4f}")
    print(f"  Recall:    {recall:.4f}")
    print(f"  F1 Score:  {f1:.4f}")
    print(f"  Saved model -> {MODEL_PATH}")
    print(f"  Saved encoders -> {ENCODERS_PATH}")
    print(f"  Saved metrics -> {METRICS_PATH}")
    print(f"  Saved dashboard stats -> {DASHBOARD_STATS_PATH}")


if __name__ == "__main__":
    train()
