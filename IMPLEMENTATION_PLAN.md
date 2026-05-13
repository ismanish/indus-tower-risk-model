# Indus Tower — Site Downtime Risk Model: Implementation Plan

> **Audience for this plan**: Claude Code (autonomous execution). Every section is a self-contained task. Execute them in order. Azure CLI is pre-authenticated.

---

## 1. Project Context & Research Summary

Indus Towers Limited is India's largest telecom tower company — ~2.6 lakh towers, ~4.2 lakh co-locations across all 22 telecom circles. Major customers: Airtel, Jio, Vi. Headquartered in Gurugram. Subsidiary of Bharti Airtel (50%+ stake).

**Power architecture at each tower site:**
1. **Grid Power (EB — Electricity Board)**: Primary source from state electricity boards. Availability varies wildly — 22-24 hrs/day in urban, 8-16 hrs/day in rural, 4-10 hrs/day in deep rural.
2. **Battery Bank (VRLA/Li-ion)**: Kicks in on grid failure. Typical backup: **4 hours** at full load. IoT sensors track voltage, charge cycles, temperature, state-of-charge (SoC).
3. **Diesel Generator (DG)**: Activates when battery depletes. Runtime: **~24 hours** on a full tank (depends on load & tank capacity ~200L). Monitored via IoT — fuel level, runtime hours, engine temp, RPM.

**Risk = likelihood of ALL THREE power sources failing**, leading to complete site down (active equipment offline, tenants lose service).

**IoT telemetry collected per site**: grid voltage/frequency, battery SoC/voltage/temp, DG fuel level/runtime/engine temp, ambient temperature, humidity, site door status, rectifier load, AC energy meter readings. Data typically pushed every 5-15 minutes to Tower Operations Center (TOC).

---

## 2. Project Structure

```
indus-tower-risk-model/
├── data/
│   ├── generate_synthetic_data.py      # Realistic synthetic data generator
│   └── sites.csv / telemetry.csv / outages.csv  # Generated datasets
├── model/
│   ├── risk_model.py                   # Risk scoring engine
│   ├── train.py                        # Model training script
│   └── model_artifacts/                # Saved model + scaler
├── api/
│   ├── app.py                          # FastAPI backend
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── App.jsx
│   │   ├── components/
│   │   │   ├── Dashboard.jsx           # Main dashboard
│   │   │   ├── RiskMap.jsx             # India map with risk heatmap
│   │   │   ├── SiteDetail.jsx          # Individual site drill-down
│   │   │   ├── RiskDistribution.jsx    # Risk distribution charts
│   │   │   ├── AlertsPanel.jsx         # High-risk sites alert feed
│   │   │   └── MetricsBar.jsx          # Top-level KPIs
│   │   └── utils/
│   ├── package.json
│   ├── Dockerfile
│   └── vite.config.js
├── infra/
│   └── deploy.sh                       # Azure deployment script
├── explanation.md                      # 2-page risk model explainer
└── README.md
```

---

## 3. Synthetic Data Generation (`data/generate_synthetic_data.py`)

Generate 3 datasets that mirror real Indus Towers telemetry. Use Python with pandas + numpy.

### 3.1 `sites.csv` — 5,000 tower sites (representative sample of 2.6L)

| Column | Description | Realistic Values |
|---|---|---|
| `site_id` | Unique ID | `IND-{circle_code}-{5_digit_seq}` e.g. `IND-DL-00142` |
| `site_name` | Location name | Generate from real Indian city/area names |
| `circle` | Telecom circle | All 22 circles: Delhi, Mumbai, Karnataka, Tamil Nadu, AP, Gujarat, Maharashtra, Kolkata, Punjab, Haryana, UP East, UP West, Rajasthan, MP, West Bengal, Bihar, Orissa, Assam, NE, HP, J&K, Kerala |
| `site_type` | Tower type | `GBT` (Ground Based), `RTT` (Rooftop), `GBM` (Monopole) — distribution: 55%, 30%, 15% |
| `latitude` / `longitude` | Coordinates | Realistic coords within respective circle boundaries |
| `zone` | Urban/Rural | `urban`, `semi_urban`, `rural`, `deep_rural` — distribution: 25%, 30%, 30%, 15% |
| `num_tenants` | Co-located operators | 1-4 (mean 2.2) |
| `grid_availability_hrs` | Avg daily grid hrs | Urban: 20-24, Semi-urban: 14-20, Rural: 8-16, Deep-rural: 4-10 |
| `battery_type` | Battery tech | `VRLA` (70%), `Li-ion` (30%) |
| `battery_capacity_ah` | Capacity in Ah | VRLA: 150-200, Li-ion: 100-150 |
| `battery_age_months` | Age | 1-60 months |
| `dg_capacity_kva` | Generator rating | 10, 15, 20, 25 kVA |
| `dg_tank_capacity_liters` | Tank size | 150-300L |
| `dg_age_months` | Age | 1-84 months |
| `last_dg_service_days_ago` | Days since service | 1-180 |
| `site_load_kw` | Average load | 2-8 kW |
| `commissioned_date` | When site went live | 2008-2025 |

