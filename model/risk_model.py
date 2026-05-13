import numpy as np
import pandas as pd


ZONE_RISK = {"deep_rural": 1.0, "rural": 0.7, "semi_urban": 0.4, "urban": 0.15}

ACTIONS = {
    "dg_fuel_critical": "Urgent: Schedule DG refueling within 4 hours",
    "dg_maintenance": "DG maintenance overdue — schedule service immediately",
    "dg_aging": "DG approaching end-of-life — plan replacement",
    "battery_low": "Battery critically low — dispatch mobile power unit",
    "battery_health": "Battery replacement recommended — health below 40%",
    "battery_temp": "Battery temperature anomaly detected — check ventilation",
    "grid_unstable": "Extended grid outage zone — pre-position backup resources",
    "multiple": "Multiple risk factors — escalate to regional operations",
}


def engineer_features(sites_df, telemetry_df, outages_df):
    features = sites_df[["site_id", "circle", "zone", "num_tenants",
                          "site_load_kw", "battery_type", "battery_capacity_ah",
                          "battery_age_months", "dg_capacity_kva", "dg_tank_capacity_liters",
                          "dg_age_months", "last_dg_service_days_ago",
                          "grid_availability_hrs"]].copy()

    tel = telemetry_df.copy()
    tel["timestamp"] = pd.to_datetime(tel["timestamp"])
    tel["grid_on"] = (tel["grid_status"] == "ON").astype(int)
    tel["dg_on"] = tel["dg_running"].astype(int)

    last_ts = tel["timestamp"].max()
    recent_24h = tel[tel["timestamp"] >= last_ts - pd.Timedelta(hours=24)]
    recent_6h = tel[tel["timestamp"] >= last_ts - pd.Timedelta(hours=6)]
    latest = tel.sort_values("timestamp").groupby("site_id").last()

    # Grid features
    grid_agg = recent_24h.groupby("site_id").agg(
        grid_outage_frequency_24h=("grid_on", lambda x: (x.diff().fillna(0) == -1).sum()),
        grid_availability_ratio=("grid_on", "mean"),
        low_voltage_events_24h=("grid_voltage", lambda x: ((x > 0) & (x < 200)).sum()),
        grid_stability_score=("grid_on", lambda x: x.diff().fillna(0).abs().sum()),
    )

    # Battery features
    battery_soc_trend = recent_6h.groupby("site_id")["battery_soc_pct"].apply(
        lambda x: np.polyfit(range(len(x)), x.values, 1)[0] if len(x) > 1 else 0
    ).rename("battery_soc_trend")

    battery_latest = latest[["battery_soc_pct", "battery_temp_c"]].rename(
        columns={"battery_soc_pct": "battery_soc_current", "battery_temp_c": "battery_temp_current"})

    # DG features
    dg_latest = latest[["dg_fuel_level_pct", "dg_runtime_hrs_cumulative"]].rename(
        columns={"dg_fuel_level_pct": "dg_fuel_level_pct_current"})

    # Outage history — count per site in last 90 days
    if len(outages_df) > 0:
        outages_df = outages_df.copy()
        outages_df["outage_start"] = pd.to_datetime(outages_df["outage_start"])
        recent_outages = outages_df[outages_df["outage_start"] >= last_ts - pd.Timedelta(days=90)]
        outage_counts = recent_outages.groupby("site_id").size().rename("historical_outage_count_90d")
    else:
        outage_counts = pd.Series(dtype=int, name="historical_outage_count_90d")

    features = features.set_index("site_id")
    features = features.join(grid_agg).join(battery_soc_trend).join(battery_latest).join(dg_latest)
    features = features.join(outage_counts)
    features["historical_outage_count_90d"] = features["historical_outage_count_90d"].fillna(0)

    # Derived features
    features["zone_risk_factor"] = features["zone"].map(ZONE_RISK)

    age_factor = features["battery_age_months"] / 60
    type_factor = (features["battery_type"] == "VRLA").astype(float) * 0.2
    temp_factor = np.clip((features["battery_temp_current"] - 35) / 20, 0, 1) * 0.3
    features["battery_health_score"] = np.clip(1.0 - age_factor * 0.5 - type_factor - temp_factor, 0, 1)

    features["battery_estimated_backup_hrs"] = (
        (features["battery_soc_current"] / 100)
        * (features["battery_capacity_ah"] * 48 / 1000)
        / features["site_load_kw"]
        * features["battery_health_score"]
    )

    consumption_rate_l_per_hr = features["site_load_kw"] * 0.4
    fuel_liters = features["dg_fuel_level_pct_current"] / 100 * features["dg_tank_capacity_liters"]
    features["dg_estimated_runtime_hrs"] = fuel_liters / consumption_rate_l_per_hr.clip(lower=0.1)

    features["dg_maintenance_overdue"] = (features["last_dg_service_days_ago"] > 90).astype(int)
    features["dg_age_risk"] = np.clip(features["dg_age_months"] / 84, 0, 1)
    features["battery_temp_anomaly"] = (features["battery_temp_current"] > 45).astype(int)
    features["season_factor"] = 0.7  # placeholder — would use actual month

    features = features.fillna(0)
    return features.reset_index()


