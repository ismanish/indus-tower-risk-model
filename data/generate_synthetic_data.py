import numpy as np
import pandas as pd
from datetime import datetime, timedelta

np.random.seed(42)

NUM_SITES = 1000
TELEMETRY_HOURS = 72
OUTAGE_MONTHS = 6

CIRCLES = {
    "Delhi": {"code": "DL", "lat": (28.4, 28.9), "lng": (76.8, 77.4), "grid_quality": 0.92},
    "Mumbai": {"code": "MU", "lat": (18.9, 19.3), "lng": (72.7, 73.0), "grid_quality": 0.93},
    "Karnataka": {"code": "KA", "lat": (12.0, 16.0), "lng": (74.5, 78.5), "grid_quality": 0.78},
    "Tamil Nadu": {"code": "TN", "lat": (8.0, 13.5), "lng": (76.0, 80.5), "grid_quality": 0.80},
    "AP": {"code": "AP", "lat": (13.5, 19.0), "lng": (77.0, 84.5), "grid_quality": 0.72},
    "Gujarat": {"code": "GJ", "lat": (20.0, 24.5), "lng": (68.5, 74.5), "grid_quality": 0.82},
    "Maharashtra": {"code": "MH", "lat": (15.5, 22.0), "lng": (72.5, 80.5), "grid_quality": 0.78},
    "Kolkata": {"code": "KO", "lat": (22.3, 22.7), "lng": (88.2, 88.5), "grid_quality": 0.85},
    "Punjab": {"code": "PB", "lat": (29.5, 32.5), "lng": (73.8, 76.8), "grid_quality": 0.80},
    "Haryana": {"code": "HR", "lat": (27.5, 30.9), "lng": (74.5, 77.5), "grid_quality": 0.78},
    "UP East": {"code": "UE", "lat": (24.0, 28.0), "lng": (81.0, 84.5), "grid_quality": 0.55},
    "UP West": {"code": "UW", "lat": (27.0, 30.5), "lng": (77.0, 81.0), "grid_quality": 0.60},
    "Rajasthan": {"code": "RJ", "lat": (23.0, 30.0), "lng": (69.5, 78.0), "grid_quality": 0.65},
    "MP": {"code": "MP", "lat": (21.0, 26.8), "lng": (74.0, 82.8), "grid_quality": 0.60},
    "West Bengal": {"code": "WB", "lat": (21.5, 27.0), "lng": (86.5, 89.5), "grid_quality": 0.65},
    "Bihar": {"code": "BR", "lat": (24.0, 27.5), "lng": (83.0, 88.0), "grid_quality": 0.45},
    "Orissa": {"code": "OR", "lat": (17.8, 22.5), "lng": (81.5, 87.5), "grid_quality": 0.58},
    "Assam": {"code": "AS", "lat": (24.0, 28.0), "lng": (89.5, 96.0), "grid_quality": 0.50},
    "NE": {"code": "NE", "lat": (22.0, 28.0), "lng": (91.5, 97.5), "grid_quality": 0.45},
    "HP": {"code": "HP", "lat": (30.4, 33.2), "lng": (75.5, 79.0), "grid_quality": 0.68},
    "J&K": {"code": "JK", "lat": (32.5, 37.0), "lng": (73.5, 80.5), "grid_quality": 0.55},
    "Kerala": {"code": "KL", "lat": (8.2, 12.8), "lng": (74.8, 77.5), "grid_quality": 0.88},
}

ZONE_GRID_FACTOR = {"urban": 1.0, "semi_urban": 0.82, "rural": 0.62, "deep_rural": 0.40}
ZONE_WEIGHTS = [0.25, 0.30, 0.30, 0.15]
ZONES = ["urban", "semi_urban", "rural", "deep_rural"]

SITE_TYPE_WEIGHTS = [0.55, 0.30, 0.15]
SITE_TYPES = ["GBT", "RTT", "GBM"]