### 3.2 `telemetry.csv` — 30 days of telemetry snapshots (hourly, sampled)

For manageable size, generate **72 hourly snapshots per site** (3 days of dense data for the most recent period). Total: ~360,000 rows.

| Column | Realistic Values |
|---|---|
| `site_id` | FK to sites |
| `timestamp` | Hourly for 72 hours |
| `grid_status` | `ON`/`OFF` — follows probabilistic pattern based on `grid_availability_hrs` with time-of-day weighting (more outages 6-10 PM) |
| `grid_voltage` | When ON: 180-250V (with low-voltage events <200V in rural) |
| `battery_soc_pct` | 0-100% — drops during grid outage, recharges when grid returns. Rate depends on load and battery health |
| `battery_voltage` | 46-54V (48V nominal system) |
| `battery_temp_c` | 25-55°C — higher in summer, indoor/outdoor |
| `dg_running` | `TRUE`/`FALSE` — starts when battery SoC < 20% |
| `dg_fuel_level_pct` | 0-100% — depletes when running (~4L/hr at avg load) |
| `dg_runtime_hrs_cumulative` | Cumulative engine hours |
| `dg_engine_temp_c` | When running: 80-105°C |
| `rectifier_load_pct` | 40-90% |
| `ambient_temp_c` | 15-48°C depending on circle and season |
| `humidity_pct` | 30-95% |
| `door_status` | `CLOSED` (98%), `OPEN` (2%) |

**Key data realism rules:**
- Grid outage patterns must correlate with `zone` and `circle` (Bihar/UP have worse grid than Delhi/Mumbai).
- Battery SoC must follow physics — discharge when grid is off, recharge when grid is on, degraded capacity for old batteries.
- DG should auto-start only when battery falls below threshold (20%), and fuel should deplete realistically.
- Inject ~3-5% of sites with anomalous patterns: stuck sensors, sudden fuel drops (theft), battery not holding charge, DG failing to start.

### 3.3 `outages.csv` — Historical site-down events (past 6 months)

~800-1,200 complete outage events across the 5,000 sites.

| Column | Description |
|---|---|
| `site_id` | FK to sites |
| `outage_start` | Timestamp |
| `outage_end` | Timestamp (duration: 30 min to 48 hrs) |
| `outage_duration_hrs` | Derived |
| `root_cause` | `grid_extended_outage`, `battery_failure`, `dg_fuel_empty`, `dg_mechanical_failure`, `dg_start_failure`, `multiple_failures` |
| `was_predicted` | `TRUE`/`FALSE` (all FALSE — this model is the new capability) |

**Distribution of root causes**: grid_extended_outage: 35%, dg_fuel_empty: 25%, battery_failure: 15%, dg_mechanical_failure: 12%, dg_start_failure: 8%, multiple_failures: 5%.

Sites in deep_rural with old batteries and poorly maintained DGs should have significantly higher outage rates.

---

## 4. Risk Model (`model/risk_model.py`)

### 4.1 Feature Engineering

From the raw data, compute these features per site:

**Grid Risk Features:**
- `grid_outage_frequency_24h`: Number of grid outages in last 24h
- `grid_outage_avg_duration_hrs`: Average grid outage duration
- `grid_availability_ratio`: Actual grid uptime / 24
- `low_voltage_events_24h`: Count of voltage < 200V
- `grid_stability_score`: Variance in grid on/off transitions