MODEL_FEATURES = [
    "grid_outage_frequency_24h", "grid_availability_ratio", "low_voltage_events_24h",
    "grid_stability_score", "battery_soc_current", "battery_soc_trend",
    "battery_health_score", "battery_estimated_backup_hrs", "battery_temp_anomaly",
    "dg_fuel_level_pct_current", "dg_estimated_runtime_hrs", "dg_maintenance_overdue",
    "dg_age_risk", "zone_risk_factor", "historical_outage_count_90d",
    "site_load_kw", "battery_age_months", "dg_age_months", "last_dg_service_days_ago",
    "grid_availability_hrs", "season_factor",
]


def apply_rule_amplifiers(features_df, base_scores):
    scores = base_scores.copy()

    mask1 = (features_df["battery_soc_current"] < 15) & (features_df["dg_fuel_level_pct_current"] < 10)
    scores[mask1] *= 2.5

    mask2 = (features_df["grid_availability_ratio"] < 0.3) & (features_df["battery_health_score"] < 0.4)
    scores[mask2] *= 2.0

    mask3 = (features_df["dg_maintenance_overdue"] == 1) & (features_df["dg_age_months"] > 60)
    scores[mask3] *= 1.5

    return np.clip(scores, 0, 1)


def classify_tier(score):
    if score > 0.8:
        return "CRITICAL"
    elif score > 0.6:
        return "HIGH"
    elif score > 0.3:
        return "MEDIUM"
    return "LOW"


def get_primary_driver(row):
    grid_risk = (1 - row["grid_availability_ratio"]) * 0.4 + row["grid_stability_score"] * 0.01
    battery_risk = (1 - row["battery_soc_current"] / 100) * 0.3 + (1 - row["battery_health_score"]) * 0.3
    dg_risk = (1 - row["dg_fuel_level_pct_current"] / 100) * 0.3 + row["dg_maintenance_overdue"] * 0.3

    risks = {"grid": grid_risk, "battery": battery_risk, "dg": dg_risk}
    return max(risks, key=risks.get)


def get_recommended_action(row):
    actions = []
    if row["dg_fuel_level_pct_current"] < 15:
        actions.append(ACTIONS["dg_fuel_critical"])
    if row["dg_maintenance_overdue"]:
        actions.append(ACTIONS["dg_maintenance"])
    if row["battery_soc_current"] < 20:
        actions.append(ACTIONS["battery_low"])
    if row["battery_health_score"] < 0.4:
        actions.append(ACTIONS["battery_health"])
    if row["battery_temp_anomaly"]:
        actions.append(ACTIONS["battery_temp"])
    if row["grid_availability_ratio"] < 0.3:
        actions.append(ACTIONS["grid_unstable"])
    if len(actions) >= 3:
        return ACTIONS["multiple"]
    return actions[0] if actions else "No immediate action required"


def estimate_time_to_failure(row):
    battery_hrs = row["battery_estimated_backup_hrs"]
    dg_hrs = row["dg_estimated_runtime_hrs"]
    if row["grid_availability_ratio"] > 0.8:
        return round(battery_hrs + dg_hrs + 24, 1)
    return round(battery_hrs + dg_hrs, 1)
