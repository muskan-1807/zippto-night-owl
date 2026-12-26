import pandas as pd
from pathlib import Path

DATA_DIR = Path("data/raw")
CLEAN_DIR = Path("data/cleaned")
REPORT_DIR = Path("reports")

orders = pd.read_csv(DATA_DIR / "orders.csv", low_memory=False)

raw_count = len(orders)

# Data quality audit
audit = []

print("Total raw rows:", raw_count)

# ==========================================
# 1. Standardise city names
# ==========================================

city_mapping = {
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad"
}

original_city = orders["city"].copy()

orders["city"] = (
    orders["city"]
    .str.strip()
    .str.lower()
    .map(city_mapping)
)

assert orders["city"].notna().all(), "Unknown city detected!"

city_rows_fixed = (original_city != orders["city"]).sum()

audit.append({
    "issue": "Inconsistent city names",
    "rows_affected": int(city_rows_fixed),
    "before": original_city.nunique(),
    "after": orders["city"].nunique(),
    "fix": "Mapped city aliases to canonical names"
})

print("\n--- CITY STANDARDISATION ---")
print("Unique cities before:", original_city.nunique())
print("Unique cities after:", orders["city"].nunique())
print("Rows corrected:", city_rows_fixed)

print("\nCleaned city distribution:")
print(orders["city"].value_counts())
# ==========================================
# 2. Timestamp standardisation
# ==========================================

# Identify UTC timestamps using Z suffix
utc_mask = orders["created_at"].str.endswith("Z")

utc_count = int(utc_mask.sum())

# Preserve original timestamp for auditing
orders["created_at_raw"] = orders["created_at"]

# Create standardised timestamp column
orders["created_at_ist"] = pd.NaT

# Convert UTC timestamps to IST
orders.loc[utc_mask, "created_at_ist"] = (
    pd.to_datetime(
        orders.loc[utc_mask, "created_at"],
        utc=True,
        errors="raise"
    )
    .dt.tz_convert("Asia/Kolkata")
    .dt.tz_localize(None)
)

# App timestamps are already in IST
orders.loc[~utc_mask, "created_at_ist"] = (
    pd.to_datetime(
        orders.loc[~utc_mask, "created_at"],
        errors="raise"
    )
)

# Validate timestamps
assert orders["created_at_ist"].notna().all()

audit.append({
    "issue": "Mixed UTC and IST timestamps",
    "rows_affected": utc_count,
    "before": utc_count,
    "after": 0,
    "fix": "Converted UTC timestamps to IST"
})

print("\n--- TIMESTAMP STANDARDISATION ---")
print("Raw UTC rows:", utc_count)
print("Raw IST rows:", len(orders) - utc_count)

print("Invalid timestamps:",
      orders["created_at_ist"].isna().sum())

print("\nSample converted timestamps:")

print(
    orders.loc[utc_mask, [
        "order_id",
        "created_at_raw",
        "created_at_ist"
    ]].head(5).to_string(index=False)
)
# ==========================================
# 3. Duplicate order removal
# ==========================================

before_duplicates = len(orders)

# Identify duplicate order records
duplicate_mask = orders.duplicated(
    subset="order_id", keep=False
)

duplicate_records = orders[duplicate_mask]

# Compare standardised business fields
comparison_columns = [
    col for col in orders.columns
    if col not in [
        "order_id",
        "created_at",
        "created_at_raw",
        "source_system"
    ]
]

conflicts = (
    duplicate_records
    .groupby("order_id")[comparison_columns]
    .nunique(dropna=False)
    .gt(1)
)

conflicting_ids = int(conflicts.any(axis=1).sum())

print("\n--- DUPLICATE REMOVAL ---")
print("Conflicting order IDs:", conflicting_ids)

# Stop if duplicate IDs contain different business data
assert conflicting_ids == 0, "Conflicting duplicate orders found!"

# Remove repeated order IDs
orders = orders.drop_duplicates(
    subset="order_id",
    keep="first"
).copy()

