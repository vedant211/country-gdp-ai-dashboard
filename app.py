"""
Country GDP Comparison Dashboard
=================================
A clean Streamlit web app that compares the GDP of two countries
using real data from the World Bank API.

How to run:
    pip install -r requirements.txt
    streamlit run app.py
"""

# ── Import Libraries ──────────────────────────────────────────────────────────
# These are the tools our app needs to work.

import streamlit as st          # Streamlit builds the web interface
import requests                 # requests fetches data from the internet
import pandas as pd             # pandas helps organize data into tables
import plotly.graph_objects as go  # plotly draws interactive charts

# ── Page Configuration ────────────────────────────────────────────────────────
# This sets the browser tab title and makes the app use the full screen width.

st.set_page_config(
    page_title="Country GDP Comparison Dashboard",
    page_icon="🌍",
    layout="wide",
)

# ── Custom Styling ────────────────────────────────────────────────────────────
# This CSS makes the dashboard look clean and professional.

st.markdown("""
<style>
    /* Import a clean, modern font */
    @import url('https://fonts.googleapis.com/css2?family=DM+Sans:wght@400;500;700&family=JetBrains+Mono:wght@400;500&display=swap');

    /* Apply the font everywhere */
    html, body, [class*="css"] {
        font-family: 'DM Sans', sans-serif;
    }

    /* Style the main title */
    .dashboard-title {
        font-size: 2.2rem;
        font-weight: 700;
        color: #0f172a;
        margin-bottom: 0.2rem;
        letter-spacing: -0.5px;
    }

    .dashboard-subtitle {
        font-size: 1rem;
        color: #64748b;
        margin-bottom: 2rem;
    }

    /* Metric cards — the boxes that show numbers */
    .metric-card {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 12px;
        padding: 1.25rem 1.5rem;
        margin-bottom: 1rem;
        transition: box-shadow 0.2s ease;
    }
    .metric-card:hover {
        box-shadow: 0 4px 16px rgba(15, 23, 42, 0.08);
    }

    .metric-label {
        font-size: 0.8rem;
        font-weight: 500;
        color: #94a3b8;
        text-transform: uppercase;
        letter-spacing: 0.8px;
        margin-bottom: 0.35rem;
    }

    .metric-value {
        font-family: 'JetBrains Mono', monospace;
        font-size: 1.55rem;
        font-weight: 500;
        color: #0f172a;
    }

    .country-a { border-left: 4px solid #2563eb; }
    .country-b { border-left: 4px solid #f97316; }

    /* Insight box styling */
    .insight-box {
        background: linear-gradient(135deg, #f0f9ff 0%, #faf5ff 100%);
        border: 1px solid #c7d2fe;
        border-radius: 12px;
        padding: 1.5rem 1.75rem;
        margin-top: 1rem;
        line-height: 1.7;
        color: #1e293b;
        font-size: 0.95rem;
    }

    .insight-title {
        font-size: 1rem;
        font-weight: 700;
        color: #4338ca;
        margin-bottom: 0.5rem;
    }

    /* Section headers */
    .section-header {
        font-size: 1.15rem;
        font-weight: 700;
        color: #0f172a;
        margin: 1.5rem 0 1rem 0;
        padding-bottom: 0.5rem;
        border-bottom: 2px solid #e2e8f0;
    }

    /* Hide default Streamlit header and footer for cleaner look */
    #MainMenu {visibility: hidden;}
    header {visibility: hidden;}
    footer {visibility: hidden;}
</style>
""", unsafe_allow_html=True)


# ── Country Data ──────────────────────────────────────────────────────────────
# A dictionary mapping friendly country names to their World Bank country codes.
# The World Bank API uses 2-letter codes to identify countries.

COUNTRIES = {
    "USA": "US",
    "India": "IN",
    "China": "CN",
    "Japan": "JP",
    "Germany": "DE",
    "UK": "GB",
    "Canada": "CA",
    "France": "FR",
    "Brazil": "BR",
    "Australia": "AU",
}

# These are World Bank indicator codes. Each one measures something different.
INDICATORS = {
    "GDP (Current US$)":        "NY.GDP.MKTP.CD",    # Total GDP in US dollars
    "GDP per Capita (US$)":     "NY.GDP.PCAP.CD",    # GDP divided by population
    "Population":               "SP.POP.TOTL",       # Total population
    "GDP Growth Rate (%)":      "NY.GDP.MKTP.KD.ZG", # How fast GDP is growing
}


