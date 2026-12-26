from pathlib import Path
import pandas as pd
import uuid

source = Path("data/cleaned")
target = Path("data/deployment")
target.mkdir(parents=True, exist_ok=True)

orders = pd.read_parquet(source / "orders_economics.parquet")
experiment = pd.read_parquet(source / "experiment_customer_level.parquet")
weekly = pd.read_parquet(source / "experiment_weekly_panel.parquet")
stores = pd.read_parquet(source / "store_night_economics.parquet")

customer_map = {
    cid: uuid.uuid4().hex
    for cid in experiment["customer_id"].unique()
}

for df in [orders, experiment, weekly]:
    df["customer_id"] = df["customer_id"].map(customer_map)
    assert df["customer_id"].notna().all()

orders["order_id"] = [
    uuid.uuid4().hex for _ in range(len(orders))
]

orders = orders.drop(columns=[
    "rider_id",
    "created_at",
    "created_at_raw",
    "source_system",
    "promo_code"
], errors="ignore")

orders["created_at_ist"] = pd.to_datetime(
    orders["created_at_ist"]
).dt.floor("h")

experiment = experiment.drop(columns=[
    "signup_date",
    "assigned_at"
], errors="ignore")

datasets = {
    "orders_economics.parquet": orders,
    "experiment_customer_level.parquet": experiment,
    "experiment_weekly_panel.parquet": weekly,
    "store_night_economics.parquet": stores
}

assert orders["order_id"].is_unique
assert experiment["customer_id"].is_unique
assert len(orders) == 173726
assert len(experiment) == 42000
assert len(weekly) == 336000
assert len(stores) == 896

for filename, df in datasets.items():
    df.to_parquet(target / filename, index=False)
    print(filename, ":", df.shape)

print("\nDeployment datasets created successfully!")
print("Original datasets remain unchanged.")
