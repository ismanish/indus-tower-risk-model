# Indus Towers — Site Downtime Risk Model

## Executive Summary

The Site Downtime Risk Model predicts the probability of complete tower site failure by analyzing real-time IoT telemetry from the three-layer power chain: grid supply, battery backup, and diesel generator. It assigns each of Indus Towers' sites a risk score (0–1) and tier (CRITICAL / HIGH / MEDIUM / LOW), enabling proactive field mobilization hours before actual downtime occurs.

## The Problem

Every hour a tower site is down, telecom operators lose revenue, face SLA penalties, and degrade subscriber experience. With ~2.6 lakh sites across India — many in regions with unreliable grid supply — predicting and preventing downtime is operationally critical. Today, field crews react to outages after they happen. This model shifts operations from reactive to predictive.

## Power Chain: Three Layers of Defense

Each tower site relies on a sequential power chain:

1. **Grid Power (EB)** — Primary source. Availability ranges from 22–24 hrs/day in urban areas to 4–10 hrs/day in deep rural.
2. **Battery Bank** — Activates on grid failure. Provides ~4 hours of backup at full load. Monitored via state-of-charge, voltage, temperature.
3. **Diesel Generator (DG)** — Last resort. ~24 hours runtime on a full tank. Monitored via fuel level, engine temperature, cumulative runtime.

**Site downtime occurs when all three layers fail simultaneously** — extended grid outage exhausts the battery, and the DG either runs out of fuel, fails to start, or breaks down mechanically.

## Data Foundation

The model ingests IoT telemetry pushed every 5–15 minutes per site:

- **Grid**: voltage, frequency, on/off status, outage duration patterns
- **Battery**: state-of-charge (%), voltage, temperature, charge/discharge cycles
- **DG**: fuel level (%), cumulative runtime hours, engine temperature, start success/failure
- **Site context**: load (kW), ambient temperature, zone classification, maintenance records

---

## Model Architecture

### Layer 1: Feature Engineering (21 features)

Raw telemetry is transformed into predictive features across three risk dimensions:

| Dimension | Key Features |
|-----------|-------------|
| Grid Risk | Outage frequency (24h), availability ratio, low-voltage events, grid stability score |
| Battery Risk | Current SoC, SoC trend (6h slope), health score (age × type × temp), estimated backup hours |
| DG Risk | Current fuel level, estimated runtime, maintenance status, age risk, start reliability |
| Context | Zone risk factor, historical outage count (90d), site load, season factor |

### Layer 2: XGBoost Classifier

A gradient-boosted decision tree trained on historical outage data predicts the probability of site failure. The model achieved:

- **AUC-ROC: 0.93** on held-out test data
- **Weighted Precision: 0.99**, Weighted Recall: 0.99

**Top 5 features by importance:**

| Feature | Importance |
|---------|-----------|
| Historical outage count (90 days) | 0.326 |
| DG age risk | 0.187 |
| Site load (kW) | 0.166 |
| Battery estimated backup hours | 0.067 |
| Low voltage events (24h) | 0.053 |

### Layer 3: Domain Rule Amplifiers

ML scores are adjusted by domain-specific rules:
- Battery SoC < 15% AND DG fuel < 10% → risk × 2.5
- Grid availability < 30% AND battery health < 40% → risk × 2.0
- DG maintenance overdue AND age > 60 months → risk × 1.5

The final blended score combines ML prediction (40%) with feature-based risk assessment (60%) to produce robust scoring even for rare-event scenarios.

### Output Per Site

- **Risk score** (0.0–1.0) and **tier** (CRITICAL > 0.8 / HIGH > 0.6 / MEDIUM > 0.3 / LOW)
- **Primary risk driver** (grid / battery / DG)
- **Recommended action** (e.g., "Urgent: Schedule DG refueling within 4 hours")
- **Estimated time to failure** in hours

## Operational Value

The Risk Intelligence Platform enables proactive operations:

- **Fuel logistics**: Dispatch fuel trucks to sites with DG fuel < 15% before generators run dry
- **Battery lifecycle**: Flag degraded batteries (health < 40%) for replacement before monsoon season
- **DG maintenance**: Prioritize service for overdue generators in high-risk zones
- **Regional planning**: Identify circles and zones with systemic risk for infrastructure investment

## Next Steps

1. **Real data integration** — Connect to live TOC telemetry feeds via API/MQTT
2. **Real-time scoring** — Stream processing pipeline (Kafka + Spark) for continuous risk updates
3. **Alerting** — SMS/WhatsApp notifications to field teams and circle heads
4. **Workforce integration** — Auto-create field tickets in workforce management systems
5. **Model retraining** — Weekly retraining on fresh outage data for continuous improvement

*Note: This model was developed using realistic synthetic data calibrated to publicly available Indus Towers operational parameters. Real-world deployment with actual telemetry data would improve prediction accuracy.*
