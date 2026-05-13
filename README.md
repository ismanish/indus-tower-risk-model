---
title: Indus Tower Risk Intelligence Platform
emoji: ⚡
colorFrom: yellow
colorTo: red
sdk: docker
app_port: 7860
---

# Indus Towers — Site Downtime Risk Intelligence Platform

Predicts tower site downtime risk by analyzing IoT telemetry across the power chain (Grid → Battery → DG). Built for Indus Towers Limited, India's largest telecom tower company.

## Architecture

```
┌─────────────────────────────────────────────────┐
│                  React Dashboard                │
│  (Vite + Tailwind + Recharts)                  │
│  - Risk Map (India)    - Alert Feed            │
│  - KPI Metrics Bar     - Site Detail Panel     │
│  - Risk Distribution Charts                     │
└────────────────────┬────────────────────────────┘
                     │ REST API
┌────────────────────▼────────────────────────────┐
│              FastAPI Backend                    │
│  /api/summary | /api/sites | /api/alerts       │
│  /api/map-data | /api/risk-distribution        │
└────────────────────┬────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────┐
│         Risk Scoring Engine                     │
│  XGBoost (AUC 0.93) + Domain Rule Amplifiers   │
│  21 engineered features across grid/battery/DG  │
└────────────────────┬────────────────────────────┘
                     │
┌────────────────────▼────────────────────────────┐
│          Synthetic IoT Data                     │
│  1,000 sites · 72K telemetry rows · 1K outages │
└─────────────────────────────────────────────────┘
```

## Quick Start (Local)

### Prerequisites
- Python 3.11+
- Node.js 20+

### 1. Generate data & train model
```bash
python3 -m venv .venv && source .venv/bin/activate
pip install pandas numpy scikit-learn xgboost fastapi uvicorn

python data/generate_synthetic_data.py
cd model && python train.py && cd ..
```

### 2. Start API
```bash
cd api && uvicorn app:app --port 8000 &
```

### 3. Start frontend
```bash
cd frontend && npm install && npm run dev
```

Open http://localhost:5173

## Deploy to Azure

Prerequisites: Azure CLI authenticated, Docker running.

```bash
./infra/deploy.sh
```

Deploys both backend and frontend as Azure Container Apps. The script outputs the live URLs.

## Project Structure

```
├── data/                      # Synthetic data generator + CSVs
├── model/                     # XGBoost risk model + training
│   └── model_artifacts/       # Saved model, scaler, metrics
├── api/                       # FastAPI backend
├── frontend/                  # React dashboard (Vite + Tailwind)
├── infra/                     # Azure deployment script
├── explanation.md             # Risk model explainer (2-page)
└── README.md
```

## Risk Model

See [explanation.md](explanation.md) for the full model explainer including feature engineering, architecture, and performance metrics.
