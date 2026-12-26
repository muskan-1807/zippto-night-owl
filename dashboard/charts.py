import pandas as pd
import plotly.express as px
import plotly.graph_objects as go

from components import (
    style_chart,
    CITY_COLORS,
    HOUR_COLORS,
    ACCENT,
    POSITIVE,
    NEGATIVE,
    MUTED,
    TEXT,
    SURFACE
)


# ==========================================
# 1. PROFITABILITY WATERFALL
# ==========================================

def profitability_waterfall(orders):

    revenue = orders["net_revenue"].sum()

    variable_cost = orders["variable_cost"].sum()

    fixed_cost = orders[
        "allocated_store_cost"
    ].sum()

    cm = orders["contribution_margin"].sum()

    values = [
        revenue / 100000,
        -variable_cost / 100000,
        -fixed_cost / 100000,
        cm / 100000
    ]

    fig = go.Figure(
        go.Waterfall(
            orientation="v",

            measure=[
                "relative",
                "relative",
                "relative",
                "total"
            ],

            x=[
                "Net Revenue",
                "Variable Costs",
                "Fixed Store Costs",
                "Contribution"
            ],

            y=values,

            text=[
                f"₹{v:.2f} L"
                for v in values
            ],

            textposition="outside",

            connector={
                "line": {
                    "color": MUTED,
                    "dash": "dot"
                }
            },

            increasing={
                "marker": {
                    "color": ACCENT
                }
            },

            decreasing={
                "marker": {
                    "color": NEGATIVE
                }
            },

            totals={
                "marker": {
                    "color": (
                        POSITIVE
                        if cm >= 0
                        else NEGATIVE
                    )
                }
            },

            hovertemplate=(
                "%{x}<br>"
                "₹%{y:.2f} lakh"
                "<extra></extra>"
            )
        )
    )

    fig.update_layout(
        showlegend=False,
        yaxis_title="INR lakh",
        waterfallgap=0.35
    )

    return style_chart(fig, height=390)


# ==========================================
# 2. CITY PROFITABILITY
# ==========================================

def city_profitability(orders):

    city = orders.groupby(
        "city"
    ).agg(
        total_orders=("order_id", "count"),
        total_cm=("contribution_margin", "sum")
    ).reset_index()

    city["cm_per_order"] = (
        city["total_cm"]
        / city["total_orders"]
    )

    city = city.sort_values(
        "cm_per_order"
    )

    colors = [
        POSITIVE if value >= 0 else NEGATIVE
        for value in city["cm_per_order"]
    ]

    fig = go.Figure(
        go.Bar(
            x=city["cm_per_order"],
            y=city["city"],
            orientation="h",

            marker_color=colors,

            text=[
                f"₹{v:,.2f}"
                for v in city["cm_per_order"]
            ],

            textposition="auto",

            customdata=city[
                ["total_orders", "total_cm"]
            ].to_numpy(),

            hovertemplate=(
                "<b>%{y}</b><br>"
                "CM/order: ₹%{x:.2f}<br>"
                "Orders: %{customdata[0]:,.0f}<br>"
                "Total CM: ₹%{customdata[1]:,.2f}"
                "<extra></extra>"
            )
        )
    )

    fig.add_vline(
        x=0,
        line_color=MUTED,
        line_dash="dash"
    )

    fig.update_layout(
        showlegend=False,
        xaxis_title="Contribution per order (₹)",
        yaxis_title=None
    )

    return style_chart(fig, height=390)


# ==========================================
# 3. WEEKLY DEMAND TREND
# ==========================================

def weekly_demand(orders):

    weekly = orders.groupby(
        ["launch_week", "hour_band"]
    ).agg(
        total_orders=("order_id", "count"),
        gross_gmv=("gmv", "sum"),
        total_cm=("contribution_margin", "sum")
    ).reset_index()

    fig = px.bar(
        weekly,

        x="launch_week",
        y="total_orders",

        color="hour_band",

        color_discrete_map=HOUR_COLORS,

        barmode="group",

        custom_data=[
            "gross_gmv",
            "total_cm"
        ]
    )

    fig.update_traces(
        hovertemplate=(
            "Week %{x}<br>"
            "Orders: %{y:,}<br>"
            "GMV: ₹%{customdata[0]:,.2f}<br>"
            "CM: ₹%{customdata[1]:,.2f}"
            "<extra></extra>"
        )
    )

    fig.update_layout(
        xaxis_title="Launch week",
        yaxis_title="Delivered orders",
        legend_title_text=""
    )

    fig.update_xaxes(
        dtick=1,
        tickprefix="W"
    )

    return style_chart(fig, height=360)


# ==========================================
# 4. CITY DEMAND DISTRIBUTION
# ==========================================

def city_distribution(orders):

    city = orders.groupby(
        "city"
    ).size().reset_index(
        name="total_orders"
    )

    fig = go.Figure(
        go.Pie(
            labels=city["city"],
            values=city["total_orders"],

            hole=0.72,

            marker={
                "colors": [
                    CITY_COLORS.get(c, ACCENT)
                    for c in city["city"]
                ],

                "line": {
                    "color": SURFACE,
                    "width": 3
                }
            },

            textinfo="percent",

            hovertemplate=(
                "<b>%{label}</b><br>"
                "Orders: %{value:,}<br>"
                "Share: %{percent}"
                "<extra></extra>"
            )
        )
    )

    fig.add_annotation(
        text=(
            f"<b>{len(orders):,}</b>"
            "<br>Orders"
        ),

        x=0.5,
        y=0.5,

        showarrow=False,

        font={
            "size": 20,
            "color": TEXT
        }
    )

    return style_chart(fig, height=360)