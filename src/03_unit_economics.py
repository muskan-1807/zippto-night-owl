import pandas as pd
import numpy as np
import json
from pathlib import Path

RAW_DIR = Path("data/raw")
CLEAN_DIR = Path("data/cleaned")
REPORT_DIR = Path("reports")

# Load cleaned orders
orders = pd.read_parquet(
    CLEAN_DIR / "orders_cleaned.parquet"
)

# Load official cost rules
with open(RAW_DIR / "cost_sheet.json") as f:
    costs = json.load(f)

rider_costs = pd.read_csv(
    RAW_DIR / "cost_rider_by_hour.csv"
)

stores = pd.read_csv(
    RAW_DIR / "stores.csv"
)

# Extract cost parameters
GROSS_MARGIN = costs["gross_margin_on_goods"]

PACKAGING_COST = costs["packaging_cost_per_order"]

NIGHT_STORE_COST = costs[
    "night_store_cost_per_store_per_night_inr"
]

# Keep post-launch orders
orders = orders[orders["since_launch"]].copy()

print("--- ECONOMICS DATA LOADED ---")

print("Post-launch orders:", len(orders))
print("Gross margin:", GROSS_MARGIN)
print("Packaging cost:", PACKAGING_COST)
print("Night store cost:", NIGHT_STORE_COST)

print("\nRider cost table:")
print(rider_costs.to_string(index=False))

print("\nTotal stores:", len(stores))

print("Night-enabled stores:",
      stores["night_enabled"].sum())

print("\nNight-enabled stores by city:")

print(
    stores[stores["night_enabled"]]
    .groupby("city")["store_id"]
    .nunique()
)

# Validate reference tables
assert rider_costs["hour"].is_unique
assert set(rider_costs["hour"]) == set(range(24))
assert stores["store_id"].is_unique
assert orders["store_id"].isin(stores["store_id"]).all()

print("\nAll reference data validations passed!")
# ==========================================
# 2. Order-level unit economics
# ==========================================

# Revenue using official cost sheet formula
orders["net_revenue"] = (
    GROSS_MARGIN * (
        orders["gmv"] - orders["discount"]
    )
    + orders["delivery_fee"]
)

# Map rider cost using order hour
rider_cost_mapping = (
    rider_costs.set_index("hour")
    ["rider_cost_per_order"]
)

orders["rider_cost"] = (
    orders["hour"].map(rider_cost_mapping)
)

# Packaging cost
orders["packaging_cost"] = PACKAGING_COST

# Total variable cost
orders["variable_cost"] = (
    orders["rider_cost"]
    + orders["packaging_cost"]
)

# Contribution before fixed store costs
orders["cm_before_store_cost"] = (
    orders["net_revenue"]
    - orders["variable_cost"]
)

# Refund-adjusted sensitivity calculation
orders["refund_adjusted_revenue"] = (
    orders["net_revenue"]
    - GROSS_MARGIN * orders["refund_amount"]
)

# Validate cost calculations
assert orders["rider_cost"].notna().all()
assert orders["net_revenue"].notna().all()

print("\n--- ORDER LEVEL ECONOMICS ---")

print("\nSample calculated orders:")

print(
    orders[[
        "order_id",
        "hour_band",
        "gmv",
        "discount",
        "delivery_fee",
        "net_revenue",
        "rider_cost",
        "packaging_cost",
        "cm_before_store_cost"
    ]].head().round(2).to_string(index=False)
)

print("\nAverage economics by hour band:")

summary = orders.groupby("hour_band").agg(
    total_orders=("order_id", "count"),
    avg_gmv=("gmv", "mean"),
    avg_discount=("discount", "mean"),
    avg_delivery_fee=("delivery_fee", "mean"),
    avg_revenue=("net_revenue", "mean"),
    avg_rider_cost=("rider_cost", "mean"),
    avg_packaging_cost=("packaging_cost", "mean"),
    avg_cm_before_store=("cm_before_store_cost", "mean")
)

print(summary.round(2).to_string())

print("\nAll variable cost calculations completed!")
# ==========================================
# 3. Complete store-night cost allocation
# ==========================================

LAUNCH_DATE = pd.Timestamp("2026-09-28")
END_DATE = pd.Timestamp("2026-11-22")

# All 56 nights since launch
night_dates = pd.date_range(
    start=LAUNCH_DATE,
    end=END_DATE,
    freq="D"
)