duplicates_removed = before_duplicates - len(orders)

audit.append({
    "issue": "Duplicate order records",
    "rows_affected": duplicates_removed,
    "before": before_duplicates,
    "after": len(orders),
    "fix": "Validated standardised business fields and retained one row per order ID"
})

print("Rows before:", before_duplicates)
print("Duplicates removed:", duplicates_removed)
print("Rows after:", len(orders))
print("Remaining duplicate IDs:",
      orders["order_id"].duplicated().sum())
# ==========================================
# 4. Remove test orders
# ==========================================

before_test = len(orders)

test_count = int(orders["is_test"].sum())

orders = orders[~orders["is_test"]].copy()

audit.append({
    "issue": "Test orders",
    "rows_affected": test_count,
    "before": before_test,
    "after": len(orders),
    "fix": "Excluded records flagged as test orders"
})

# Validate
assert not orders["is_test"].any()

print("\n--- TEST ORDER REMOVAL ---")
print("Rows before:", before_test)
print("Test orders removed:", test_count)
print("Rows after:", len(orders))
print("Remaining test orders:", orders["is_test"].sum())

print("\nOrder status distribution:")
print(orders["status"].value_counts())
# ==========================================
# 5. Refund reconciliation
# ==========================================

refunds = orders[
    orders["status"] == "REFUNDED"
].copy()

# Validate refund records
assert refunds["order_id"].str.endswith("-R").all()
assert (refunds["gmv"] < 0).all()

# Extract original order ID
refunds["original_order_id"] = (
    refunds["order_id"].str.replace(
        r"-R$", "", regex=True
    )
)

# Convert negative GMV to positive refund amount
refunds["refund_amount"] = -refunds["gmv"]

# Aggregate refunds by original order
refund_summary = (
    refunds.groupby("original_order_id")
    ["refund_amount"].sum()
)

# Check whether original delivered orders exist
delivered_ids = orders.loc[
    orders["status"] == "DELIVERED", "order_id"
]

unmatched = refunds[
    ~refunds["original_order_id"].isin(delivered_ids)
]

assert len(unmatched) == 0, "Unmatched refunds found!"

# Attach refunds to original orders
orders["refund_amount"] = (
    orders["order_id"]
    .map(refund_summary)
    .fillna(0)
)

# Calculate net GMV
orders["net_gmv"] = (
    orders["gmv"] - orders["refund_amount"]
)

audit.append({
    "issue": "Separate negative refund rows",
    "rows_affected": len(refunds),
    "before": len(refunds),
    "after": len(unmatched),
    "fix": "Linked refunds to original delivered orders"
})

print("\n--- REFUND RECONCILIATION ---")
print("Refund records:", len(refunds))
print("Unmatched refunds:", len(unmatched))
print("Orders with refunds:",
      (orders["refund_amount"] > 0).sum())

print("Total refund amount:",
      round(refunds["refund_amount"].sum(), 2))

print("\nSample reconciled orders:")

print(
    orders.loc[
        orders["refund_amount"] > 0,
        ["order_id", "gmv", "refund_amount", "net_gmv"]
    ].head().to_string(index=False)
)
# ==========================================
# 6. Filter delivered orders
# ==========================================

before_filter = len(orders)

cancelled_count = int(
    (orders["status"] == "CANCELLED").sum()
)

refund_row_count = int(
    (orders["status"] == "REFUNDED").sum()
)

# Keep only delivered orders
orders = orders[
    orders["status"] == "DELIVERED"
].copy()

audit.append({
    "issue": "Non-delivered transaction rows",
    "rows_affected": before_filter - len(orders),
    "before": before_filter,
    "after": len(orders),
    "fix": "Excluded cancelled and reconciled refund rows"
})

# Validate cleaned orders
assert orders["status"].eq("DELIVERED").all()
assert orders["order_id"].is_unique
assert not orders["is_test"].any()
assert (orders["gmv"] >= 0).all()