AREA_NAMES = [
    "Sector", "Nagar", "Colony", "Vihar", "Puram", "Ganj", "Mandi", "Chowk",
    "Bazaar", "Layout", "Extension", "Phase", "Block", "Park", "Garden",
    "Heights", "Enclave", "Kunj", "Dham", "Gram", "Pur", "Wadi", "Peth",
    "Gaon", "Tola", "Mohalla", "Bagh", "Sarai", "Haveli", "Khurd",
]

PREFIXES = [
    "Shanti", "Raj", "Krishna", "Ram", "Gandhi", "Nehru", "Laxmi", "Sarojini",
    "Ambedkar", "Patel", "Subhash", "Tagore", "Ashoka", "Vikram", "Indira",
    "Chandni", "Govind", "Hari", "Surya", "Mira", "Anand", "Preet", "Jyoti",
    "Shakti", "Durga", "Ganga", "Yamuna", "Kaveri", "Narmada", "Tulsi",
]

ROOT_CAUSES = ["grid_extended_outage", "dg_fuel_empty", "battery_failure",
               "dg_mechanical_failure", "dg_start_failure", "multiple_failures"]
ROOT_CAUSE_WEIGHTS = [0.35, 0.25, 0.15, 0.12, 0.08, 0.05]


def generate_sites():
    circle_names = list(CIRCLES.keys())
    circle_weights = [1.0] * len(circle_names)
    # Weight major circles higher
    for i, c in enumerate(circle_names):
        if c in ("Delhi", "Mumbai", "Karnataka", "Tamil Nadu", "Maharashtra", "Gujarat"):
            circle_weights[i] = 2.0
        elif c in ("UP East", "UP West", "Bihar", "Rajasthan", "MP"):
            circle_weights[i] = 1.5
    total = sum(circle_weights)
    circle_weights = [w / total for w in circle_weights]

    rows = []
    for i in range(NUM_SITES):
        circle = np.random.choice(circle_names, p=circle_weights)
        info = CIRCLES[circle]
        code = info["code"]
        site_id = f"IND-{code}-{i:05d}"

        zone = np.random.choice(ZONES, p=ZONE_WEIGHTS)
        lat = np.random.uniform(*info["lat"])
        lng = np.random.uniform(*info["lng"])

        base_grid = info["grid_quality"] * ZONE_GRID_FACTOR[zone]
        grid_hrs = np.clip(base_grid * 24 + np.random.normal(0, 1.5), 4, 24)

        battery_type = np.random.choice(["VRLA", "Li-ion"], p=[0.7, 0.3])
        battery_cap = np.random.randint(150, 201) if battery_type == "VRLA" else np.random.randint(100, 151)
        battery_age = np.random.randint(1, 61)

        dg_cap = np.random.choice([10, 15, 20, 25])
        dg_tank = np.random.randint(150, 301)
        dg_age = np.random.randint(1, 85)
        dg_service = np.random.randint(1, 181)

        site_load = round(np.random.uniform(2, 8), 1)
        num_tenants = np.random.choice([1, 2, 3, 4], p=[0.15, 0.40, 0.30, 0.15])
        site_type = np.random.choice(SITE_TYPES, p=SITE_TYPE_WEIGHTS)
        name = f"{np.random.choice(PREFIXES)} {np.random.choice(AREA_NAMES)}"
        commissioned = datetime(2008, 1, 1) + timedelta(days=np.random.randint(0, 6200))

        rows.append({
            "site_id": site_id, "site_name": name, "circle": circle,
            "site_type": site_type, "latitude": round(lat, 6), "longitude": round(lng, 6),
            "zone": zone, "num_tenants": int(num_tenants),
            "grid_availability_hrs": round(grid_hrs, 1),
            "battery_type": battery_type, "battery_capacity_ah": int(battery_cap),
            "battery_age_months": int(battery_age),
            "dg_capacity_kva": int(dg_cap), "dg_tank_capacity_liters": int(dg_tank),
            "dg_age_months": int(dg_age), "last_dg_service_days_ago": int(dg_service),
            "site_load_kw": site_load,
            "commissioned_date": commissioned.strftime("%Y-%m-%d"),
        })

    return pd.DataFrame(rows)


