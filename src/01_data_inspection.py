import pandas as pd
from pathlib import Path

# Dataset folder path
DATA_DIR = Path("data/raw")

# Load orders dataset
orders = pd.read_csv(DATA_DIR / "orders.csv", low_memory=False)

# Basic dataset information
print("Dataset Shape:", orders.shape)

print("\nColumn Names:")
print(orders.columns.tolist())

print("\nFirst 5 Rows:")
print(orders.head())

print("\nData Types:")
print(orders.dtypes)

print("\nMissing Values:")
print(orders.isnull().sum())

print("\nDuplicate Rows:")
print(orders.duplicated().sum())

print("\n--- DETAILED DATA QUALITY CHECK ---")

print("\nCity Variations:")
print(orders["city"].value_counts(dropna=False))

print("\nOrder Status:")
print(orders["status"].value_counts(dropna=False))

print("\nSource Systems:")
print(orders["source_system"].value_counts())

print("\nTest Orders:")
print(orders["is_test"].value_counts())

print("\nDuplicate Order IDs:")
print(orders["order_id"].duplicated().sum())

print("\nNegative GMV Rows:")
print((orders["gmv"] < 0).sum())

print("\nTimestamp Samples by Source:")
for source, group in orders.groupby("source_system"):
    print(source)
    print(group["created_at"].head(5).tolist())

print("\nMissing Delivery Time by Status:")
print(
    orders[orders["delivered_minutes"].isna()]
    ["status"].value_counts()
)
print("\n--- DUPLICATE ORDER INVESTIGATION ---")

# Remove exact duplicates temporarily
temp = orders.drop_duplicates()

# Identify remaining repeated order IDs
duplicates = temp[
    temp.duplicated(subset="order_id", keep=False)
].sort_values("order_id")

print("\nRows after removing exact duplicates:")
print(len(temp))

print("\nRemaining duplicate order IDs:")
print(temp["order_id"].duplicated().sum())

print("\nSample conflicting duplicate records:")
print(duplicates.head(20).to_string(index=False))

print("\nColumns that differ within duplicate IDs:")

for col in temp.columns:
    if col != "order_id":
        count = (
            duplicates.groupby("order_id")[col]
            .nunique(dropna=False)
            .gt(1)
            .sum()
        )
        print(f"{col}: {count}")