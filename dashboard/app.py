import streamlit as st
from pathlib import Path
from unit_economics import render_unit_economics
from ai_copilot import render_copilot
from extra_pages import demand, experiment, customers, simulator, explorer

from data_loader import (
    load_orders,
    filter_orders,
    calculate_kpis
)

from components import (
    hero,
    kpi_card,
    section,
    insight_card,
    footer,
    format_inr,
    format_pct,
    margin_color,
    ACCENT,
    POSITIVE,
    NEGATIVE,
    TEXT
)
from charts import (
    profitability_waterfall,
    city_profitability,
    weekly_demand,
    city_distribution
)

# ==========================================
# PAGE CONFIGURATION
# ==========================================

st.set_page_config(
    page_title="Zippto | Night Owl Intelligence",
    page_icon="⚡",
    layout="wide",
    initial_sidebar_state="expanded"
)

css_path = Path(__file__).parent / "styles.css"

st.markdown(
    f"<style>{css_path.read_text(encoding='utf-8')}</style>",
    unsafe_allow_html=True
)

# ==========================================
# LOAD DATA
# ==========================================

orders = load_orders()

all_cities = sorted(
    orders["city"].unique().tolist()
)

all_weeks = sorted(
    orders["launch_week"].unique().tolist()
)

all_groups = [
    "control",
    "free_delivery"
]

# ==========================================
# SIDEBAR NAVIGATION
# ==========================================

with st.sidebar:

    st.markdown(
        """
        <div class="brand-logo">zippto.</div>
        <div class="brand-subtitle">
            Night Owl Intelligence
        </div>
        """,
        unsafe_allow_html=True
    )

    st.divider()

    st.caption("WORKSPACE")

    page = st.radio(
        "Navigation",
        [
            "Executive Overview",
            "Unit Economics",
            "Demand Intelligence",
            "Experiment Lab",
            "Customer Intelligence",
            "Strategy Simulator",
            "Data Explorer",
            "Ask Your Data"
        ],
        label_visibility="collapsed"
    )

    st.divider()

    st.caption("GLOBAL FILTERS")

    def reset_filters():

        st.session_state["city_filter"] = all_cities
        st.session_state["hour_filter"] = ["Night"]
        st.session_state["week_filter"] = (
            min(all_weeks),
            max(all_weeks)
        )
        st.session_state["group_filter"] = all_groups

    st.button(
        "Reset filters",
        on_click=reset_filters,
        use_container_width=True
    )

    cities = st.multiselect(
        "City",
        options=all_cities,
        default=all_cities,
        key="city_filter"
    )

    hour_bands = st.multiselect(
        "Hour band",
        options=["Night", "Day"],
        default=["Night"],
        key="hour_filter"
    )

    week_range = st.slider(
        "Launch week",
        min_value=int(min(all_weeks)),
        max_value=int(max(all_weeks)),
        value=(
            int(min(all_weeks)),
            int(max(all_weeks))
        ),
        key="week_filter"
    )

    experiment_groups = st.multiselect(
        "Experiment group",
        options=all_groups,
        default=all_groups,
        format_func=lambda x: {
            "control": "Control",
            "free_delivery": "Free Delivery"
        }[x],
        key="group_filter"
    )

    st.divider()

    st.caption("DATA COVERAGE")

    st.markdown(
        """
        **28 Sep – 22 Nov 2026**

        4 cities · 8 weeks  
        42,000 assigned customers
        """
    )

# ==========================================
# APPLY GLOBAL FILTERS
# ==========================================

weeks = list(
    range(
        week_range[0],
        week_range[1] + 1
    )
)

filtered = filter_orders(
    orders,
    cities,
    hour_bands,
    weeks,
    experiment_groups
)

kpis = calculate_kpis(filtered)

# ==========================================
# EXECUTIVE OVERVIEW
# ==========================================