# ── Helper Functions ──────────────────────────────────────────────────────────
# These functions do the behind-the-scenes work: fetching data, formatting
# numbers, and generating the AI insight text.

@st.cache_data(ttl=3600, show_spinner=False)
def fetch_indicator(country_code: str, indicator_code: str, year: int = 2023):
    """
    Fetch a single indicator value from the World Bank API.

    How it works:
        1. We build a URL that asks the World Bank for a specific number.
        2. We send the request and get back JSON data.
        3. We dig through the response to find the actual value.

    Parameters:
        country_code  – e.g. "US" for the United States
        indicator_code – e.g. "NY.GDP.MKTP.CD" for GDP
        year          – which year to look up (default 2023)

    Returns:
        A tuple of (value, actual_year) or (None, None) if not found.

    The @st.cache_data decorator saves results so the app doesn't call
    the API again if you ask for the same data twice. ttl=3600 means
    the cache expires after 1 hour (3600 seconds).
    """
    # Try a range of recent years in case the latest year isn't available yet
    url = (
        f"https://api.worldbank.org/v2/country/{country_code}"
        f"/indicator/{indicator_code}"
        f"?date={year - 3}:{year}"  # Ask for a 4-year range
        f"&format=json"
        f"&per_page=10"
    )

    try:
        response = requests.get(url, timeout=15)
        response.raise_for_status()  # Raise an error if the request failed
        data = response.json()

        # The API returns a list with 2 items: [metadata, actual_data]
        if len(data) < 2 or data[1] is None:
            return None, None

        # Loop through results (newest first) and return the first non-null value
        for entry in data[1]:
            if entry["value"] is not None:
                return entry["value"], int(entry["date"])

        return None, None

    except Exception:
        return None, None


def fetch_all_data(country_code: str):
    """
    Fetch ALL four indicators for a single country.
    Returns a dictionary like:
        {
            "GDP (Current US$)": (value, year),
            "GDP per Capita (US$)": (value, year),
            ...
        }
    """
    results = {}
    for label, code in INDICATORS.items():
        value, year = fetch_indicator(country_code, code)
        results[label] = (value, year)
    return results


def format_number(value, indicator_label: str) -> str:
    """
    Turn a raw number into a human-readable string.
    Examples:
        15000000000000  → "$15.00 T"   (trillions, for GDP)
        65000           → "$65,000"     (for GDP per capita)
        1400000000      → "1.40 B"     (billions, for population)
        2.5             → "2.50%"      (for growth rate)
    """
    if value is None:
        return "N/A"

    if "Growth" in indicator_label:
        # Growth rate is already a percentage number
        return f"{value:,.2f}%"

    if "per Capita" in indicator_label:
        return f"${value:,.0f}"

    if "Population" in indicator_label:
        if value >= 1_000_000_000:
            return f"{value / 1_000_000_000:,.2f} B"
        if value >= 1_000_000:
            return f"{value / 1_000_000:,.1f} M"
        return f"{value:,.0f}"

    # GDP – show in trillions or billions
    if value >= 1_000_000_000_000:
        return f"${value / 1_000_000_000_000:,.2f} T"
    if value >= 1_000_000_000:
        return f"${value / 1_000_000_000:,.2f} B"
    return f"${value:,.0f}"


