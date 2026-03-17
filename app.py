"""
Country GDP AI Dashboard — Upgraded Version
=============================================
A clean, beginner-friendly Streamlit dashboard that compares two countries
across key economic metrics using World Bank data.

Features:
  1. Side-by-side metric cards (GDP, GDP per capita, Population, Growth)
  2. 5-Year time-series comparison chart (switchable metric)
  3. GDP Components breakdown (consumption, government, capital, trade)
  4. AI-generated plain-English insight paragraph

Data source: World Bank Indicators API (https://api.worldbank.org/v2/)
"""

import streamlit as st
import requests
import pandas as pd
import plotly.graph_objects as go

# ──────────────────────────────────────────────
# CONFIGURATION
# ──────────────────────────────────────────────

# Country name → ISO-3166 alpha-2 code mapping
COUNTRIES = {
    "United States": "US",
    "India": "IN",
    "China": "CN",
    "Japan": "JP",
    "Germany": "DE",
    "United Kingdom": "GB",
    "Canada": "CA",
    "France": "FR",
    "Brazil": "BR",
    "Australia": "AU",
    "South Korea": "KR",
    "Indonesia": "ID",
    "Mexico": "MX",
    "Italy": "IT",
    "Spain": "ES",
}

# World Bank indicator codes for the main comparison
MAIN_INDICATORS = {
    "GDP": "NY.GDP.MKTP.CD",
    "GDP per Capita": "NY.GDP.PCAP.CD",
    "Population": "SP.POP.TOTL",
    "GDP Growth (%)": "NY.GDP.MKTP.KD.ZG",
}

# World Bank indicator codes for GDP component breakdown
GDP_COMPONENTS = {
    "Household Consumption (% GDP)": "NE.CON.PRVT.ZS",
    "Government Spending (% GDP)": "NE.CON.GOVT.ZS",
    "Gross Capital Formation (% GDP)": "NE.GDI.TOTL.ZS",
    "Exports (% GDP)": "NE.EXP.GNFS.ZS",
    "Imports (% GDP)": "NE.IMP.GNFS.ZS",
}

# Friendly colors for the two countries
COLOR_A = "#0068C9"  # blue
COLOR_B = "#FF4B4B"  # red-coral

# Plotly layout defaults
PLOTLY_LAYOUT = dict(
    paper_bgcolor="rgba(0,0,0,0)",
    plot_bgcolor="rgba(0,0,0,0)",
    font=dict(family="DM Sans, sans-serif", size=13),
    margin=dict(l=50, r=30, t=40, b=40),
    legend=dict(orientation="h", yanchor="bottom", y=1.02, xanchor="right", x=1),
)


# ──────────────────────────────────────────────
# HELPER FUNCTIONS — World Bank API
# ──────────────────────────────────────────────

@st.cache_data(ttl=3600, show_spinner=False)
def fetch_wb_indicator(country_code: str, indicator: str, num_years: int = 10) -> list:
    """
    Fetch data from the World Bank API for a single indicator and country.
    Returns a list of dicts: [{"year": 2023, "value": 12345.6}, ...] sorted by year.
    Filters out null values and keeps the most recent `num_years` entries.
    """
    url = (
        f"https://api.worldbank.org/v2/country/{country_code}"
        f"/indicator/{indicator}?format=json&per_page=60"
    )
    try:
        resp = requests.get(url, timeout=15)
        resp.raise_for_status()
        data = resp.json()
        if len(data) < 2 or data[1] is None:
            return []
        records = [
            {"year": int(item["date"]), "value": item["value"]}
            for item in data[1]
            if item["value"] is not None
        ]
        records.sort(key=lambda r: r["year"], reverse=True)
        return records[:num_years]
    except Exception:
        return []


def get_latest_value(records: list):
    """Return the most recent value from a list of records, or None."""
    return records[0]["value"] if records else None


def get_latest_year(records: list):
    """Return the year of the most recent record, or None."""
    return records[0]["year"] if records else None


def get_last_n_years(records: list, n: int = 5) -> pd.DataFrame:
    """
    Return a DataFrame with the last *n* non-null annual values,
    sorted ascending by year.
    """
    df = pd.DataFrame(records[:n])
    if df.empty:
        return df
    return df.sort_values("year").reset_index(drop=True)


# ──────────────────────────────────────────────
# FORMATTING HELPERS
# ──────────────────────────────────────────────

