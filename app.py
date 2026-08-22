"""
app.py
-------
Flask backend for the AI Customer Churn Prediction web app.

Loads the trained Decision Tree model + encoders once at startup and serves:
  /                    Dashboard
  /prediction          Customer Prediction form (GET) + result (POST)
  /analytics           Analytics / charts page
  /performance         Model Performance page
  /history             Prediction History page
  /api/predict         JSON prediction endpoint (used by prediction.html via fetch)
  /api/history/clear    Clears prediction history (POST)

Prediction history is persisted to data/prediction_history.json so it survives
page reloads (and server restarts) without needing a database for this
capstone-scale project.
"""

import json
import os
from datetime import datetime

import joblib
import pandas as pd
from flask import Flask, jsonify, render_template, request

import train_model as tm

APP_DIR = os.path.dirname(os.path.abspath(__file__))
MODEL_PATH = os.path.join(APP_DIR, "model", "churn_model.pkl")
ENCODERS_PATH = os.path.join(APP_DIR, "model", "encoders.pkl")
METRICS_PATH = os.path.join(APP_DIR, "model", "metrics.json")
DASHBOARD_STATS_PATH = os.path.join(APP_DIR, "model", "dashboard_stats.json")
HISTORY_PATH = os.path.join(APP_DIR, "data", "prediction_history.json")

app = Flask(__name__)

_model = None
_encoders_bundle = None


def get_model():
    global _model
    if _model is None:
        if not os.path.exists(MODEL_PATH):
            raise RuntimeError(
                "No trained model found. Run 'python train_model.py' first "
                "(after placing data/customer_churn.csv)."
            )
        _model = joblib.load(MODEL_PATH)
    return _model


def get_encoders():
    global _encoders_bundle
    if _encoders_bundle is None:
        if not os.path.exists(ENCODERS_PATH):
            raise RuntimeError(
                "No trained encoders found. Run 'python train_model.py' first."
            )
        _encoders_bundle = joblib.load(ENCODERS_PATH)
    return _encoders_bundle


def load_json(path, default=None):
    if not os.path.exists(path):
        return default
    with open(path) as f:
        return json.load(f)


def load_history():
    return load_json(HISTORY_PATH, default=[])


def save_history(history):
    os.makedirs(os.path.dirname(HISTORY_PATH), exist_ok=True)
    with open(HISTORY_PATH, "w") as f:
        json.dump(history, f, indent=2)


FORM_FIELDS = [
    "customerID", "gender", "SeniorCitizen", "Partner", "Dependents", "tenure",
    "PhoneService", "MultipleLines", "InternetService", "OnlineSecurity",
    "OnlineBackup", "DeviceProtection", "TechSupport", "StreamingTV",
    "StreamingMovies", "Contract", "PaperlessBilling", "PaymentMethod",
    "MonthlyCharges", "TotalCharges",
]


def run_prediction(payload):
    """Takes a dict of raw form/JSON values, runs full preprocessing through
    the SAME pipeline used at training time, and returns the real model
    prediction + probability. No hard-coded outcomes."""
    model = get_model()
    bundle = get_encoders()
    encoders = bundle["encoders"]

    row = {col: payload.get(col, "") for col in tm.FEATURE_COLUMNS}
    df = pd.DataFrame([row])

    # Coerce numeric fields the same way training does
    df["SeniorCitizen"] = pd.to_numeric(df["SeniorCitizen"], errors="coerce").fillna(0).astype(int)
    df["tenure"] = pd.to_numeric(df["tenure"], errors="coerce").fillna(0)
    df["MonthlyCharges"] = pd.to_numeric(df["MonthlyCharges"], errors="coerce").fillna(0)
    total_charges = pd.to_numeric(df["TotalCharges"], errors="coerce")
    if total_charges.isna().any():
        total_charges = total_charges.fillna(df["tenure"] * df["MonthlyCharges"])
    df["TotalCharges"] = total_charges

    for col in tm.CATEGORICAL_COLUMNS:
        df[col] = df[col].fillna("Unknown").astype(str).str.strip()
        if df[col].iloc[0] == "":
            df[col] = "Unknown"

    X, _ = tm.build_features(df, encoders=encoders, fit=False)

    proba = model.predict_proba(X)[0]
    pred = model.predict(X)[0]
    churn_probability = float(proba[1])  # probability of class 1 = "Yes"/Churn

    prediction_label = "CHURN" if pred == 1 else "NO CHURN"
    risk_level = "HIGH" if churn_probability >= 0.6 else ("MEDIUM" if churn_probability >= 0.35 else "LOW")

    return {
        "prediction": prediction_label,
        "churn": bool(pred == 1),
        "churn_probability": round(churn_probability * 100, 2),
        "risk_level": risk_level,
    }


@app.route("/")
def dashboard():
    stats = load_json(DASHBOARD_STATS_PATH)
    metrics = load_json(METRICS_PATH)
    model_ready = stats is not None and metrics is not None
    return render_template("index.html", stats=stats, metrics=metrics, model_ready=model_ready, active_page="dashboard")


@app.route("/prediction")
def prediction_page():
    model_ready = os.path.exists(MODEL_PATH)
    return render_template("prediction.html", model_ready=model_ready, active_page="prediction")


@app.route("/analytics")
def analytics_page():
    stats = load_json(DASHBOARD_STATS_PATH)
    model_ready = stats is not None
    return render_template("analytics.html", stats=stats, model_ready=model_ready, active_page="analytics")


@app.route("/performance")
def performance_page():
    metrics = load_json(METRICS_PATH)
    model_ready = metrics is not None
    return render_template("performance.html", metrics=metrics, model_ready=model_ready, active_page="performance")


@app.route("/history")
def history_page():
    history = load_history()
    return render_template("history.html", history=list(reversed(history)), active_page="history")


@app.route("/api/predict", methods=["POST"])
def api_predict():
    try:
        payload = request.get_json(force=True) if request.is_json else request.form.to_dict()
        result = run_prediction(payload)

        entry = {
            "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "customer_id": payload.get("customerID", "N/A") or "N/A",
            "prediction": result["prediction"],
            "churn_probability": result["churn_probability"],
            "risk_level": result["risk_level"],
        }
        history = load_history()
        history.append(entry)
        save_history(history)

        return jsonify({"success": True, **result})
    except Exception as exc:  # surface real errors to the UI instead of masking them
        return jsonify({"success": False, "error": str(exc)}), 400


@app.route("/api/history/clear", methods=["POST"])
def api_clear_history():
    save_history([])
    return jsonify({"success": True})


@app.route("/healthz")
def healthz():
    return jsonify({"status": "ok"})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 8080))
    debug = os.environ.get("FLASK_DEBUG", "true").lower() == "true"
    app.run(host="0.0.0.0", port=port, debug=debug)