**Battery Risk Features:**
- `battery_soc_current`: Latest SoC reading
- `battery_soc_trend`: Slope of SoC over last 6 hours (negative = draining)
- `battery_health_score`: Function of age, type, temp exposure, charge cycles — VRLA degrades faster in heat
- `battery_estimated_backup_hrs`: (current SoC * rated capacity) / site_load — adjusted for battery health
- `battery_temp_anomaly`: 1 if temp > 45°C

**DG Risk Features:**
- `dg_fuel_level_pct`: Current fuel level
- `dg_estimated_runtime_hrs`: Fuel remaining / consumption rate
- `dg_last_successful_start`: Hours since last known successful DG start
- `dg_maintenance_overdue`: 1 if last_service > 90 days or cumulative_hrs > service_interval
- `dg_age_risk`: Normalized age factor
- `dg_start_reliability`: Success rate of DG starts in last 30 days (from outage data)

**Site Context Features:**
- `zone_risk_factor`: deep_rural=1.0, rural=0.7, semi_urban=0.4, urban=0.15
- `num_tenants`: Higher = more impact (not risk, but prioritization weight)
- `season_factor`: Summer months with peak temps increase battery degradation and grid stress
- `historical_outage_count_90d`: From outage data

### 4.2 Risk Scoring Model

Build a **two-layer model**:

**Layer 1 — Gradient Boosted Classifier (XGBoost)**
- Target: Binary — did this site experience a complete outage within the next 24 hours? (labeled from `outages.csv`)
- Output: Probability score (0.0 to 1.0)
- Train/test split: 80/20, stratified

**Layer 2 — Rule-based risk amplifiers** (domain logic overlay)
- If `battery_soc < 15%` AND `dg_fuel_level < 10%` → multiply risk by 2.5
- If `grid_availability_ratio < 0.3` AND `battery_health_score < 0.4` → multiply risk by 2.0
- If `dg_maintenance_overdue` AND `dg_age_months > 60` → multiply risk by 1.5
- Cap final score at 1.0

**Final output per site:**
- `risk_score`: 0.0 to 1.0
- `risk_tier`: `CRITICAL` (>0.8), `HIGH` (0.6-0.8), `MEDIUM` (0.3-0.6), `LOW` (<0.3)
- `primary_risk_driver`: Which subsystem contributes most (grid/battery/dg)
- `recommended_action`: Text string — e.g. "Urgent: Schedule DG refueling within 4 hours", "Battery replacement recommended — health below 40%"
- `estimated_time_to_failure_hrs`: Hours until all backup exhausted at current drain rate

### 4.3 Training Script (`model/train.py`)

- Load all three CSVs
- Engineer features
- Train XGBoost with hyperparameter tuning (simple grid search)
- Save model + scaler to `model/model_artifacts/`
- Print classification report and feature importance
- Generate scored output for all 5,000 sites as `data/site_risk_scores.csv`

---

## 5. FastAPI Backend (`api/app.py`)

Lightweight API serving the pre-computed risk scores and telemetry.

### Endpoints:

| Method | Path | Description |
|---|---|---|
| `GET` | `/api/health` | Health check |
| `GET` | `/api/summary` | Aggregate KPIs: total sites, critical/high/medium/low counts, avg risk score, top risk circles |
| `GET` | `/api/sites` | Paginated site list with risk scores. Query params: `circle`, `risk_tier`, `zone`, `sort_by`, `limit`, `offset` |
| `GET` | `/api/sites/{site_id}` | Full site detail: all features, telemetry history, risk breakdown |
| `GET` | `/api/sites/{site_id}/telemetry` | Time-series telemetry for charts |
| `GET` | `/api/risk-distribution` | Risk distribution by circle, zone, risk_tier — for charts |
| `GET` | `/api/alerts` | Top 50 highest-risk sites with recommended actions |
| `GET` | `/api/map-data` | site_id, lat, lng, risk_score, risk_tier for all sites — for map rendering |

**Implementation notes:**
- Load CSVs into pandas DataFrames at startup (no DB needed for demo)
- Use FastAPI with uvicorn
- Enable CORS for frontend
- Dockerfile: python:3.11-slim, install requirements, expose port 8000

---

## 6. React Frontend (`frontend/`)

**This is a CTO-level demo dashboard. It must look premium and production-grade.** Use Vite + React + Tailwind CSS. No boilerplate look.

### 6.1 Design Direction

