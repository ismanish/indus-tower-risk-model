import os
from typing import Optional

import pandas as pd
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

app = FastAPI(title="Indus Tower Risk Intelligence API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

DATA_DIR = os.environ.get("DATA_DIR", os.path.join(os.path.dirname(__file__), "..", "data"))

sites_df = pd.read_csv(os.path.join(DATA_DIR, "sites.csv"))
telemetry_df = pd.read_csv(os.path.join(DATA_DIR, "telemetry.csv"))
scores_df = pd.read_csv(os.path.join(DATA_DIR, "site_risk_scores.csv"))
outages_df = pd.read_csv(os.path.join(DATA_DIR, "outages.csv"))

merged = sites_df.merge(scores_df, on="site_id", how="left")


@app.get("/api/health")
def health():
    return {"status": "ok", "sites": len(sites_df)}


@app.get("/api/summary")
def summary():
    tier_counts = merged["risk_tier"].value_counts().to_dict()
    grid_outages = int((telemetry_df.groupby("site_id")["grid_status"].last() == "OFF").sum())
    fuel_critical = int((merged["dg_fuel_level_pct_current"] < 15).sum())

    top_circles = (
        merged.groupby("circle")["risk_score"]
        .mean()
        .sort_values(ascending=False)
        .head(5)
        .reset_index()
        .rename(columns={"risk_score": "avg_risk"})
        .to_dict("records")
    )

    return {
        "total_sites": len(merged),
        "critical": tier_counts.get("CRITICAL", 0),
        "high": tier_counts.get("HIGH", 0),
        "medium": tier_counts.get("MEDIUM", 0),
        "low": tier_counts.get("LOW", 0),
        "avg_risk_score": round(merged["risk_score"].mean(), 4),
        "grid_outages_active": grid_outages,
        "dg_fuel_critical": fuel_critical,
        "top_risk_circles": top_circles,
    }


@app.get("/api/sites")
def get_sites(
    circle: Optional[str] = None,
    risk_tier: Optional[str] = None,
    zone: Optional[str] = None,
    sort_by: str = Query(default="risk_score"),
    limit: int = Query(default=50, le=500),
    offset: int = Query(default=0),
):
    df = merged.copy()
    if circle:
        df = df[df["circle"] == circle]
    if risk_tier:
        df = df[df["risk_tier"] == risk_tier]
    if zone:
        df = df[df["zone"] == zone]

    if sort_by in df.columns:
        ascending = sort_by not in ("risk_score",)
        df = df.sort_values(sort_by, ascending=ascending)

    total = len(df)
    df = df.iloc[offset : offset + limit]

    cols = [
        "site_id", "site_name", "circle", "zone", "site_type",
        "num_tenants", "risk_score", "risk_tier", "primary_risk_driver",
        "recommended_action", "estimated_time_to_failure_hrs",
        "latitude", "longitude",
    ]
    return {
        "total": total,
        "limit": limit,
        "offset": offset,
        "sites": df[cols].to_dict("records"),
    }


@app.get("/api/sites/{site_id}")
def get_site(site_id: str):
    row = merged[merged["site_id"] == site_id]
    if row.empty:
        return {"error": "Site not found"}
    site = row.iloc[0].to_dict()

    site_outages = outages_df[outages_df["site_id"] == site_id].sort_values(
        "outage_start", ascending=False
    ).head(10).to_dict("records")

    for k, v in site.items():
        if pd.isna(v):
            site[k] = None

    return {**site, "recent_outages": site_outages}


@app.get("/api/sites/{site_id}/telemetry")
def get_telemetry(site_id: str):
    tel = telemetry_df[telemetry_df["site_id"] == site_id].copy()
    if tel.empty:
        return {"error": "No telemetry for site"}
    tel = tel.sort_values("timestamp")
    cols = [
        "timestamp", "grid_status", "grid_voltage", "battery_soc_pct",
        "battery_voltage", "battery_temp_c", "dg_running", "dg_fuel_level_pct",
        "dg_runtime_hrs_cumulative", "dg_engine_temp_c", "rectifier_load_pct",
        "ambient_temp_c", "humidity_pct", "door_status",
    ]
    return {"site_id": site_id, "telemetry": tel[cols].to_dict("records")}


@app.get("/api/risk-distribution")
def risk_distribution():
    by_circle = (
        merged.groupby(["circle", "risk_tier"]).size().unstack(fill_value=0)
        .reset_index().to_dict("records")
    )
    by_zone = (
        merged.groupby(["zone", "risk_tier"]).size().unstack(fill_value=0)
        .reset_index().to_dict("records")
    )
    overall = merged["risk_tier"].value_counts().to_dict()

    return {
        "by_circle": by_circle,
        "by_zone": by_zone,
        "overall": overall,
    }


@app.get("/api/alerts")
def alerts():
    top = merged.nlargest(50, "risk_score")
    cols = [
        "site_id", "site_name", "circle", "zone", "risk_score", "risk_tier",
        "primary_risk_driver", "recommended_action",
        "estimated_time_to_failure_hrs",
    ]
    return {"alerts": top[cols].to_dict("records")}


@app.get("/api/map-data")
def map_data():
    cols = ["site_id", "latitude", "longitude", "risk_score", "risk_tier"]
    return {"sites": merged[cols].to_dict("records")}


STATIC_DIR = os.path.join(os.path.dirname(__file__), "..", "frontend", "dist")
if os.path.isdir(STATIC_DIR):
    app.mount("/assets", StaticFiles(directory=os.path.join(STATIC_DIR, "assets")), name="assets")

    @app.get("/{full_path:path}")
    def serve_frontend(full_path: str):
        file_path = os.path.join(STATIC_DIR, full_path)
        if os.path.isfile(file_path):
            return FileResponse(file_path)
        return FileResponse(os.path.join(STATIC_DIR, "index.html"))


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
