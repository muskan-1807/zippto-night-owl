import streamlit as st
import pandas as pd
from pathlib import Path

# ==========================================
# PROJECT PATHS
# ==========================================

BASE_DIR = Path(__file__).resolve().parent.parent

RAW_DIR = BASE_DIR / "data" / "raw"
CLEAN_DIR = BASE_DIR / "data" / "deployment"
REPORT_DIR = BASE_DIR / "reports"


# ==========================================
# LOAD ORDER LEVEL DATA
# ==========================================

@st.cache_data(show_spinner=False)
def load_orders():

    orders = pd.read_parquet(
        CLEAN_DIR / "orders_economics.parquet"
    )

    assignment = pd.read_parquet(
        CLEAN_DIR / "experiment_customer_level.parquet"
    )

    orders = orders.merge(
        assignment[
            ["customer_id", "experiment_group"]
        ],
        on="customer_id",
        how="left",
        validate="many_to_one"
    )

    orders["created_at_ist"] = pd.to_datetime(
        orders["created_at_ist"]
    )

    orders["order_date"] = pd.to_datetime(
        orders["order_date"]
    )

    orders["weekday"] = (
        orders["created_at_ist"].dt.day_name()
    )

    orders["weekday_number"] = (
        orders["created_at_ist"].dt.dayofweek
    )

    assert orders["order_id"].is_unique

    assert orders["experiment_group"].notna().all()

    return orders


# ==========================================
# LOAD STORE NIGHT ECONOMICS
# ==========================================

@st.cache_data(show_spinner=False)
def load_store_nights():

    stores = pd.read_parquet(
        CLEAN_DIR / "store_night_economics.parquet"
    )

    stores["order_date"] = pd.to_datetime(
        stores["order_date"]
    )

    return stores


# ==========================================
# LOAD CUSTOMER EXPERIMENT DATA
# ==========================================

@st.cache_data(show_spinner=False)
def load_experiment():

    return pd.read_parquet(
        CLEAN_DIR / "experiment_customer_level.parquet"
    )


# ==========================================
# LOAD WEEKLY EXPERIMENT DATA
# ==========================================

@st.cache_data(show_spinner=False)
def load_weekly_panel():

    return pd.read_parquet(
        CLEAN_DIR / "experiment_weekly_panel.parquet"
    )


# ==========================================
# LOAD PRECOMPUTED REPORTS
# ==========================================

@st.cache_data(show_spinner=False)
def load_report(filename):

    return pd.read_csv(
        REPORT_DIR / filename
    )


# ==========================================
# GLOBAL FILTER ENGINE
# ==========================================

def filter_orders(
    orders,
    cities,
    hour_bands,
    weeks,
    experiment_groups
):

    filtered = orders.loc[
        orders["city"].isin(cities)
        & orders["hour_band"].isin(hour_bands)
        & orders["launch_week"].isin(weeks)
        & orders["experiment_group"].isin(
            experiment_groups
        )
    ].copy()

    return filtered


# ==========================================
# DYNAMIC KPI CALCULATIONS
# ==========================================

def calculate_kpis(orders):

    total_orders = len(orders)

    if total_orders == 0:

        return {
            "total_orders": 0,
            "gross_gmv": 0,
            "net_gmv": 0,
            "aov": None,
            "total_cm": 0,
            "cm_per_order": None,
            "repeat_rate": None,
            "on_time_pct": None,
            "unique_customers": 0,
            "refund_rate": None
        }

    gross_gmv = orders["gmv"].sum()

    net_gmv = orders["net_gmv"].sum()

    total_cm = orders["contribution_margin"].sum()

    customer_frequency = (
        orders.groupby("customer_id")
        .size()
    )

    repeat_rate = (
        customer_frequency.ge(2).mean() * 100
    )

    return {
        "total_orders": total_orders,

        "gross_gmv": gross_gmv,

        "net_gmv": net_gmv,

        "aov": gross_gmv / total_orders,

        "total_cm": total_cm,

        "cm_per_order": total_cm / total_orders,

        "repeat_rate": repeat_rate,

        "on_time_pct":
            orders["on_time"].mean() * 100,

        "unique_customers":
            orders["customer_id"].nunique(),

        "refund_rate":
            orders["refund_amount"].sum()
            / gross_gmv * 100
            if gross_gmv > 0 else None
    }

