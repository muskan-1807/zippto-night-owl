import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from data_loader import load_report

from components import (
    hero,
    section,
    kpi_card,
    insight_card,
    format_inr,
    margin_color,
    style_chart,
    ACCENT,
    POSITIVE,
    NEGATIVE,
    MUTED,
    TEXT,
    HOUR_COLORS
)

from charts import (
    profitability_waterfall,
    city_profitability
)


def render_unit_economics(filtered, cities):

    hero(
        "Financial Intelligence",
        "The economics of midnight.",
        "Understanding revenue, operating costs "
        "and the path to sustainable profitability."
    )

    if filtered.empty:

        st.warning("No orders match the selected filters.")
        return

    # ======================================
    # UNIT ECONOMICS KPIs
    # ======================================

    n = len(filtered)

    revenue = filtered["net_revenue"].sum() / n

    variable = filtered["variable_cost"].sum() / n

    fixed = filtered["allocated_store_cost"].sum() / n

    cm = filtered["contribution_margin"].sum() / n

    cols = st.columns(4)

    metrics = [
        (
            "Revenue / Order",
            revenue,
            "Goods margin + delivery fee",
            ACCENT
        ),
        (
            "Variable Cost / Order",
            variable,
            "Rider + packaging",
            TEXT
        ),
        (
            "Fixed Cost / Order",
            fixed,
            "Allocated store operating cost",
            TEXT
        ),
        (
            "Contribution / Order",
            cm,
            "After operating costs",
            margin_color(cm)
        )
    ]

    for col, metric in zip(cols, metrics):

        label, value, caption, color = metric

        with col:

            kpi_card(
                label,
                format_inr(value),
                caption,
                color
            )

    # ======================================
    # PROFITABILITY CHARTS
    # ======================================

    section(
        "Profitability decomposition",
        "Financial performance within "
        "the selected global filters."
    )

    left, right = st.columns(2)

    with left:

        st.markdown("**Revenue to contribution**")

        st.plotly_chart(
            profitability_waterfall(filtered),
            use_container_width=True,
            key="unit_waterfall"
        )

    with right:

        st.markdown("**City contribution margin**")

        st.plotly_chart(
            city_profitability(filtered),
            use_container_width=True,
            key="unit_city_profit"
        )

    # ======================================
    # COST STRUCTURE
    # ======================================

    section(
        "Operating cost structure",
        "Average cost components per delivered order."
    )

    cost_data = filtered.groupby(
        "city"
    ).agg(
        rider_cost=("rider_cost", "mean"),
        packaging_cost=("packaging_cost", "mean"),
        fixed_cost=("allocated_store_cost", "mean")
    ).reset_index()

    fig = go.Figure()

    cost_components = [
        ("rider_cost", "Rider cost", "#818CF8"),
        ("packaging_cost", "Packaging", "#5EEAD4"),
        ("fixed_cost", "Fixed store cost", "#FB7185")
    ]

    for column, label, color in cost_components:

        fig.add_trace(
            go.Bar(
                x=cost_data["city"],
                y=cost_data[column],
                name=label,
                marker_color=color,
                hovertemplate=(
                    "%{x}<br>₹%{y:.2f}"
                    "<extra></extra>"
                )
            )
        )

    fig.update_layout(
        barmode="stack",
        yaxis_title="Average cost per order (₹)"
    )

    st.plotly_chart(
        style_chart(fig),
        use_container_width=True,
        key="unit_cost_structure"
    )

    # ======================================
    # DAY VS NIGHT COMPARISON
    # ======================================

    section(
        "Day versus night economics",
        "Comparison within the selected filters. "
        "Select both hour bands to compare."
    )

    comparison = filtered.groupby(
        "hour_band"
    ).agg(
        orders=("order_id", "count"),
        gross_gmv=("gmv", "sum"),
        revenue=("net_revenue", "sum"),
        variable_cost=("variable_cost", "sum"),
        fixed_cost=("allocated_store_cost", "sum"),
        total_cm=("contribution_margin", "sum")
    ).reset_index()

    comparison["aov"] = (
        comparison["gross_gmv"]
        / comparison["orders"]
    )

    comparison["cm_per_order"] = (
        comparison["total_cm"]
        / comparison["orders"]
    )

    st.dataframe(
        comparison.round(2),
        use_container_width=True,
        hide_index=True
    )

    # ======================================
    # BREAK-EVEN ANALYSIS
    # ======================================

    section(
        "Path to break-even",
        "Full eight-week night operations baseline."
    )

    st.caption(
        "This section uses both experiment groups "
        "and all eight weeks of night operations. "
        "Only the city filter applies here."
    )

    breakeven = load_report(
        "break_even_analysis.csv"
    )

    breakeven = breakeven[
        breakeven["city"].isin(cities)
    ].copy()

    if breakeven.empty:

        st.warning("Select at least one city.")
        return

    breakeven = breakeven.sort_values(
        "required_growth_pct"
    )

    left, right = st.columns(2)

    with left:

        st.markdown("**Actual vs break-even demand**")

        fig = go.Figure()

        fig.add_trace(
            go.Bar(
                x=breakeven["city"],
                y=breakeven[
                    "avg_orders_per_store_night"
                ],
                name="Actual orders",
                marker_color="#818CF8",
                text=breakeven[
                    "avg_orders_per_store_night"
                ].round(1),
                textposition="auto"
            )
        )

        fig.add_trace(
            go.Bar(
                x=breakeven["city"],
                y=breakeven[
                    "break_even_orders_per_store"
                ],
                name="Break-even target",
                marker_color=ACCENT,
                text=breakeven[
                    "break_even_orders_per_store"
                ].round(1),
                textposition="auto"
            )
        )

        fig.update_layout(
            barmode="group",
            yaxis_title="Orders per store per night"
        )

        st.plotly_chart(
            style_chart(fig),
            use_container_width=True,
            key="unit_break_even"
        )

    with right:

        st.markdown("**Required demand growth**")

        growth = breakeven[
            "required_growth_pct"
        ]

        colors = [
            POSITIVE if v < 10
            else "#FBBF24" if v < 30
            else NEGATIVE
            for v in growth
        ]

        fig = go.Figure(
            go.Bar(
                x=growth,
                y=breakeven["city"],
                orientation="h",
                marker_color=colors,
                text=[
                    f"{v:.2f}%"
                    for v in growth
                ],
                textposition="auto"
            )
        )

        fig.update_layout(
            xaxis_title="Required growth (%)",
            showlegend=False
        )

        st.plotly_chart(
            style_chart(fig),
            use_container_width=True,
            key="unit_growth_required"
        )

    # ======================================
    # STRATEGIC ACTIONS
    # ======================================

    section(
        "City-level strategic actions",
        "Recommended actions based on "
        "the observed break-even gap."
    )

    for _, row in breakeven.iterrows():

        city = row["city"]

        growth = row["required_growth_pct"]

        reduction = row[
            "required_cost_reduction_pct"
        ]

        if growth < 10:

            action = "Optimize and retain"
            color = POSITIVE

        elif growth < 30:

            action = "Targeted optimization"
            color = "#FBBF24"

        else:

            action = "Evaluate operational restructuring"
            color = NEGATIVE

        insight_card(
            f"{city} — {action}",
            f"Break-even requires approximately "
            f"{growth:.2f}% additional order volume "
            f"or a {reduction:.2f}% reduction "
            f"in fixed store costs, holding other "
            f"unit economics constant.",
            color
        )

    st.caption(
        "Break-even estimates assume constant "
        "variable contribution per order. "
        "They are scenarios, not demand forecasts. "
        "City action thresholds are analytical "
        "recommendations, not official company policy."
    )

    with st.expander("View detailed break-even data"):

        st.dataframe(
            breakeven.round(2),
            use_container_width=True,
            hide_index=True
        )

        st.download_button(
            "Download break-even analysis",
            data=breakeven.to_csv(index=False),
            file_name="zippto_break_even.csv",
            mime="text/csv"
        )