def fmt_number(value, is_pct=False):
    """Format a number for display: trillions / billions / millions or %."""
    if value is None:
        return "N/A"
    if is_pct:
        return f"{value:,.2f}%"
    abs_val = abs(value)
    if abs_val >= 1e12:
        return f"${value / 1e12:,.2f}T"
    if abs_val >= 1e9:
        return f"${value / 1e9:,.2f}B"
    if abs_val >= 1e6:
        return f"{value / 1e6:,.2f}M"
    return f"{value:,.0f}"


def fmt_metric(indicator_name: str, value):
    """Format a metric value based on its indicator name."""
    if value is None:
        return "Data not available"
    if "Growth" in indicator_name or "%" in indicator_name:
        return fmt_number(value, is_pct=True)
    if "Population" in indicator_name:
        if value >= 1e9:
            return f"{value / 1e9:,.2f}B"
        if value >= 1e6:
            return f"{value / 1e6:,.2f}M"
        return f"{value:,.0f}"
    return fmt_number(value)


# ──────────────────────────────────────────────
# AI INSIGHT GENERATOR (no paid LLM — pure logic)
# ──────────────────────────────────────────────

def generate_insight(name_a, name_b, metrics_a, metrics_b,
                     ts_data_a, ts_data_b, comp_a, comp_b):
    """
    Build a multi-paragraph plain-English insight from the fetched data.
    All logic is deterministic — no external LLM call required.
    """
    paragraphs = []

    # --- Paragraph 1: headline comparison ---
    gdp_a = metrics_a.get("GDP")
    gdp_b = metrics_b.get("GDP")
    growth_a = metrics_a.get("GDP Growth (%)")
    growth_b = metrics_b.get("GDP Growth (%)")
    pcap_a = metrics_a.get("GDP per Capita")
    pcap_b = metrics_b.get("GDP per Capita")

    parts = []
    if gdp_a and gdp_b:
        bigger, smaller = (name_a, name_b) if gdp_a > gdp_b else (name_b, name_a)
        ratio = max(gdp_a, gdp_b) / min(gdp_a, gdp_b)
        parts.append(
            f"{bigger} has a larger economy — roughly {ratio:.1f}× the GDP of {smaller}."
        )
    if pcap_a and pcap_b:
        higher = name_a if pcap_a > pcap_b else name_b
        parts.append(f"{higher} leads in GDP per capita, reflecting higher average output per person.")
    if growth_a is not None and growth_b is not None:
        faster = name_a if growth_a > growth_b else name_b
        parts.append(f"{faster} posted stronger recent GDP growth.")
    if parts:
        paragraphs.append(" ".join(parts))

    # --- Paragraph 2: 5-year trend ---
    def _trend_word(df):
        if df is None or df.empty or len(df) < 2:
            return "insufficient data"
        vals = df["value"].tolist()
        ups = sum(1 for i in range(1, len(vals)) if vals[i] > vals[i - 1])
        if ups >= len(vals) - 1:
            return "consistently rising"
        if ups == 0:
            return "declining"
        return "fluctuating"

    trend_a = _trend_word(ts_data_a)
    trend_b = _trend_word(ts_data_b)
    paragraphs.append(
        f"Over the last five years, {name_a}'s GDP trend has been {trend_a}, "
        f"while {name_b}'s has been {trend_b}."
    )

    # --- Paragraph 3: GDP composition ---
    comp_parts = []
    for label in ["Household Consumption (% GDP)", "Gross Capital Formation (% GDP)", "Exports (% GDP)"]:
        val_a = comp_a.get(label)
        val_b = comp_b.get(label)
        if val_a is not None and val_b is not None:
            higher_name = name_a if val_a > val_b else name_b
            short_label = label.split("(")[0].strip().lower()
            comp_parts.append(f"{higher_name} has a higher share of {short_label}")
    if comp_parts:
        paragraphs.append(
            "In terms of GDP composition, " + ", while ".join(comp_parts[:2]) + "."
        )

    return "\n\n".join(paragraphs) if paragraphs else "Not enough data to generate insights."


# ──────────────────────────────────────────────
# STREAMLIT APP
# ──────────────────────────────────────────────