# Select night-enabled stores
night_stores = stores.loc[
    stores["night_enabled"],
    ["store_id", "city"]
].copy()

# Create every possible store-night combination
store_nights = night_stores.merge(
    pd.DataFrame({"order_date": night_dates}),
    how="cross"
)

# Extract night orders
night_orders = orders[
    orders["hour_band"] == "Night"
].copy()

# Validate night order store eligibility
assert night_orders["store_id"].isin(
    night_stores["store_id"]
).all()

# Validate order city against store city
store_city_mapping = stores.set_index(
    "store_id"
)["city"]

assert orders["city"].eq(
    orders["store_id"].map(store_city_mapping)
).all()

# Calculate actual orders per store-night
night_activity = (
    night_orders
    .groupby(["store_id", "order_date"])
    .agg(
        night_order_count=("order_id", "count"),
        night_revenue=("net_revenue", "sum"),
        variable_cost=("variable_cost", "sum"),
        cm_before_store=("cm_before_store_cost", "sum")
    )
    .reset_index()
)

# Retain store-nights even with zero orders
store_nights = store_nights.merge(
    night_activity,
    on=["store_id", "order_date"],
    how="left",
    validate="one_to_one"
)

activity_columns = [
    "night_order_count",
    "night_revenue",
    "variable_cost",
    "cm_before_store"
]

store_nights[activity_columns] = (
    store_nights[activity_columns].fillna(0)
)

store_nights["night_order_count"] = (
    store_nights["night_order_count"].astype(int)
)

# Every enabled store incurs fixed cost
store_nights["fixed_store_cost"] = NIGHT_STORE_COST

# Actual contribution after fixed costs
store_nights["contribution_margin"] = (
    store_nights["cm_before_store"]
    - store_nights["fixed_store_cost"]
)

# Allocate cost per order for active store-nights
store_nights["store_cost_per_order"] = (
    store_nights["fixed_store_cost"]
    / store_nights["night_order_count"].replace(0, np.nan)
)

# Identify zero-order store-nights
zero_order_nights = store_nights[
    store_nights["night_order_count"] == 0
]

# Validate completeness
assert len(store_nights) == 896

assert store_nights["night_order_count"].sum() == len(
    night_orders
)

assert store_nights["fixed_store_cost"].sum() == 2060800

print("\n--- STORE NIGHT ECONOMICS ---")

print("Total nights:", len(night_dates))
print("Total store-nights:", len(store_nights))
print("Zero-order store-nights:", len(zero_order_nights))

print("Cost of zero-order store-nights:",
      zero_order_nights["fixed_store_cost"].sum())

print("Total fixed store cost:",
      store_nights["fixed_store_cost"].sum())

print("Total night orders:",
      store_nights["night_order_count"].sum())

print("Total night contribution before store cost:",
      round(store_nights["cm_before_store"].sum(), 2))

print("Total night contribution after store cost:",
      round(store_nights["contribution_margin"].sum(), 2))

print("Final night CM per order:",
      round(
          store_nights["contribution_margin"].sum()
          / store_nights["night_order_count"].sum(),
          2
      ))

print("\nSample store-night records:")
print(
    store_nights.head(10).round({
        col: 2
        for col in store_nights.select_dtypes(
            include="number"
        ).columns
    }).to_string(index=False)
)

print("\nAll store-night validations passed!")
# ==========================================
# 4. City-wise profitability analysis
# ==========================================

# Aggregate night economics by city
city_night = store_nights.groupby("city").agg(
    night_orders=("night_order_count", "sum"),
    net_revenue=("night_revenue", "sum"),
    variable_cost=("variable_cost", "sum"),
    fixed_store_cost=("fixed_store_cost", "sum"),
    total_cm=("contribution_margin", "sum")
).reset_index()

# Contribution margin per night order
city_night["cm_per_order"] = (
    city_night["total_cm"]
    / city_night["night_orders"]
)

city_night["fixed_cost_per_order"] = (
    city_night["fixed_store_cost"]
    / city_night["night_orders"]
)

# Average orders per store per night
city_night["avg_orders_per_store_night"] = (
    city_night["night_orders"]
    / (4 * len(night_dates))
)

# Sort from worst to best profitability
city_night = city_night.sort_values(
    "cm_per_order"
).reset_index(drop=True)