if page == "Executive Overview":

    hero(
        "Executive Command Center",
        "Intelligence after midnight.",
        "Transforming overnight demand into "
        "profitable business decisions."
    )

    st.caption(
        f"Showing {len(filtered):,} delivered orders"
        f" | {len(cities)} selected cities"
        f" | Weeks {week_range[0]}–{week_range[1]}"
    )

    if filtered.empty:

        st.warning(
            "No orders match the selected filters. "
            "Please adjust your selections."
        )

    else:

        # ==================================
        # PRIMARY KPI ROW
        # ==================================

        c1, c2, c3 = st.columns(3)

        with c1:

            kpi_card(
                "Delivered Orders",
                f"{kpis['total_orders']:,}",
                "Completed orders in selected scope",
                ACCENT
            )

        with c2:

            kpi_card(
                "Gross GMV",
                format_inr(
                    kpis["gross_gmv"],
                    compact=True
                ),
                "Before refunds"
            )

        with c3:

            kpi_card(
                "Contribution Margin",
                format_inr(
                    kpis["total_cm"],
                    compact=True
                ),
                "After allocated operating costs",
                margin_color(kpis["total_cm"])
            )

        st.write("")

        # ==================================
        # SECONDARY KPI ROW
        # ==================================

        c4, c5, c6 = st.columns(3)

        with c4:

            kpi_card(
                "Average Order Value",
                format_inr(kpis["aov"]),
                "Gross GMV per delivered order"
            )

        with c5:

            kpi_card(
                "Contribution / Order",
                format_inr(kpis["cm_per_order"]),
                "Allocated margin per order",
                margin_color(kpis["cm_per_order"])
            )

        with c6:

            kpi_card(
                "Repeat Customer Rate",
                format_pct(kpis["repeat_rate"]),
                "Customers with 2+ selected orders"
            )

        st.write("")

        # ==================================
        # OPERATIONAL KPI ROW
        # ==================================

        c7, c8, c9 = st.columns(3)

        with c7:

            kpi_card(
                "On-Time Delivery",
                format_pct(kpis["on_time_pct"]),
                "Within promised delivery time",
                POSITIVE
            )

        with c8:

            kpi_card(
                "Unique Customers",
                f"{kpis['unique_customers']:,}",
                "Customers with delivered orders"
            )

        with c9:

            kpi_card(
                "Refund Rate",
                format_pct(kpis["refund_rate"]),
                "Refunded GMV / gross GMV"
            )
                    # ==================================
        # EXECUTIVE VISUALIZATIONS
        # ==================================

        section(
            "Financial performance",
            "Understand revenue, operating costs "
            "and contribution profitability."
        )

        left, right = st.columns(2)

        with left:

            st.markdown("**Profitability waterfall**")

            st.plotly_chart(
                profitability_waterfall(filtered),
                use_container_width=True,
                key="overview_waterfall"
            )

        with right:

            st.markdown("**City profitability**")

            st.plotly_chart(
                city_profitability(filtered),
                use_container_width=True,
                key="overview_city_profit"
            )

        section(
            "Demand intelligence",
            "Track weekly demand and "
            "geographical order distribution."
        )

        left, right = st.columns([1.5, 1])

        with left:

            st.markdown("**Weekly order trends**")

            st.plotly_chart(
                weekly_demand(filtered),
                use_container_width=True,
                key="overview_weekly_demand"
            )

        with right:

            st.markdown("**City demand share**")

            st.plotly_chart(
                city_distribution(filtered),
                use_container_width=True,
                key="overview_city_share"
            )

        # ==================================
        # DYNAMIC BUSINESS INSIGHTS
        # ==================================

        section(
            "Executive signals",
            "Automatically generated from "
            "your selected data."
        )

        left, right = st.columns(2)

        with left:

            if kpis["total_cm"] < 0:

                insight_card(
                    "Profitability pressure",
                    "The selected segment generated "
                    f"a contribution loss of "
                    f"{format_inr(abs(kpis['total_cm']), True)}. "
                    "Review order density, pricing "
                    "and operating costs.",
                    NEGATIVE
                )

            else:

                insight_card(
                    "Positive contribution",
                    "The selected segment generated "
                    f"{format_inr(kpis['total_cm'], True)} "
                    "in contribution margin.",
                    POSITIVE
                )

        with right:

            insight_card(
                "Customer engagement",
                f"{kpis['repeat_rate']:.2f}% of "
                "customers in the selected segment "
                "placed at least two orders. "
                "This measures repeat behaviour "
                "within the selected period.",
                ACCENT
            )

        st.caption(
            "Contribution margin uses observed "
            "order-level fixed-cost allocations. "
            "Group-level allocated margins do not "
            "represent incremental cash impact."
        )

# ==========================================
# OTHER PAGES — TO BE IMPLEMENTED
# ==========================================

elif page == "Unit Economics":

    render_unit_economics(filtered, cities)
elif page == "Demand Intelligence":
    demand(filtered)
elif page == "Experiment Lab":
    experiment(cities, weeks)
elif page == "Customer Intelligence":
    customers(filtered, orders, cities, weeks, experiment_groups)
elif page == "Strategy Simulator":
    simulator(orders, cities, weeks)
elif page == "Data Explorer":
    explorer(filtered)

elif page == "Ask Your Data":
    render_copilot()

footer()