def main():
    st.set_page_config(
        page_title="Country GDP Dashboard",
        page_icon="🌍",
        layout="wide",
    )

    # --- Custom CSS for a clean dashboard look ---
    st.markdown("""
    <style>
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;700&display=swap');
    html, body, [class*="stApp"] { font-family: 'DM Sans', sans-serif; }

    /* Metric card styling */
    div[data-testid="stMetric"] {
        background: linear-gradient(135deg, #f8f9fb 0%, #eef1f5 100%);
        border: 1px solid #dfe3ea;
        border-radius: 12px;
        padding: 18px 20px 14px;
    }
    div[data-testid="stMetric"] label { font-size: 0.82rem; color: #6b7280; }
    div[data-testid="stMetric"] [data-testid="stMetricValue"] { font-weight: 700; }

    /* Insight card */
    .insight-card {
        background: linear-gradient(135deg, #eef4ff 0%, #f0f7ff 100%);
        border-left: 4px solid #0068C9;
        border-radius: 10px;
        padding: 20px 24px;
        margin: 8px 0;
        line-height: 1.7;
        color: #1e293b;
        font-size: 0.95rem;
    }

    /* Section dividers */
    hr { border: none; border-top: 1px solid #e5e7eb; margin: 2rem 0; }

    /* Hide default Streamlit footer & menu for cleaner look */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    </style>
    """, unsafe_allow_html=True)

    # ── Header ──
    st.markdown("## 🌍 Country GDP AI Dashboard")
    st.caption("Compare economies side-by-side using live World Bank data")
    st.markdown("---")

    # ── Country selectors ──
    country_names = list(COUNTRIES.keys())
    col_sel1, col_sel2 = st.columns(2)
    with col_sel1:
        name_a = st.selectbox("Country A", country_names, index=0)
    with col_sel2:
        name_b = st.selectbox("Country B", country_names, index=1)

    code_a = COUNTRIES[name_a]
    code_b = COUNTRIES[name_b]

    # ── Fetch data ──
    with st.spinner("Fetching data from World Bank…"):
        # Main indicators — latest values
        metrics_a, metrics_b = {}, {}
        years_a, years_b = {}, {}
        for label, ind_code in MAIN_INDICATORS.items():
            recs_a = fetch_wb_indicator(code_a, ind_code)
            recs_b = fetch_wb_indicator(code_b, ind_code)
            metrics_a[label] = get_latest_value(recs_a)
            metrics_b[label] = get_latest_value(recs_b)
            years_a[label] = get_latest_year(recs_a)
            years_b[label] = get_latest_year(recs_b)

        # 5-year time series for all main indicators
        ts_frames_a, ts_frames_b = {}, {}
        for label, ind_code in MAIN_INDICATORS.items():
            recs_a = fetch_wb_indicator(code_a, ind_code)
            recs_b = fetch_wb_indicator(code_b, ind_code)
            ts_frames_a[label] = get_last_n_years(recs_a, 5)
            ts_frames_b[label] = get_last_n_years(recs_b, 5)

        # GDP Components
        comp_a, comp_b = {}, {}
        comp_years_a, comp_years_b = {}, {}
        for label, ind_code in GDP_COMPONENTS.items():
            recs_a = fetch_wb_indicator(code_a, ind_code)
            recs_b = fetch_wb_indicator(code_b, ind_code)
            comp_a[label] = get_latest_value(recs_a)
            comp_b[label] = get_latest_value(recs_b)
            comp_years_a[label] = get_latest_year(recs_a)
            comp_years_b[label] = get_latest_year(recs_b)

    # ─────────────────────────────────────
    # SECTION 1 — Key Metric Cards
    # ─────────────────────────────────────
    st.markdown("### 📊 Key Metrics")
    for label in MAIN_INDICATORS:
        c1, c2 = st.columns(2)
        year_a_str = f" ({years_a[label]})" if years_a[label] else ""
        year_b_str = f" ({years_b[label]})" if years_b[label] else ""
        with c1:
            st.metric(
                label=f"{name_a} — {label}{year_a_str}",
                value=fmt_metric(label, metrics_a[label]),
            )
        with c2:
            st.metric(
                label=f"{name_b} — {label}{year_b_str}",
                value=fmt_metric(label, metrics_b[label]),
            )

    st.markdown("---")

    # ─────────────────────────────────────
    # SECTION 2 — 5-Year Time-Series Chart
    # ─────────────────────────────────────
    st.markdown("### 📈 5-Year Comparison")
    ts_metric = st.selectbox(
        "Select metric for the time-series chart",
        list(MAIN_INDICATORS.keys()),
        index=0,
    )

    df_a = ts_frames_a[ts_metric]
    df_b = ts_frames_b[ts_metric]

    if df_a.empty and df_b.empty:
        st.info("No time-series data available for this metric.")
    else:
        fig = go.Figure()
        if not df_a.empty:
            fig.add_trace(go.Scatter(
                x=df_a["year"], y=df_a["value"],
                mode="lines+markers", name=name_a,
                line=dict(color=COLOR_A, width=3),
                marker=dict(size=7),
            ))
        if not df_b.empty:
            fig.add_trace(go.Scatter(
                x=df_b["year"], y=df_b["value"],
                mode="lines+markers", name=name_b,
                line=dict(color=COLOR_B, width=3),
                marker=dict(size=7),
            ))
        fig.update_layout(
            **PLOTLY_LAYOUT,
            title=dict(text=f"{ts_metric} — Last 5 Years", font=dict(size=16)),
            xaxis=dict(title="Year", dtick=1, gridcolor="#f0f0f0"),
            yaxis=dict(title=ts_metric, gridcolor="#f0f0f0"),
            hovermode="x unified",
        )
        st.plotly_chart(fig, use_container_width=True)

    st.markdown("---")

    # ─────────────────────────────────────
    # SECTION 3 — GDP Components Breakdown
    # ─────────────────────────────────────
    st.markdown("### 🧩 GDP Components Breakdown")
    st.caption("Share of GDP (%) — latest available year per indicator")

    # Build comparison table
    comp_rows = []
    for label in GDP_COMPONENTS:
        val_a = comp_a[label]
        val_b = comp_b[label]
        comp_rows.append({
            "Component": label,
            name_a: f"{val_a:.1f}%" if val_a is not None else "N/A",
            name_b: f"{val_b:.1f}%" if val_b is not None else "N/A",
        })
    comp_df = pd.DataFrame(comp_rows)
    st.dataframe(comp_df, use_container_width=True, hide_index=True)

    # Grouped bar chart for GDP components
    short_labels = [l.split("(")[0].strip() for l in GDP_COMPONENTS]
    vals_a = [comp_a[l] if comp_a[l] is not None else 0 for l in GDP_COMPONENTS]
    vals_b = [comp_b[l] if comp_b[l] is not None else 0 for l in GDP_COMPONENTS]

    fig2 = go.Figure()
    fig2.add_trace(go.Bar(
        x=short_labels, y=vals_a, name=name_a,
        marker_color=COLOR_A, text=[f"{v:.1f}%" if v else "" for v in vals_a],
        textposition="outside",
    ))
    fig2.add_trace(go.Bar(
        x=short_labels, y=vals_b, name=name_b,
        marker_color=COLOR_B, text=[f"{v:.1f}%" if v else "" for v in vals_b],
        textposition="outside",
    ))
    fig2.update_layout(
        **PLOTLY_LAYOUT,
        barmode="group",
        title=dict(text="GDP Components Comparison (% of GDP)", font=dict(size=16)),
        yaxis=dict(title="% of GDP", gridcolor="#f0f0f0"),
        xaxis=dict(title=""),
    )
    st.plotly_chart(fig2, use_container_width=True)

    st.caption(
        "**Note:** In national accounts, GDP = Consumption + Government Spending "
        "+ Capital Formation + (Exports − Imports). Imports are shown here as a "
        "positive percentage for easy comparison."
    )

    st.markdown("---")

    # ─────────────────────────────────────
    # SECTION 4 — AI Insight
    # ─────────────────────────────────────
    st.markdown("### 🤖 AI Insight")
    insight = generate_insight(
        name_a, name_b,
        metrics_a, metrics_b,
        ts_frames_a.get("GDP", pd.DataFrame()),
        ts_frames_b.get("GDP", pd.DataFrame()),
        comp_a, comp_b,
    )
    st.markdown(f'<div class="insight-card">{insight}</div>', unsafe_allow_html=True)

    # ── Footer ──
    st.markdown("---")
    st.caption("Data: World Bank Open Data API  •  Built with Streamlit & Plotly")


# ──────────────────────────────────────────────
# RUN
# ──────────────────────────────────────────────
if __name__ == "__main__":
    main()