# Daytime economics by city
day_orders = orders[
    orders["hour_band"] == "Day"
].copy()

city_day = day_orders.groupby("city").agg(
    day_orders=("order_id", "count"),
    net_revenue=("net_revenue", "sum"),
    variable_cost=("variable_cost", "sum"),
    total_cm=("cm_before_store_cost", "sum")
).reset_index()

city_day["cm_per_order"] = (
    city_day["total_cm"]
    / city_day["day_orders"]
)

# Combine day and night comparison
city_comparison = city_night[[
    "city",
    "night_orders",
    "cm_per_order"
]].rename(columns={
    "cm_per_order": "night_cm_per_order"
}).merge(
    city_day[[
        "city",
        "day_orders",
        "cm_per_order"
    ]].rename(columns={
        "cm_per_order": "day_cm_per_order"
    }),
    on="city",
    validate="one_to_one"
)

# Validate total city contribution
assert np.isclose(
    city_night["total_cm"].sum(),
    store_nights["contribution_margin"].sum()
)

print("\n--- CITY WISE NIGHT ECONOMICS ---")
print(city_night.round(2).to_string(index=False))

print("\n--- CITY WISE DAY ECONOMICS ---")
print(city_day.round(2).to_string(index=False))

print("\n--- DAY VS NIGHT CITY COMPARISON ---")
print(city_comparison.round(2).to_string(index=False))

worst_city = city_night.iloc[0]

print("\nQ7 - Worst performing night city:")
print("City:", worst_city["city"])
print("CM per night order:",
      round(worst_city["cm_per_order"], 2))
print("Total contribution:",
      round(worst_city["total_cm"], 2))
# ==========================================
# 5. Break-even analysis
# ==========================================

break_even = city_night.copy()

# Contribution before fixed cost per order
break_even["variable_cm_per_order"] = (
    break_even["net_revenue"]
    - break_even["variable_cost"]
) / break_even["night_orders"]

# Break-even orders per store per night
break_even["break_even_orders_per_store"] = (
    NIGHT_STORE_COST
    / break_even["variable_cm_per_order"]
)

# Required whole number of orders
break_even["minimum_orders_required"] = (
    np.ceil(
        break_even["break_even_orders_per_store"]
    ).astype(int)
)

# Additional orders required per store-night
break_even["additional_orders_required"] = (
    break_even["break_even_orders_per_store"]
    - break_even["avg_orders_per_store_night"]
).clip(lower=0)

# Required demand growth percentage
break_even["required_growth_pct"] = (
    (
        break_even["break_even_orders_per_store"]
        / break_even["avg_orders_per_store_night"]
    ) - 1
) * 100

# Maximum affordable fixed cost per store-night
break_even["affordable_store_cost"] = (
    break_even["variable_cm_per_order"]
    * break_even["avg_orders_per_store_night"]
)

# Required fixed cost reduction percentage
break_even["required_cost_reduction_pct"] = (
    1 - (
        break_even["affordable_store_cost"]
        / NIGHT_STORE_COST
    )
) * 100

break_even = break_even.sort_values(
    "required_growth_pct"
)

print("\n--- BREAK EVEN ANALYSIS ---")

print(
    break_even[[
        "city",
        "variable_cm_per_order",
        "avg_orders_per_store_night",
        "minimum_orders_required",
        "additional_orders_required",
        "required_growth_pct",
        "affordable_store_cost",
        "required_cost_reduction_pct"
    ]].round(2).to_string(index=False)
)

# Overall night break-even
overall_variable_cm = (
    store_nights["cm_before_store"].sum()
    / len(night_orders)
)

overall_break_even_orders = (
    NIGHT_STORE_COST / overall_variable_cm
)

current_avg_orders = (
    len(night_orders) / len(store_nights)
)

print("\n--- OVERALL BREAK EVEN ---")

print("Current orders per store-night:",
      round(current_avg_orders, 2))

print("Break-even orders per store-night:",
      round(overall_break_even_orders, 2))

print("Minimum whole orders required:",
      int(np.ceil(overall_break_even_orders)))

print("Required demand growth (%):",
      round(
          (overall_break_even_orders
           / current_avg_orders - 1) * 100,
          2
      ))
# ==========================================
# 6. Refund-adjusted sensitivity analysis
# ==========================================