- **Aesthetic**: Dark theme, industrial-meets-data. Think Bloomberg Terminal meets modern SaaS. Deep navy/charcoal background (#0B1120), accent color: electric amber (#F59E0B) for critical, teal (#06B6D4) for healthy.
- **Typography**: Use `"JetBrains Mono"` for data/numbers, `"Plus Jakarta Sans"` (from Google Fonts) for headings/body.
- **Feel**: Dense with data but not cluttered. Generous spacing between sections, tight spacing within data cards. Glass-morphism cards with subtle borders.

### 6.2 Layout & Components

**Top Bar — `MetricsBar.jsx`**
- Row of 6 KPI cards: Total Sites (5,000), Critical Sites (count, pulsing red dot), High Risk (count), Avg Risk Score, Grid Outages Active, DG Fuel Critical
- Each card shows value + sparkline trend (tiny line chart)
- Indus Towers branding: Company name + "Risk Intelligence Platform" subtitle

**Main Area — 2 column layout**

**Left Column (60%):**

`RiskMap.jsx` — India Map Heatmap
- Use a simplified SVG map of India or a coordinate-based scatter plot on an India outline
- Plot all 5,000 sites as dots, color-coded by risk_tier (red/orange/yellow/green)
- Cluster nearby sites at zoom-out, expand on zoom-in
- Click a dot → opens SiteDetail panel
- Circle-level risk shading as background layer
- This is the hero visual — it should look impressive

`RiskDistribution.jsx` — Below the map
- Horizontal bar chart: Risk distribution by telecom circle (stacked by tier)
- Donut chart: Overall risk tier distribution
- Small multiples: Risk by zone type (urban/semi-urban/rural/deep_rural)
- Use Recharts library

**Right Column (40%):**

`AlertsPanel.jsx` — Live Alert Feed
- Scrollable list of top 50 critical/high-risk sites
- Each card shows: site_id, circle, risk_score (color-coded badge), primary_risk_driver, recommended_action, estimated_time_to_failure
- Cards sorted by risk_score descending
- Subtle animation: new critical alerts pulse

`SiteDetail.jsx` — Slide-over panel (opens on site click)
- Site header: ID, name, circle, zone, tenants, commissioned date
- Risk gauge: Large circular gauge showing risk score with tier label
- Power chain visualization: Grid → Battery → DG, showing status of each (green/amber/red) with current values
- Telemetry charts (time-series): Grid status, Battery SoC, DG fuel level over last 72 hours — stacked vertically
- Risk breakdown: Horizontal bar showing contribution of grid_risk, battery_risk, dg_risk to overall score
- Recommended actions list

### 6.3 Technical Notes

- All data from FastAPI endpoints
- Recharts for all charts
- For India map: use a pre-made SVG of India with state boundaries, or plot lat/lng points on a viewBox matching India's bounding box (8°N-37°N, 68°E-97°E). Keep it simple — scatter plot approach is fine, don't try to use Leaflet/Mapbox (no API keys).
- Responsive but optimized for desktop/large screen presentation
- Loading skeletons while data fetches
- Dockerfile: node:20-alpine, build with vite, serve with nginx, expose port 80

---

## 7. `explanation.md` — Risk Model Explainer

Create a 2-page (max ~800 words) markdown document covering:

**Page 1:**
- Executive summary (2-3 sentences)
- Problem statement: Why site downtime prediction matters (revenue loss per site-hour for operators, SLA penalties, brand impact)
- Power chain explained: Grid → Battery (4hr) → DG (24hr) → Site Down
- Data foundation: What telemetry is used (list key signals)

**Page 2:**
- Model architecture: Feature engineering → XGBoost classifier → Domain rule amplifiers → Risk score & tier
- Key risk drivers (from feature importance): Show top 5 features by importance
- Model performance: Precision/recall on test set, with note that synthetic data was used and real-world calibration would improve accuracy
- Operational value: How the Risk Intelligence Platform enables early mobilization — dispatching fuel trucks, scheduling battery replacements, pre-positioning DG repair crews before sites actually go down
- Next steps: Real data integration, real-time streaming pipeline, SMS/WhatsApp alerting, integration with field workforce management

---

## 8. Azure Deployment (`infra/deploy.sh`)

Deploy both backend and frontend as Azure Container Apps (serverless containers, no VM management).

### Deployment steps (all via Azure CLI):

```
# Variables
RESOURCE_GROUP="indus-risk-model-rg"
LOCATION="centralindia"           # Closest to Indus HQ in Gurugram
ACR_NAME="indusriskacr"           # Azure Container Registry
ENVIRONMENT="indus-risk-env"      # Container Apps Environment

# 1. Create Resource Group
az group create --name $RESOURCE_GROUP --location $LOCATION

# 2. Create Azure Container Registry
az acr create --resource-group $RESOURCE_GROUP --name $ACR_NAME --sku Basic --admin-enabled true

# 3. Login to ACR
az acr login --name $ACR_NAME

# 4. Build and push backend image
cd api/
docker build -t $ACR_NAME.azurecr.io/indus-risk-api:latest .
docker push $ACR_NAME.azurecr.io/indus-risk-api:latest

# 5. Build and push frontend image
cd ../frontend/
docker build -t $ACR_NAME.azurecr.io/indus-risk-frontend:latest .
docker push $ACR_NAME.azurecr.io/indus-risk-frontend:latest

# 6. Create Container Apps Environment
az containerapp env create \
  --name $ENVIRONMENT \
  --resource-group $RESOURCE_GROUP \
  --location $LOCATION

# 7. Deploy backend
az containerapp create \
  --name indus-risk-api \
  --resource-group $RESOURCE_GROUP \
  --environment $ENVIRONMENT \
  --image $ACR_NAME.azurecr.io/indus-risk-api:latest \
  --target-port 8000 \
  --ingress external \
  --registry-server $ACR_NAME.azurecr.io \
  --min-replicas 1 --max-replicas 3

# 8. Get backend URL, inject into frontend config, rebuild if needed

# 9. Deploy frontend
az containerapp create \
  --name indus-risk-frontend \
  --resource-group $RESOURCE_GROUP \
  --environment $ENVIRONMENT \
  --image $ACR_NAME.azurecr.io/indus-risk-frontend:latest \
  --target-port 80 \
  --ingress external \
  --registry-server $ACR_NAME.azurecr.io \
  --min-replicas 1 --max-replicas 3

# 10. Output URLs
echo "Frontend: $(az containerapp show --name indus-risk-frontend --resource-group $RESOURCE_GROUP --query 'properties.configuration.ingress.fqdn' -o tsv)"
echo "API: $(az containerapp show --name indus-risk-api --resource-group $RESOURCE_GROUP --query 'properties.configuration.ingress.fqdn' -o tsv)"
```

**Important**: The frontend must be built with the backend URL as an environment variable (e.g. `VITE_API_URL`). The deploy script should:
1. Deploy backend first
2. Capture backend FQDN
3. Rebuild frontend with the correct `VITE_API_URL`
4. Deploy frontend

---

## 9. Execution Order for Claude Code

Run these steps sequentially:

1. **Create project structure** — all folders and placeholder files
2. **`generate_synthetic_data.py`** — Write and run it. Verify CSVs are generated with correct shapes and realistic distributions. Print summary stats.
3. **`risk_model.py` + `train.py`** — Write feature engineering, train XGBoost, save model, generate `site_risk_scores.csv`. Print classification report.
4. **`app.py`** — Write FastAPI backend, test locally with `uvicorn app:app`. Hit each endpoint with curl to verify.
5. **Frontend** — Scaffold with Vite+React+Tailwind. Build all components. Connect to API. Test locally with `npm run dev`.
6. **`explanation.md`** — Write the 2-page explainer using actual model metrics (feature importance, precision/recall from step 3).
7. **Dockerfiles** — Write for both api and frontend. Build and test locally.
8. **`deploy.sh`** — Write and execute Azure deployment. Verify both URLs are live.
9. **`README.md`** — Project overview, local setup instructions, architecture diagram (text-based).

---

## 10. Quality Checklist

- [ ] Synthetic data passes sanity checks (no negative fuel levels, SoC bounded 0-100, grid patterns match zone)
- [ ] Model achieves >0.75 AUC on test set (tune if needed)
- [ ] All API endpoints return valid JSON with correct schemas
- [ ] Frontend loads in < 3 seconds, all charts render with real data from API
- [ ] India map correctly places sites in their geographic circles
- [ ] Risk tiers color-coded consistently everywhere (red/orange/yellow/green)
- [ ] Site detail panel shows coherent power chain visualization
- [ ] explanation.md is under 800 words and cites actual model metrics
- [ ] Both containers deploy successfully on Azure
- [ ] Frontend on Azure can reach backend API (CORS configured)