def generate_telemetry(sites_df):
    now = datetime(2025, 5, 13, 0, 0, 0)
    timestamps = [now - timedelta(hours=h) for h in range(TELEMETRY_HOURS - 1, -1, -1)]

    anomalous_sites = set(np.random.choice(sites_df["site_id"].values,
                                            size=int(NUM_SITES * 0.08), replace=False))
    stressed_sites = set(np.random.choice(sites_df["site_id"].values,
                                           size=int(NUM_SITES * 0.15), replace=False))
    rows = []
    for _, site in sites_df.iterrows():
        sid = site["site_id"]
        is_anomalous = sid in anomalous_sites
        is_stressed = sid in stressed_sites
        grid_ratio = site["grid_availability_hrs"] / 24.0

        if is_anomalous:
            battery_soc = np.random.uniform(15, 50)
            dg_fuel = np.random.uniform(5, 30)
        elif is_stressed:
            battery_soc = np.random.uniform(30, 70)
            dg_fuel = np.random.uniform(15, 50)
        else:
            battery_soc = np.random.uniform(70, 100)
            dg_fuel = np.random.uniform(40, 100)
        dg_running = False
        dg_cum_hrs = np.random.uniform(500, 15000)
        grid_was_on = True

        for ts in timestamps:
            hour = ts.hour
            # Grid outage probability — higher in evening, correlated with grid availability
            evening_factor = 1.5 if 18 <= hour <= 22 else 1.0
            grid_on_prob = grid_ratio * (1.0 / evening_factor)
            if is_anomalous:
                grid_on_prob *= 0.4
            elif is_stressed:
                grid_on_prob *= 0.7

            grid_on = np.random.random() < grid_on_prob
            grid_voltage = round(np.random.uniform(210, 245), 1) if grid_on else 0.0

            if grid_on and not is_anomalous:
                # Low voltage events in rural
                if site["zone"] in ("rural", "deep_rural") and np.random.random() < 0.08:
                    grid_voltage = round(np.random.uniform(180, 200), 1)

            # Battery dynamics
            if grid_on:
                battery_soc = min(100, battery_soc + np.random.uniform(3, 8))
                dg_running = False
            else:
                # Drain rate depends on load and battery health
                age_factor = 1.0 + (site["battery_age_months"] / 60) * 0.5
                drain = (site["site_load_kw"] / (site["battery_capacity_ah"] * 0.048)) * age_factor
                drain *= np.random.uniform(0.8, 1.2)
                battery_soc = max(0, battery_soc - drain * 2)

                if is_anomalous and np.random.random() < 0.1:
                    battery_soc = max(0, battery_soc - 15)  # sudden drop

            # DG logic — starts when battery low
            if battery_soc < 20 and not grid_on:
                if is_anomalous and np.random.random() < 0.3:
                    dg_running = False  # DG fails to start
                elif dg_fuel > 2:
                    dg_running = True
                else:
                    dg_running = False

            if dg_running:
                consumption = (site["site_load_kw"] * 0.4) * np.random.uniform(0.9, 1.1)
                dg_fuel = max(0, dg_fuel - consumption / site["dg_tank_capacity_liters"] * 100)
                dg_cum_hrs += 1
                battery_soc = min(100, battery_soc + 5)  # DG charges battery too

                if is_anomalous and np.random.random() < 0.05:
                    dg_fuel = max(0, dg_fuel - 10)  # fuel theft

            if grid_on and dg_running:
                dg_running = False

            battery_voltage = round(46 + (battery_soc / 100) * 8, 1)
            battery_temp = round(np.random.uniform(25, 45) + (5 if site["zone"] == "deep_rural" else 0), 1)
            if is_anomalous:
                battery_temp = round(battery_temp + np.random.uniform(5, 15), 1)

            dg_engine_temp = round(np.random.uniform(82, 102), 1) if dg_running else 0.0
            ambient_temp = round(np.random.uniform(20, 42), 1)
            humidity = round(np.random.uniform(35, 90), 1)
            rectifier_load = round(np.random.uniform(40, 88), 1)
            door_status = "OPEN" if np.random.random() < 0.02 else "CLOSED"

            rows.append({
                "site_id": sid, "timestamp": ts.strftime("%Y-%m-%d %H:%M:%S"),
                "grid_status": "ON" if grid_on else "OFF",
                "grid_voltage": grid_voltage,
                "battery_soc_pct": round(battery_soc, 1),
                "battery_voltage": battery_voltage,
                "battery_temp_c": battery_temp,
                "dg_running": dg_running,
                "dg_fuel_level_pct": round(dg_fuel, 1),
                "dg_runtime_hrs_cumulative": round(dg_cum_hrs, 1),
                "dg_engine_temp_c": dg_engine_temp,
                "rectifier_load_pct": rectifier_load,
                "ambient_temp_c": ambient_temp,
                "humidity_pct": humidity,
                "door_status": door_status,
            })

            grid_was_on = grid_on

    return pd.DataFrame(rows)


