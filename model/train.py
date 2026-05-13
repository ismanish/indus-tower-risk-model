import os
import json
import numpy as np
import pandas as pd
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import classification_report, roc_auc_score
from xgboost import XGBClassifier
import joblib

from risk_model import (
    engineer_features, MODEL_FEATURES, apply_rule_amplifiers,
    classify_tier, get_primary_driver, get_recommended_action,
    estimate_time_to_failure,
)

DATA_DIR = os.path.join(os.path.dirname(__file__), "..", "data")
ARTIFACTS_DIR = os.path.join(os.path.dirname(__file__), "model_artifacts")
os.makedirs(ARTIFACTS_DIR, exist_ok=True)

print("Loading data...")
sites = pd.read_csv(os.path.join(DATA_DIR, "sites.csv"))
telemetry = pd.read_csv(os.path.join(DATA_DIR, "telemetry.csv"))
outages = pd.read_csv(os.path.join(DATA_DIR, "outages.csv"))

print("Engineering features...")
features = engineer_features(sites, telemetry, outages)

# Label: did site have an outage in the most recent 72-hour window?
tel_max_ts = pd.to_datetime(telemetry["timestamp"]).max()
outages["outage_start"] = pd.to_datetime(outages["outage_start"])
recent_outage_sites = set(
    outages[outages["outage_start"] >= tel_max_ts - pd.Timedelta(hours=72)]["site_id"]
)
features["label"] = features["site_id"].isin(recent_outage_sites).astype(int)

print(f"Label distribution:\n{features['label'].value_counts().to_string()}")
print(f"Positive rate: {features['label'].mean():.2%}")

X = features[MODEL_FEATURES].values
y = features["label"].values

scaler = StandardScaler()
X_scaled = scaler.fit_transform(X)

X_train, X_test, y_train, y_test = train_test_split(
    X_scaled, y, test_size=0.2, stratify=y, random_state=42
)

print("\nTraining XGBoost...")
model = XGBClassifier(
    n_estimators=200,
    max_depth=5,
    learning_rate=0.1,
    scale_pos_weight=len(y_train[y_train == 0]) / max(len(y_train[y_train == 1]), 1),
    random_state=42,
    eval_metric="logloss",
)
model.fit(X_train, y_train)

y_pred = model.predict(X_test)
y_proba = model.predict_proba(X_test)[:, 1]

print("\n=== Classification Report ===")
print(classification_report(y_test, y_pred))

auc = roc_auc_score(y_test, y_proba)
print(f"AUC-ROC: {auc:.4f}")

importance = dict(zip(MODEL_FEATURES, model.feature_importances_))
sorted_imp = sorted(importance.items(), key=lambda x: x[1], reverse=True)
print("\n=== Feature Importance (Top 10) ===")
for feat, imp in sorted_imp[:10]:
    print(f"  {feat:40s} {imp:.4f}")

joblib.dump(model, os.path.join(ARTIFACTS_DIR, "xgb_model.pkl"))
joblib.dump(scaler, os.path.join(ARTIFACTS_DIR, "scaler.pkl"))

metrics = {
    "auc_roc": round(auc, 4),
    "classification_report": classification_report(y_test, y_pred, output_dict=True),
    "feature_importance": {k: round(float(v), 4) for k, v in sorted_imp},
}
with open(os.path.join(ARTIFACTS_DIR, "metrics.json"), "w") as f:
    json.dump(metrics, f, indent=2)

print("\nModel artifacts saved.")

# Score all sites — blend ML probability with feature-based risk assessment
print("\nScoring all sites...")
X_all = scaler.transform(features[MODEL_FEATURES].values)
ml_scores = model.predict_proba(X_all)[:, 1]

# Feature-based risk component (current telemetry state)
grid_risk = (1 - features["grid_availability_ratio"].values) * 0.35
battery_risk = (
    (1 - features["battery_soc_current"].values / 100) * 0.15
    + (1 - features["battery_health_score"].values) * 0.10
)
dg_risk = (
    (1 - features["dg_fuel_level_pct_current"].values / 100) * 0.15
    + features["dg_maintenance_overdue"].values * 0.10
    + features["dg_age_risk"].values * 0.05
)
context_risk = features["zone_risk_factor"].values * 0.10

feature_scores = np.clip(grid_risk + battery_risk + dg_risk + context_risk, 0, 1)

# Blend: 40% ML + 60% feature-based for better spread while keeping ML signal
base_scores = 0.4 * ml_scores + 0.6 * feature_scores
final_scores = apply_rule_amplifiers(features, base_scores)

features["risk_score"] = np.round(final_scores, 4)
features["risk_tier"] = features["risk_score"].apply(classify_tier)
features["primary_risk_driver"] = features.apply(get_primary_driver, axis=1)
features["recommended_action"] = features.apply(get_recommended_action, axis=1)
features["estimated_time_to_failure_hrs"] = features.apply(estimate_time_to_failure, axis=1)

output_cols = [
    "site_id", "risk_score", "risk_tier", "primary_risk_driver",
    "recommended_action", "estimated_time_to_failure_hrs",
    "grid_availability_ratio", "battery_soc_current", "battery_health_score",
    "dg_fuel_level_pct_current", "dg_estimated_runtime_hrs",
    "battery_estimated_backup_hrs", "zone_risk_factor", "historical_outage_count_90d",
]
scores_df = features[output_cols]
scores_df.to_csv(os.path.join(DATA_DIR, "site_risk_scores.csv"), index=False)

print(f"\nRisk tier distribution:\n{scores_df['risk_tier'].value_counts().to_string()}")
print(f"\nSite risk scores saved to data/site_risk_scores.csv")
print("Done!")