def generate_insight(name_a, data_a, name_b, data_b) -> str:
    """
    Generate a plain-English comparison paragraph.
    This looks at the numbers and writes a simple explanation
    that anyone can understand — no economics degree needed!
    """
    parts = []  # We'll collect sentences here, then join them.

    # ── GDP comparison ────────────────────────────────────────────────────────
    gdp_a = data_a["GDP (Current US$)"][0]
    gdp_b = data_b["GDP (Current US$)"][0]

    if gdp_a is not None and gdp_b is not None:
        if gdp_a > gdp_b:
            ratio = gdp_a / gdp_b
            parts.append(
                f"**{name_a}** has a larger total economy than **{name_b}** — "
                f"roughly {ratio:.1f}× bigger by GDP."
            )
        elif gdp_b > gdp_a:
            ratio = gdp_b / gdp_a
            parts.append(
                f"**{name_b}** has a larger total economy than **{name_a}** — "
                f"roughly {ratio:.1f}× bigger by GDP."
            )
        else:
            parts.append(f"**{name_a}** and **{name_b}** have roughly equal GDPs.")

    # ── Population comparison ─────────────────────────────────────────────────
    pop_a = data_a["Population"][0]
    pop_b = data_b["Population"][0]

    if pop_a is not None and pop_b is not None:
        if pop_a > pop_b:
            ratio = pop_a / pop_b
            parts.append(
                f"However, **{name_a}** has about {ratio:.1f}× more people "
                f"than **{name_b}**."
            )
        elif pop_b > pop_a:
            ratio = pop_b / pop_a
            parts.append(
                f"However, **{name_b}** has about {ratio:.1f}× more people "
                f"than **{name_a}**."
            )

    # ── GDP per capita comparison ─────────────────────────────────────────────
    pc_a = data_a["GDP per Capita (US$)"][0]
    pc_b = data_b["GDP per Capita (US$)"][0]

    if pc_a is not None and pc_b is not None:
        higher = name_a if pc_a > pc_b else name_b
        lower  = name_b if pc_a > pc_b else name_a
        ratio  = max(pc_a, pc_b) / min(pc_a, pc_b)
        parts.append(
            f"When you divide GDP by population, **{higher}** comes out ahead "
            f"with about {ratio:.1f}× higher GDP per capita than **{lower}**. "
            f"This means the average person in {higher} produces more "
            f"economic output."
        )

    # ── Growth rate comparison ────────────────────────────────────────────────
    gr_a = data_a["GDP Growth Rate (%)"][0]
    gr_b = data_b["GDP Growth Rate (%)"][0]

    if gr_a is not None and gr_b is not None:
        if gr_a > gr_b:
            parts.append(
                f"In terms of growth, **{name_a}**'s economy is expanding "
                f"faster at {gr_a:.1f}% vs. {gr_b:.1f}% for **{name_b}**."
            )
        elif gr_b > gr_a:
            parts.append(
                f"In terms of growth, **{name_b}**'s economy is expanding "
                f"faster at {gr_b:.1f}% vs. {gr_a:.1f}% for **{name_a}**."
            )
        else:
            parts.append("Both countries are growing at about the same rate.")

    if not parts:
        return "Data is unavailable for a meaningful comparison right now."

    return " ".join(parts)


def build_bar_chart(label, val_a, val_b, name_a, name_b, year_a, year_b):
    """
    Build a Plotly bar chart comparing one indicator between two countries.

    Parameters:
        label  – the indicator name (e.g. "GDP (Current US$)")
        val_a  – numeric value for country A
        val_b  – numeric value for country B
        name_a – display name of country A
        name_b – display name of country B
    """
    # Determine the year label to show
    year_label = ""
    if year_a and year_b:
        year_label = f" ({year_a})" if year_a == year_b else f" ({year_a}/{year_b})"
    elif year_a:
        year_label = f" ({year_a})"

    fig = go.Figure()

    fig.add_trace(go.Bar(
        x=[name_a],
        y=[val_a if val_a else 0],
        name=name_a,
        marker_color="#2563eb",        # Blue for country A
        marker_cornerradius=6,
        text=[format_number(val_a, label)],
        textposition="outside",
        textfont=dict(size=13, family="JetBrains Mono, monospace"),
    ))

    fig.add_trace(go.Bar(
        x=[name_b],
        y=[val_b if val_b else 0],
        name=name_b,
        marker_color="#f97316",        # Orange for country B
        marker_cornerradius=6,
        text=[format_number(val_b, label)],
        textposition="outside",
        textfont=dict(size=13, family="JetBrains Mono, monospace"),
    ))

    fig.update_layout(
        title=dict(
            text=f"{label}{year_label}",
            font=dict(size=15, family="DM Sans, sans-serif", color="#0f172a"),
        ),
        showlegend=False,
        height=340,
        margin=dict(l=40, r=40, t=60, b=40),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        yaxis=dict(
            showgrid=True,
            gridcolor="#f1f5f9",
            zeroline=False,
            showticklabels=False,
        ),
        xaxis=dict(
            showgrid=False,
            tickfont=dict(size=13, family="DM Sans, sans-serif"),
        ),
        bargap=0.5,
    )

    return fig


# ── App Layout ────────────────────────────────────────────────────────────────
# Everything below draws the actual user interface.

# Title
st.markdown('<div class="dashboard-title">🌍 Country GDP Comparison Dashboard</div>', unsafe_allow_html=True)
st.markdown('<div class="dashboard-subtitle">Compare economic indicators between countries using World Bank data</div>', unsafe_allow_html=True)