def generate_outages(sites_df):
    now = datetime(2025, 5, 13)
    start_window = now - timedelta(days=OUTAGE_MONTHS * 30)

    zone_risk = {"urban": 0.05, "semi_urban": 0.12, "rural": 0.22, "deep_rural": 0.38}

    rows = []
    for _, site in sites_df.iterrows():
        base_prob = zone_risk[site["zone"]]
        # Increase probability for bad grid, old equipment
        if site["grid_availability_hrs"] < 12:
            base_prob *= 1.4
        if site["battery_age_months"] > 48:
            base_prob *= 1.3
        if site["last_dg_service_days_ago"] > 120:
            base_prob *= 1.2
        if site["dg_age_months"] > 60:
            base_prob *= 1.15

        num_outages = np.random.binomial(4, min(base_prob, 0.95))
        for _ in range(num_outages):
            outage_start = start_window + timedelta(
                hours=np.random.randint(0, OUTAGE_MONTHS * 30 * 24))
            duration = np.random.lognormal(mean=1.5, sigma=1.0)
            duration = np.clip(duration, 0.5, 48)
            outage_end = outage_start + timedelta(hours=duration)

            cause = np.random.choice(ROOT_CAUSES, p=ROOT_CAUSE_WEIGHTS)
            rows.append({
                "site_id": site["site_id"],
                "outage_start": outage_start.strftime("%Y-%m-%d %H:%M:%S"),
                "outage_end": outage_end.strftime("%Y-%m-%d %H:%M:%S"),
                "outage_duration_hrs": round(duration, 2),
                "root_cause": cause,
                "was_predicted": False,
            })

    return pd.DataFrame(rows)


if __name__ == "__main__":
    print("Generating sites...")
    sites = generate_sites()
    sites.to_csv("data/sites.csv", index=False)
    print(f"  Sites: {len(sites)} rows")
    print(f"  Circles: {sites['circle'].nunique()}")
    print(f"  Zone distribution:\n{sites['zone'].value_counts().to_string()}")
    print(f"  Grid availability (mean): {sites['grid_availability_hrs'].mean():.1f} hrs")

    print("\nGenerating telemetry...")
    telemetry = generate_telemetry(sites)
    telemetry.to_csv("data/telemetry.csv", index=False)
    print(f"  Telemetry: {len(telemetry)} rows")
    print(f"  Grid ON ratio: {(telemetry['grid_status'] == 'ON').mean():.2%}")
    print(f"  Avg Battery SoC: {telemetry['battery_soc_pct'].mean():.1f}%")
    print(f"  DG running ratio: {telemetry['dg_running'].mean():.2%}")

    print("\nGenerating outages...")
    outages = generate_outages(sites)
    outages.to_csv("data/outages.csv", index=False)
    print(f"  Outages: {len(outages)} events")
    print(f"  Root cause distribution:\n{outages['root_cause'].value_counts().to_string()}")
    print(f"  Avg outage duration: {outages['outage_duration_hrs'].mean():.1f} hrs")

    print("\nDone! Files saved to data/")