# Verify refund totals are preserved
assert abs(
    orders["refund_amount"].sum()
    - refunds["refund_amount"].sum()
) < 0.01

print("\n--- DELIVERED ORDER FILTERING ---")

print("Rows before:", before_filter)
print("Cancelled rows removed:", cancelled_count)
print("Refund rows removed:", refund_row_count)
print("Final delivered orders:", len(orders))

print("\nFinancial reconciliation:")

print("Gross GMV:", round(orders["gmv"].sum(), 2))
print("Total refunds:", round(orders["refund_amount"].sum(), 2))
print("Net GMV:", round(orders["net_gmv"].sum(), 2))

print("\nAll validation checks passed!")
# ==========================================
# 7. Feature engineering
# ==========================================

import numpy as np

LAUNCH_DATE = pd.Timestamp("2026-09-28 00:00:00")

# Extract date and hour
orders["order_date"] = (
    orders["created_at_ist"].dt.normalize()
)

orders["hour"] = orders["created_at_ist"].dt.hour

# Classify night and day orders
orders["hour_band"] = np.where(
    orders["hour"] < 4,
    "Night",
    "Day"
)

# Identify post-launch orders
orders["since_launch"] = (
    orders["created_at_ist"] >= LAUNCH_DATE
)

orders["period"] = np.where(
    orders["since_launch"],
    "Post-launch",
    "Pre-launch"
)

# Week starting Monday
orders["week_start"] = (
    orders["order_date"]
    - pd.to_timedelta(
       orders["order_date"].dt.day_of_week,
        unit="D"
    )
)

# Week number relative to launch
orders["launch_week"] = (
    (orders["order_date"] - LAUNCH_DATE)
    .dt.days // 7
) + 1

# On-time delivery flag
assert orders["delivered_minutes"].notna().all()

orders["on_time"] = (
    orders["delivered_minutes"]
    <= orders["promised_minutes"]
)

print("\n--- FEATURE ENGINEERING ---")

print("\nDataset date range:")
print(orders["created_at_ist"].min())
print(orders["created_at_ist"].max())

print("\nPre-launch and post-launch orders:")
print(orders["period"].value_counts())

print("\nNight and day orders since launch:")
print(
    orders.loc[orders["since_launch"], "hour_band"]
    .value_counts()
)

print("\nWeekly order distribution:")
print(
    orders.groupby(
        ["launch_week", "hour_band"]
    ).size().unstack(fill_value=0)
)

print("\nOn-time delivery distribution:")
print(orders["on_time"].value_counts())
# ==========================================
# 8. Final validation and export
# ==========================================

CLEAN_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

# Additional data quality checks
assert orders["order_id"].is_unique
assert orders["created_at_ist"].notna().all()
assert orders["city"].nunique() == 4
assert orders["status"].eq("DELIVERED").all()
assert not orders["is_test"].any()

# Check missing values
print("\n--- FINAL DATA QUALITY CHECK ---")

print("\nMissing values:")
print(orders.isna().sum())

print("\nNegative net GMV:",
      (orders["net_gmv"] < 0).sum())

print("Invalid delivery duration:",
      (orders["delivered_minutes"] < 0).sum())

print("Invalid promised duration:",
      (orders["promised_minutes"] <= 0).sum())

# Save cleaned dataset
orders.to_csv(
    CLEAN_DIR / "orders_cleaned.csv",
    index=False
)

# Save efficient Parquet format
orders.to_parquet(
    CLEAN_DIR / "orders_cleaned.parquet",
    index=False
)

# Save data quality audit
audit_df = pd.DataFrame(audit)

audit_df.to_csv(
    REPORT_DIR / "data_quality_audit.csv",
    index=False
)

print("\n--- DATA EXPORT COMPLETE ---")

print("Final dataset shape:", orders.shape)

print("\nFiles saved:")
print("data/cleaned/orders_cleaned.csv")
print("data/cleaned/orders_cleaned.parquet")
print("reports/data_quality_audit.csv")

print("\nData Quality Audit:")
print(audit_df.to_string(index=False))