# ── Country selectors ────────────────────────────────────────────────────────
# Two dropdown menus side by side.

country_names = list(COUNTRIES.keys())

col_select_a, col_select_b = st.columns(2)

with col_select_a:
    # The first dropdown defaults to "USA" (index 0)
    selected_a = st.selectbox("🔵 Country A", country_names, index=0)

with col_select_b:
    # The second dropdown defaults to "India" (index 1)
    selected_b = st.selectbox("🟠 Country B", country_names, index=1)

# ── Warn if same country selected ────────────────────────────────────────────
if selected_a == selected_b:
    st.warning("⚠️ Please select two different countries to compare.")
    st.stop()  # Stop the app here — don't render the rest

# ── Fetch data ────────────────────────────────────────────────────────────────
# Show a spinner while we wait for the World Bank API to respond.

with st.spinner("Fetching data from the World Bank…"):
    data_a = fetch_all_data(COUNTRIES[selected_a])
    data_b = fetch_all_data(COUNTRIES[selected_b])

# ── Check if we got any data ─────────────────────────────────────────────────
all_none_a = all(v[0] is None for v in data_a.values())
all_none_b = all(v[0] is None for v in data_b.values())

if all_none_a or all_none_b:
    st.error(
        "❌ Could not fetch data from the World Bank API. "
        "This may be a network issue — please try again in a moment."
    )
    st.stop()

# ── Metric cards ──────────────────────────────────────────────────────────────
# Show the raw numbers in styled cards, two columns (one per country).

st.markdown('<div class="section-header">📊 Key Indicators</div>', unsafe_allow_html=True)

col_a, col_b = st.columns(2)

for label in INDICATORS:
    val_a, year_a = data_a[label]
    val_b, year_b = data_b[label]

    with col_a:
        year_tag = f" ({year_a})" if year_a else ""
        st.markdown(f"""
        <div class="metric-card country-a">
            <div class="metric-label">{selected_a} · {label}{year_tag}</div>
            <div class="metric-value">{format_number(val_a, label)}</div>
        </div>
        """, unsafe_allow_html=True)

    with col_b:
        year_tag = f" ({year_b})" if year_b else ""
        st.markdown(f"""
        <div class="metric-card country-b">
            <div class="metric-label">{selected_b} · {label}{year_tag}</div>
            <div class="metric-value">{format_number(val_b, label)}</div>
        </div>
        """, unsafe_allow_html=True)

# ── Bar charts ────────────────────────────────────────────────────────────────
# Draw a side-by-side bar chart for each indicator.

st.markdown('<div class="section-header">📈 Visual Comparison</div>', unsafe_allow_html=True)

# We use a 2×2 grid so the charts are compact.
chart_labels = list(INDICATORS.keys())

row1_left, row1_right = st.columns(2)
row2_left, row2_right = st.columns(2)

chart_slots = [row1_left, row1_right, row2_left, row2_right]

for slot, label in zip(chart_slots, chart_labels):
    val_a, year_a = data_a[label]
    val_b, year_b = data_b[label]
    with slot:
        fig = build_bar_chart(label, val_a, val_b, selected_a, selected_b, year_a, year_b)
        st.plotly_chart(fig, use_container_width=True)

# ── AI Insight ────────────────────────────────────────────────────────────────
# A plain-English summary so anyone can understand the comparison.

st.markdown('<div class="section-header">💡 AI Insight</div>', unsafe_allow_html=True)

insight_text = generate_insight(selected_a, data_a, selected_b, data_b)

st.markdown(f"""
<div class="insight-box">
    <div class="insight-title">What do these numbers mean?</div>
    {insight_text.replace("**", "<strong>").replace("**", "</strong>")}
</div>
""".replace("<strong>", "<strong>").replace("</strong>", "</strong>"),
unsafe_allow_html=True,
)

# We also render with st.markdown so bold text works reliably
st.markdown(insight_text)

# ── Footer ────────────────────────────────────────────────────────────────────
st.markdown("---")
st.markdown(
    "<div style='text-align:center; color:#94a3b8; font-size:0.8rem;'>"
    "Data sourced from the <a href='https://data.worldbank.org/' "
    "style='color:#6366f1;'>World Bank Open Data API</a>. "
    "Values shown are the most recent available year."
    "</div>",
    unsafe_allow_html=True,
)
