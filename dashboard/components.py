import streamlit as st
import plotly.graph_objects as go
import pandas as pd
from html import escape

# ==========================================
# DESIGN CONSTANTS
# ==========================================

BACKGROUND = "#090E1A"
SURFACE = "#121B2B"
BORDER = "#263143"
ACCENT = "#D8FA57"
POSITIVE = "#5EEAD4"
NEGATIVE = "#FB7185"
TEXT = "#F1F5F9"
MUTED = "#94A3B8"

CITY_COLORS = {
    "Bengaluru": "#D8FA57",
    "Mumbai": "#5EEAD4",
    "Gurugram": "#818CF8",
    "Hyderabad": "#FB7185"
}

GROUP_COLORS = {
    "control": "#818CF8",
    "free_delivery": "#D8FA57"
}

HOUR_COLORS = {
    "Day": "#FBBF24",
    "Night": "#818CF8"
}


# ==========================================
# NUMBER FORMATTING
# ==========================================

def format_inr(value, compact=False):

    if value is None or pd.isna(value):
        return "N/A"

    sign = "-" if value < 0 else ""
    value = abs(value)

    if compact:

        if value >= 10000000:
            return f"{sign}₹{value / 10000000:.2f} Cr"

        if value >= 100000:
            return f"{sign}₹{value / 100000:.2f} L"

        if value >= 1000:
            return f"{sign}₹{value / 1000:.2f} K"

    return f"{sign}₹{value:,.2f}"


def format_pct(value):

    if value is None or pd.isna(value):
        return "N/A"

    return f"{value:.2f}%"


def margin_color(value):

    if value is None or pd.isna(value):
        return MUTED

    return POSITIVE if value >= 0 else NEGATIVE


# ==========================================
# HERO HEADER
# ==========================================

def hero(eyebrow, title, description):

    st.markdown(
        f"""
        <div class="hero-section">
            <div class="hero-eyebrow">
                {escape(eyebrow)}
            </div>
            <div class="hero-title">
                {escape(title)}
            </div>
            <div class="hero-description">
                {escape(description)}
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )


# ==========================================
# KPI CARD
# ==========================================

def kpi_card(
    label,
    value,
    caption="",
    color=TEXT
):

    st.markdown(
        f"""
        <div class="kpi-card">
            <div class="kpi-label">
                {escape(str(label))}
            </div>
            <div class="kpi-value"
                 style="color:{color}">
                {escape(str(value))}
            </div>
            <div class="kpi-caption">
                {escape(str(caption))}
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )


# ==========================================
# SECTION HEADING
# ==========================================

def section(title, subtitle=""):

    st.markdown(
        f"""
        <div class="section-title">
            {escape(title)}
        </div>
        <div class="section-subtitle">
            {escape(subtitle)}
        </div>
        """,
        unsafe_allow_html=True
    )


# ==========================================
# BUSINESS INSIGHT CARD
# ==========================================

def insight_card(title, description, color=ACCENT):

    st.markdown(
        f"""
        <div class="insight-card"
             style="border-left-color:{color}">
            <div class="insight-title">
                {escape(title)}
            </div>
            <div class="insight-text">
                {escape(description)}
            </div>
        </div>
        """,
        unsafe_allow_html=True
    )


# ==========================================
# PLOTLY CHART THEME
# ==========================================

def style_chart(fig, height=380):

    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor=SURFACE,
        plot_bgcolor=SURFACE,
        font=dict(
            family="Arial, sans-serif",
            size=12,
            color=TEXT
        ),
        height=height,
        margin=dict(
            l=35,
            r=25,
            t=45,
            b=35
        ),
        legend=dict(
            orientation="h",
            yanchor="bottom",
            y=1.02,
            xanchor="right",
            x=1
        ),
        hoverlabel=dict(
            bgcolor=SURFACE,
            font_color=TEXT,
            bordercolor=BORDER
        ),
        colorway=[
            ACCENT,
            POSITIVE,
            "#818CF8",
            NEGATIVE,
            "#FBBF24"
        ]
    )

    fig.update_xaxes(
        showgrid=False,
        linecolor=BORDER,
        tickfont=dict(color=MUTED)
    )

    fig.update_yaxes(
        gridcolor=BORDER,
        zerolinecolor=MUTED,
        tickfont=dict(color=MUTED)
    )

    return fig


# ==========================================
# FOOTER
# ==========================================

def footer():

    st.markdown(
        """
        <div class="dashboard-footer">
            ZIPPTO NIGHT OWL INTELLIGENCE SUITE
            | India AI Open 2026
            | Data-driven business decisions
        </div>
        """,
        unsafe_allow_html=True
    )