# Allocate fixed costs to active night orders
orders = orders.merge(
    store_nights[[
        "store_id",
        "order_date",
        "store_cost_per_order"
    ]],
    on=["store_id", "order_date"],
    how="left",
    validate="many_to_one"
)

# Fixed night costs must not affect day orders
orders["allocated_store_cost"] = np.where(
    orders["hour_band"] == "Night",
    orders["store_cost_per_order"],
    0.0
)

assert orders["allocated_store_cost"].notna().all()

# Official contribution margin
orders["contribution_margin"] = (
    orders["cm_before_store_cost"]
    - orders["allocated_store_cost"]
)

# Alternative refund-adjusted margin
orders["refund_adjusted_cm"] = (
    orders["refund_adjusted_revenue"]
    - orders["variable_cost"]
    - orders["allocated_store_cost"]
)

# Aggregate by day and night
sensitivity = orders.groupby("hour_band").agg(
    total_orders=("order_id", "count"),
    gross_gmv=("gmv", "sum"),
    total_refunds=("refund_amount", "sum"),
    official_cm=("contribution_margin", "sum"),
    adjusted_cm=("refund_adjusted_cm", "sum")
)

# Include costs of zero-order store-nights
unallocated_cost = (
    zero_order_nights["fixed_store_cost"].sum()
)

sensitivity.loc["Night", "official_cm"] -= (
    unallocated_cost
)

sensitivity.loc["Night", "adjusted_cm"] -= (
    unallocated_cost
)

# Refund rate
sensitivity["refund_rate_pct"] = (
    sensitivity["total_refunds"]
    / sensitivity["gross_gmv"]
) * 100

# Official margin per order
sensitivity["official_cm_per_order"] = (
    sensitivity["official_cm"]
    / sensitivity["total_orders"]
)

# Refund-adjusted margin per order
sensitivity["adjusted_cm_per_order"] = (
    sensitivity["adjusted_cm"]
    / sensitivity["total_orders"]
)

# Impact of refund adjustment
sensitivity["refund_impact"] = (
    sensitivity["adjusted_cm"]
    - sensitivity["official_cm"]
)

# Reconcile allocated and unallocated fixed costs
assert np.isclose(
    orders["allocated_store_cost"].sum()
    + unallocated_cost,
    store_nights["fixed_store_cost"].sum()
)

# Reconcile official night margin
assert np.isclose(
    sensitivity.loc["Night", "official_cm"],
    store_nights["contribution_margin"].sum()
)

print("\n--- REFUND SENSITIVITY ANALYSIS ---")
print(sensitivity.round(2).to_string())

print("\n--- REFUND RATE (Q9) ---")
print(sensitivity["refund_rate_pct"].round(2))

print("\n--- MARGIN COMPARISON ---")
print(
    sensitivity[[
        "official_cm_per_order",
        "adjusted_cm_per_order",
        "refund_impact"
    ]].round(2).to_string()
)

print("\nAll sensitivity validations passed!")
# ==========================================
# 7. Export economics results
# ==========================================

CLEAN_DIR.mkdir(parents=True, exist_ok=True)
REPORT_DIR.mkdir(parents=True, exist_ok=True)

# Complete post-launch order-level economics
orders.to_parquet(
    CLEAN_DIR / "orders_economics.parquet",
    index=False
)

# Complete store-night cost ledger
store_nights.to_parquet(
    CLEAN_DIR / "store_night_economics.parquet",
    index=False
)

store_nights.to_csv(
    REPORT_DIR / "store_night_economics.csv",
    index=False
)

# Day vs night financial summary
summary.to_csv(
    REPORT_DIR / "hour_band_economics.csv"
)

# Final day vs night profitability
sensitivity.to_csv(
    REPORT_DIR / "final_profitability.csv"
)

# City-wise economics
city_night.to_csv(
    REPORT_DIR / "city_night_economics.csv",
    index=False
)

city_day.to_csv(
    REPORT_DIR / "city_day_economics.csv",
    index=False
)

city_comparison.to_csv(
    REPORT_DIR / "city_day_night_comparison.csv",
    index=False
)

# Break-even analysis
break_even.to_csv(
    REPORT_DIR / "break_even_analysis.csv",
    index=False
)

print("\n--- ECONOMICS FILES EXPORTED ---")

for path in CLEAN_DIR.glob("*economics*"):
    print(path)

for path in sorted(REPORT_DIR.glob("*.csv")):
    print(path)

print("\nEconomics analysis completed successfully!")