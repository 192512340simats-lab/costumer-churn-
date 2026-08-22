"""
generate_sample_data.py
------------------------
Generates a REALISTIC sample customer_churn.csv modeled on the structure and
statistical patterns of the well-known Telco Customer Churn dataset.

This is only here because no dataset was supplied with the project. It is NOT
required once you drop in your own real customer_churn.csv (e.g. the IBM/Kaggle
"Telco Customer Churn" dataset) — train_model.py will train on whatever CSV is
placed in data/customer_churn.csv, as long as the column names match.

The churn outcome below is generated from underlying probabilistic rules
(tenure, contract type, monthly charges, support services, etc.) plus random
noise — it is NOT hard-coded per row, so the Decision Tree trained on it has
real patterns to learn and a genuine (non-fake) accuracy to report.
"""

import numpy as np
import pandas as pd

RANDOM_SEED = 42
N_CUSTOMERS = 2000


def generate_dataset(n=N_CUSTOMERS, seed=RANDOM_SEED):
    rng = np.random.default_rng(seed)

    customer_id = [f"CUST-{10000 + i}" for i in range(n)]
    gender = rng.choice(["Male", "Female"], size=n)
    senior_citizen = rng.choice([0, 1], size=n, p=[0.84, 0.16])
    partner = rng.choice(["Yes", "No"], size=n, p=[0.48, 0.52])
    dependents = rng.choice(["Yes", "No"], size=n, p=[0.30, 0.70])

    tenure = rng.integers(0, 73, size=n)  # months, 0-72

    phone_service = rng.choice(["Yes", "No"], size=n, p=[0.90, 0.10])
    multiple_lines = np.where(
        phone_service == "No",
        "No phone service",
        rng.choice(["Yes", "No"], size=n),
    )

    internet_service = rng.choice(
        ["DSL", "Fiber optic", "No"], size=n, p=[0.34, 0.44, 0.22]
    )

    def dependent_internet_feature():
        return np.where(
            internet_service == "No",
            "No internet service",
            rng.choice(["Yes", "No"], size=n),
        )

    online_security = dependent_internet_feature()
    online_backup = dependent_internet_feature()
    device_protection = dependent_internet_feature()
    tech_support = dependent_internet_feature()
    streaming_tv = dependent_internet_feature()
    streaming_movies = dependent_internet_feature()

    contract = rng.choice(
        ["Month-to-month", "One year", "Two year"], size=n, p=[0.55, 0.24, 0.21]
    )
    paperless_billing = rng.choice(["Yes", "No"], size=n, p=[0.59, 0.41])
    payment_method = rng.choice(
        [
            "Electronic check",
            "Mailed check",
            "Bank transfer (automatic)",
            "Credit card (automatic)",
        ],
        size=n,
    )

    # Base monthly charge depends on internet service + add-on services
    base_charge = np.select(
        [internet_service == "No", internet_service == "DSL", internet_service == "Fiber optic"],
        [18.0, 55.0, 80.0],
    )
    addon_cost = (
        (online_security == "Yes").astype(int)
        + (online_backup == "Yes").astype(int)
        + (device_protection == "Yes").astype(int)
        + (tech_support == "Yes").astype(int)
        + (streaming_tv == "Yes").astype(int)
        + (streaming_movies == "Yes").astype(int)
    ) * rng.uniform(4, 8, size=n)
    monthly_charges = np.round(base_charge + addon_cost + rng.normal(0, 4, size=n), 2)
    monthly_charges = np.clip(monthly_charges, 18.0, 120.0)

    total_charges = np.round(monthly_charges * tenure + rng.normal(0, 15, size=n), 2)
    total_charges = np.clip(total_charges, 0, None)
    # New customers (tenure 0) commonly have blank/zero total charges, mirroring
    # a real-world data-quality quirk that the preprocessing pipeline must handle.
    total_charges = total_charges.astype(object)
    zero_tenure_idx = np.where(tenure == 0)[0]
    for i in zero_tenure_idx:
        total_charges[i] = ""  # simulate missing value found in real datasets

    # ---- Underlying churn probability model (drives realistic, non-hardcoded labels) ----
    risk = np.zeros(n)
    risk += (tenure < 6) * 0.35
    risk += ((tenure >= 6) & (tenure < 12)) * 0.20
    risk += (tenure > 48) * -0.25

    risk += (contract == "Month-to-month") * 0.30
    risk += (contract == "One year") * -0.05
    risk += (contract == "Two year") * -0.30

    risk += (internet_service == "Fiber optic") * 0.15
    risk += (internet_service == "No") * -0.10

    risk += (tech_support == "No") * 0.10
    risk += (online_security == "No") * 0.08

    risk += (paperless_billing == "Yes") * 0.07
    risk += (payment_method == "Electronic check") * 0.12

    risk += (senior_citizen == 1) * 0.08
    risk += (partner == "No") * 0.05
    risk += (dependents == "No") * 0.04

    risk += (monthly_charges > 80) * 0.10
    risk += (monthly_charges < 40) * -0.08

    # normalize risk into a 0-1 probability with a logistic squash + noise
    noise = rng.normal(0, 0.12, size=n)
    prob = 1 / (1 + np.exp(-(risk + noise - 0.55) * 4))
    churn = (rng.uniform(0, 1, size=n) < prob).astype(int)
    churn_label = np.where(churn == 1, "Yes", "No")

    df = pd.DataFrame(
        {
            "customerID": customer_id,
            "gender": gender,
            "SeniorCitizen": senior_citizen,
            "Partner": partner,
            "Dependents": dependents,
            "tenure": tenure,
            "PhoneService": phone_service,
            "MultipleLines": multiple_lines,
            "InternetService": internet_service,
            "OnlineSecurity": online_security,
            "OnlineBackup": online_backup,
            "DeviceProtection": device_protection,
            "TechSupport": tech_support,
            "StreamingTV": streaming_tv,
            "StreamingMovies": streaming_movies,
            "Contract": contract,
            "PaperlessBilling": paperless_billing,
            "PaymentMethod": payment_method,
            "MonthlyCharges": monthly_charges,
            "TotalCharges": total_charges,
            "Churn": churn_label,
        }
    )
    return df


if __name__ == "__main__":
    df = generate_dataset()
    out_path = "data/customer_churn.csv"
    df.to_csv(out_path, index=False)
    print(f"Generated {len(df)} sample customer records -> {out_path}")
    print(f"Churn rate: {(df['Churn'] == 'Yes').mean() * 100:.1f}%")
