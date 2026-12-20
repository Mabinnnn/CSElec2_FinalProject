"""Generate the small synthetic demo datasets in sample_data/ (no real or private records)."""
from pathlib import Path

import numpy as np
import pandas as pd

OUT = Path(__file__).resolve().parent.parent / "sample_data"
OUT.mkdir(exist_ok=True)
rng = np.random.default_rng(2026)


def sprinkle_missing(df, cols, frac):
    for c in cols:
        df.loc[rng.random(len(df)) < frac, c] = np.nan
    return df


# 1) Regression: house prices ------------------------------------------------------
n = 400
area = rng.normal(120, 40, n).clip(35, 300).round(1)
bedrooms = np.clip((area / 40 + rng.normal(0, 0.7, n)).round(), 1, 6).astype(int)
age = rng.integers(0, 50, n)
hood = rng.choice(["Downtown", "Suburb", "Riverside", "Hillside"], n, p=[.25, .4, .2, .15])
garage = rng.choice(["Yes", "No"], n, p=[.6, .4])
dates = pd.to_datetime("2023-01-01") + pd.to_timedelta(rng.integers(0, 700, n), unit="D")
base = {"Downtown": 1.35, "Suburb": 1.0, "Riverside": 1.2, "Hillside": 1.1}
price = (area * 1800 * np.array([base[h] for h in hood]) + bedrooms * 9000 - age * 1500
         + (garage == "Yes") * 12000 + rng.normal(0, 18000, n)).round(-2)
houses = pd.DataFrame({"listing_id": np.arange(1001, 1001 + n), "date_listed": dates.strftime("%Y-%m-%d"),
                       "floor_area_m2": area, "bedrooms": bedrooms, "age_years": age, "neighborhood": hood,
                       "has_garage": garage, "price": price})
houses = sprinkle_missing(houses, ["floor_area_m2", "age_years", "neighborhood"], 0.04)
houses = pd.concat([houses, houses.sample(6, random_state=1)], ignore_index=True)  # a few duplicate rows
houses.to_csv(OUT / "regression_house_prices.csv", index=False)

# 2) Classification: customer churn ------------------------------------------------
n = 600
tenure = rng.integers(1, 72, n)
spend = rng.normal(55, 20, n).clip(10, 140).round(2)
calls = rng.poisson(2, n)
plan = rng.choice(["Basic", "Standard", "Premium"], n, p=[.45, .35, .2])
region = rng.choice(["North", "South", "East", "West"], n)
logit = -1.2 + 0.45 * calls - 0.035 * tenure + 0.01 * (spend - 55) + (plan == "Basic") * 0.6
churn = np.where(rng.random(n) < 1 / (1 + np.exp(-logit)), "Yes", "No")
signup = pd.to_datetime("2020-01-01") + pd.to_timedelta(rng.integers(0, 1800, n), unit="D")
cust = pd.DataFrame({"customer_id": [f"C{i:04d}" for i in range(n)], "signup_date": signup.strftime("%Y-%m-%d"),
                     "tenure_months": tenure, "monthly_spend": spend, "support_calls": calls, "plan": plan,
                     "region": region, "churned": churn})
cust = sprinkle_missing(cust, ["monthly_spend", "plan"], 0.03)
cust.to_csv(OUT / "classification_customer_churn.csv", index=False)

# 3) Clustering: shopper segments (no target) ---------------------------------------
centers = [(25, 75, 35, 6), (55, 25, 30, 2), (80, 85, 45, 7), (40, 50, 60, 3)]
rows = []
for i, (inc, sc, ag, vis) in enumerate(centers):
    m = 75
    rows.append(pd.DataFrame({"annual_income_k": rng.normal(inc, 7, m), "spending_score": rng.normal(sc, 8, m),
                              "age": rng.normal(ag, 6, m), "visits_per_month": rng.poisson(vis, m)}))
shop = pd.concat(rows, ignore_index=True).sample(frac=1, random_state=3).reset_index(drop=True)
shop["annual_income_k"] = shop["annual_income_k"].clip(5, 150).round(1)
shop["spending_score"] = shop["spending_score"].clip(1, 100).round(0)
shop["age"] = shop["age"].clip(18, 80).round(0)
shop.insert(0, "shopper_id", np.arange(1, len(shop) + 1))
shop.to_csv(OUT / "clustering_shopper_segments.csv", index=False)
print("Wrote", [p.name for p in OUT.glob("*.csv")])
