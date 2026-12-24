from pathlib import Path
from datetime import timedelta
import json
import re
import tempfile
import requests

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

import sys

PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from src.ask_your_data import load_sources, answer_question, resolve_follow_up_question


# ============================================================
# CONFIGURATION
# ============================================================

ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "reports"
PROCESSED = ROOT / "data" / "processed"

RESULTS_FILE = REPORTS / "business_results.json"
AUDIT_FILE = PROCESSED / "data_quality_audit.json"
ORDERS_FILE = PROCESSED / "orders_clean.csv"
REFUNDS_FILE = PROCESSED / "refunds_clean.csv"
STORES_FILE = PROCESSED / "stores_clean.csv"
RIDER_FILE = ROOT / "data" / "cost_rider_by_hour.csv"
COSTS_FILE = ROOT / "data" / "cost_sheet.json"
EXPERIMENT_ASSIGNMENTS_FILE = ROOT / "data" / "experiment_assignment.csv"
LAUNCH_DATE = pd.Timestamp("2026-09-28", tz="Asia/Kolkata")

st.set_page_config(
    page_title="Zippto Intelligence",
    page_icon="ðŸŒ™",
    layout="wide",
    initial_sidebar_state="expanded"
)


# ZIPPTO DARK DATE RANGE TEXT
st.markdown("""
<style>
/* Make selected date range clearly visible */
[data-testid="stSidebar"] [data-testid="stAlert"] p {
    color: #111827 !important;
    font-weight: 750 !important;
    font-size: 15px !important;
}

/* Keep date range text dark across nested elements */
[data-testid="stSidebar"] [data-testid="stAlert"] [data-testid="stMarkdownContainer"] * {
    color: #111827 !important;
}
</style>
""", unsafe_allow_html=True)




# ZIPPTO DARK BUTTON THEME
st.markdown("""
<style>

/* ALL DASHBOARD BUTTONS */
.stButton > button,
.stDownloadButton > button,
[data-testid="stFormSubmitButton"] button,
[data-testid="stBaseButton-secondary"],
[data-testid="stBaseButton-primary"] {
    background: #064E3B !important;
    color: #FFFFFF !important;
    border: 1px solid #065F46 !important;
    border-radius: 9px !important;
    font-weight: 650 !important;
    min-height: 42px !important;
    box-shadow: 0 2px 6px rgba(15, 35, 55, 0.16) !important;
    transition: all 0.18s ease-in-out !important;
}

/* FORCE VISIBLE BUTTON TEXT AND ICONS */
.stButton > button *,
.stDownloadButton > button *,
[data-testid="stFormSubmitButton"] button * {
    color: #FFFFFF !important;
}

/* HOVER */
.stButton > button:hover,
.stDownloadButton > button:hover,
[data-testid="stFormSubmitButton"] button:hover,
[data-testid="stBaseButton-secondary"]:hover,
[data-testid="stBaseButton-primary"]:hover {
    background: #047857 !important;
    color: #FFFFFF !important;
    border-color: #047857 !important;
    transform: translateY(-1px);
}

/* KEYBOARD FOCUS */
.stButton > button:focus-visible,
.stDownloadButton > button:focus-visible {
    outline: 3px solid #38BDF8 !important;
    outline-offset: 2px !important;
}

/* DISABLED BUTTONS */
.stButton > button:disabled,
.stDownloadButton > button:disabled {
    background: #64748B !important;
    color: #E2E8F0 !important;
    opacity: 0.75 !important;
}

</style>
""", unsafe_allow_html=True)



# ============================================================
# CORPORATE VISUAL THEME
# ============================================================

st.markdown("""
<style>
.stApp {
    background-color: #F3F6FA;
    color: #172B4D;
}
.block-container {
    padding-top: 2rem;
    padding-bottom: 3rem;
    max-width: 100%;
    width: 100%;
    padding-left: 2rem;
    padding-right: 2rem;
}
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #10243A, #173B56);
}
[data-testid="stSidebar"] * {
    color: #F4F8FC !important;
}
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
    color: #C5D5E3 !important;
}
h1, h2, h3 {
    color: #142D4E !important;
    font-weight: 700 !important;
}
[data-testid="stMetric"] {
    background: #FFFFFF;
    border: 1px solid #E0E7EF;
    border-left: 4px solid #168C9B;
    padding: 18px 20px;
    border-radius: 10px;
    box-shadow: 0 2px 8px rgba(16,36,58,0.05);
}
[data-testid="stMetricLabel"] {
    color: #26384A !important;
    font-weight: 600 !important;
}
[data-testid="stMetricValue"] {
    color: #142D4E !important;
    font-weight: 750 !important;
}
[data-testid="stDataFrame"] {
    border: 1px solid #DCE5EE;
    border-radius: 9px;
    overflow: hidden;
}
[data-testid="stAlert"] {
    border-radius: 9px;
}
hr {
    border-color: #DCE5EE;
}
footer {
    visibility: hidden;
}
</style>
""", unsafe_allow_html=True)

px.defaults.template = "plotly_white"
px.defaults.color_discrete_sequence = [
    "#167D9A", "#18A999", "#E6A23C",
    "#526D82", "#8B79B8"
]






# ============================================================
# ADVANCED DASHBOARD UI
# ============================================================

st.markdown("""
<style>

/* GLOBAL */
.stApp {
    background: #F3F6FA;
}

.block-container {
    max-width: 100%;
    width: 100%;
    padding-left: 2rem;
    padding-right: 2rem;
    padding-top: 2rem;
    padding-bottom: 3rem;
}

/* SIDEBAR */
[data-testid="stSidebar"] {
    background: linear-gradient(165deg, #0D2035 0%, #153B55 100%);
    border-right: 1px solid #24465D;
}

[data-testid="stSidebar"] > div:first-child {
    padding-top: 1.8rem;
}

[data-testid="stSidebar"] h1,
[data-testid="stSidebar"] h2,
[data-testid="stSidebar"] h3 {
    color: #FFFFFF !important;
}

[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] p {
    color: #B9CCDB !important;
}



/* DATE PICKER VISIBILITY FIX */
[data-baseweb="popover"] {
    background: #FFFFFF !important;
}

[data-baseweb="calendar"],
[data-baseweb="calendar"] *,
[data-baseweb="datepicker"],
[data-baseweb="datepicker"] * {
    color: #064E3B !important;
}

[data-baseweb="calendar"] button,
[data-baseweb="datepicker"] button {
    color: #064E3B !important;
}

[data-baseweb="calendar"] button:hover {
    background: #DDF3F1 !important;
}

[data-baseweb="calendar"] [aria-selected="true"] {
    background: #087F8C !important;
    color: #FFFFFF !important;
}

[data-testid="stDateInput"] input {
    background: #FFFFFF !important;
    color: #064E3B !important;
    -webkit-text-fill-color: #064E3B !important;
    font-size: 15px !important;
    font-weight: 600 !important;
}

[data-testid="stDateInput"] svg {
    fill: #064E3B !important;
    color: #064E3B !important;
}

/* PROFESSIONAL TYPOGRAPHY AND NAVIGATION */

/* Larger navigation items */
[data-testid="stSidebar"] [role="radiogroup"] {
    gap: 10px !important;
}

[data-testid="stSidebar"] [role="radiogroup"] label {
    min-height: 56px !important;
    padding: 15px 17px !important;
    margin: 5px 0 !important;
    border-radius: 11px !important;
}

[data-testid="stSidebar"] [role="radiogroup"] label p,
[data-testid="stSidebar"] [role="radiogroup"] label span {
    font-size: 16px !important;
    font-weight: 650 !important;
    line-height: 1.5 !important;
}

/* Larger, clearer typed text */
[data-testid="stSidebar"] input,
[data-testid="stSidebar"] textarea {
    font-family: Arial, sans-serif !important;
    font-size: 16px !important;
    font-weight: 500 !important;
    line-height: 1.6 !important;
    color: #064E3B !important;
    -webkit-text-fill-color: #064E3B !important;
    caret-color: #087F8C !important;
    background: #FFFFFF !important;
}

/* Larger filter labels */
[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p {
    font-size: 14px !important;
    font-weight: 650 !important;
}

/* Dropdown selected text */
[data-testid="stSidebar"] [data-baseweb="select"] {
    font-size: 15px !important;
}

/* More comfortable input height */
[data-testid="stSidebar"] [data-baseweb="input"] > div {
    min-height: 48px !important;
    border-radius: 9px !important;
}

/* Better placeholder visibility */
[data-testid="stSidebar"] input::placeholder {
    color: #718096 !important;
    -webkit-text-fill-color: #718096 !important;
    opacity: 1 !important;
}

/* NAVIGATION */
[data-testid="stSidebar"] [role="radiogroup"] {
    gap: 7px;
}

[data-testid="stSidebar"] [role="radiogroup"] label {
    background: rgba(255,255,255,0.045);
    border: 1px solid rgba(255,255,255,0.07);
    border-radius: 9px;
    padding: 11px 13px;
    margin: 3px 0;
    transition: all 0.2s ease;
}

[data-testid="stSidebar"] [role="radiogroup"] label:hover {
    background: rgba(35,190,177,0.16);
    border-color: #29B7AD;
    transform: translateX(3px);
}

[data-testid="stSidebar"] [role="radiogroup"] label:has(input:checked) {
    background: linear-gradient(90deg, #087F8C, #126A7B);
    border: 1px solid #43C7BE;
    box-shadow: 0 3px 12px rgba(0,0,0,0.18);
}

[data-testid="stSidebar"] [role="radiogroup"] label p {
    color: #F4F8FC !important;
    font-weight: 600;
}

/* SIDEBAR RADIO CIRCLES */
[data-testid="stSidebar"] [role="radiogroup"] label div[data-testid="stMarkdownContainer"] {
    color: #FFFFFF !important;
}

/* HEADINGS */
h1, h2, h3 {
    color: #142D4E !important;
    letter-spacing: -0.35px;
}

h2 {
    padding-bottom: 9px;
    border-bottom: 2px solid #DCE8EF;
}

/* KPI CARDS */
[data-testid="stMetric"] {
    background: #FFFFFF;
    border: 1px solid #E0E8EF;
    border-left: 4px solid #15999A;
    border-radius: 11px;
    padding: 19px 20px;
    box-shadow: 0 3px 12px rgba(22,45,70,0.045);
    transition: transform 0.2s ease, box-shadow 0.2s ease;
}

[data-testid="stMetric"]:hover {
    transform: translateY(-3px);
    box-shadow: 0 7px 18px rgba(22,45,70,0.10);
}

[data-testid="stMetricLabel"] {
    color: #26384A !important;
    font-size: 0.85rem !important;
    font-weight: 650 !important;
}

[data-testid="stMetricValue"] {
    color: #142D4E !important;
    font-size: 1.65rem !important;
    font-weight: 750 !important;
}


/* MULTISELECT SEARCH VISIBILITY FIX */
[data-testid="stSidebar"] [data-baseweb="select"] input {
    color: #064E3B !important;
    -webkit-text-fill-color: #064E3B !important;
    caret-color: #064E3B !important;
    background: #FFFFFF !important;
}

[data-testid="stSidebar"] [data-baseweb="select"] input::placeholder {
    color: #718096 !important;
    -webkit-text-fill-color: #718096 !important;
    opacity: 1 !important;
}

[data-testid="stSidebar"] [data-baseweb="popover"],
[data-testid="stSidebar"] [role="listbox"],
[data-testid="stSidebar"] [role="option"] {
    background-color: #FFFFFF !important;
    color: #064E3B !important;
}

[data-testid="stSidebar"] [role="option"] *,
[data-testid="stSidebar"] [role="listbox"] * {
    color: #064E3B !important;
}

[data-testid="stSidebar"] [data-baseweb="tag"] {
    background-color: #DDF3F1 !important;
}

[data-testid="stSidebar"] [data-baseweb="tag"] * {
    color: #075D6C !important;
}

/* SELECTBOX AND INPUTS */
div[data-baseweb="select"] > div {
    background: #FFFFFF;
    border: 1px solid #CBD8E3;
    border-radius: 8px;
    min-height: 43px;
}

div[data-baseweb="select"] > div:hover {
    border-color: #168C9B;
}

div[data-baseweb="input"] > div {
    background: #FFFFFF;
    border-radius: 8px;
    border-color: #CBD8E3;
}

.stTextInput input,
.stNumberInput input {
    color: #064E3B;
}

/* BUTTONS */
.stButton > button,
.stDownloadButton > button {
    background: linear-gradient(100deg, #087F8C, #126A7B);
    color: #FFFFFF;
    border: none;
    border-radius: 8px;
    padding: 8px 18px;
    font-weight: 650;
    transition: all 0.2s ease;
}

.stButton > button:hover,
.stDownloadButton > button:hover {
    background: #075D6C;
    color: #FFFFFF;
    border: none;
    transform: translateY(-2px);
    box-shadow: 0 4px 12px rgba(8,127,140,0.2);
}

/* DATA TABLES */
[data-testid="stDataFrame"] {
    background: #FFFFFF;
    border: 1px solid #DFE7EF;
    border-radius: 10px;
    overflow: hidden;
}

/* EXPANDERS */
[data-testid="stExpander"] {
    background: #FFFFFF;
    border: 1px solid #DFE7EF;
    border-radius: 9px;
}

/* ALERTS */
[data-testid="stAlert"] {
    border-radius: 9px;
}

/* CHART CONTAINERS */
[data-testid="stPlotlyChart"] {
    background: #FFFFFF;
    border: 1px solid #E6EDF3;
    border-radius: 10px;
    padding: 8px;
}

/* TABS */
.stTabs [data-baseweb="tab-list"] {
    gap: 8px;
    border-bottom: 1px solid #DCE5EE;
}

.stTabs [data-baseweb="tab"] {
    border-radius: 7px 7px 0 0;
    padding: 10px 17px;
}

/* DIVIDERS AND CAPTIONS */
hr {
    border-color: #DCE5EE;
}

.stCaption {
    color: #34495E;
}

/* FOCUS ACCESSIBILITY */
*:focus-visible {
    outline: 2px solid #20A6A5 !important;
    outline-offset: 2px;
}

/* FOOTER */
footer {
    visibility: hidden;
}


/* FORCE SELECTED DATE TEXT TO BE VISIBLE */
[data-testid="stDateInput"] input,
[data-testid="stDateInput"] input[type="text"],
[data-testid="stDateInput"] [data-baseweb="input"] input {
    color: #064E3B !important;
    -webkit-text-fill-color: #064E3B !important;
    opacity: 1 !important;
    font-size: 15px !important;
    font-weight: 700 !important;
    background-color: #FFFFFF !important;
}

[data-testid="stDateInput"] [data-baseweb="input"] {
    background-color: #FFFFFF !important;
}

[data-testid="stDateInput"] [data-baseweb="input"] > div {
    background-color: #FFFFFF !important;
}

[data-testid="stDateInput"] svg {
    color: #064E3B !important;
    fill: #064E3B !important;
}

</style>
""", unsafe_allow_html=True)


# ============================================================
# DATA LOADING
# ============================================================

@st.cache_data
def load_json(path):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


@st.cache_data
def load_csv(path):
    return pd.read_csv(path)


if not RESULTS_FILE.exists():
    st.error("Business results JSON was not found.")
    st.stop()

if not AUDIT_FILE.exists():
    st.error("Data quality audit JSON was not found.")
    st.stop()

try:
    results = load_json(RESULTS_FILE)
    audit = load_json(AUDIT_FILE)
except Exception as exc:
    st.error(f"Unable to load project data: {exc}")
    st.stop()


# ============================================================
# EXTRACT CANONICAL METRICS
# ============================================================

answers = results["business_answers"]
experiment = results["experiment_analysis"]
comparison = experiment["treatment_vs_control"]
groups = experiment["group_summaries"]

refund = results["refund_sensitivity"]
store = results["store_cost_audit"]
stats = results["experiment_statistical_validation"]

weekly = pd.DataFrame(results["weekly_experiment_trend"])



# ============================================================
# PRIVATE OPERATIONAL DATA ? SECURE GITHUB DOWNLOAD
# ============================================================

PRIVATE_DATA_FILES = {
    "orders_clean.csv": "data/processed/orders_clean.csv",
    "refunds_clean.csv": "data/processed/refunds_clean.csv",
    "stores_clean.csv": "data/processed/stores_clean.csv",
    "cost_rider_by_hour.csv": "data/cost_rider_by_hour.csv",
    "cost_sheet.json": "data/cost_sheet.json",
    "experiment_assignment.csv": "data/experiment_assignment.csv",
}


def download_private_operational_data():
    """
    Download private Zippto datasets using a read-only GitHub token
    stored exclusively in Streamlit Secrets.

    Files are written atomically to the system temporary directory.
    The token is never written to disk or displayed.
    """

    try:
        token = st.secrets["GITHUB_TOKEN"]
        repository = st.secrets["GITHUB_REPOSITORY"]
        branch = st.secrets["GITHUB_BRANCH"]

    except Exception:
        st.error(
            "Private data connection is not configured. "
            "Check GITHUB_TOKEN, GITHUB_REPOSITORY and "
            "GITHUB_BRANCH in Streamlit Secrets."
        )
        st.stop()

    if not token or not repository or not branch:
        st.error("Private GitHub configuration contains an empty value.")
        st.stop()

    if not re.fullmatch(
        r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+",
        str(repository)
    ):
        st.error("Invalid private GitHub repository configuration.")
        st.stop()

    cache_directory = (
        Path(tempfile.gettempdir()) / "zippto_private_operational_data"
    )

    cache_directory.mkdir(parents=True, exist_ok=True)

    headers = {
        "Authorization": f"Bearer {token}",
        "Accept": "application/vnd.github.raw+json",
        "X-GitHub-Api-Version": "2022-11-28",
    }

    downloaded_paths = {}

    for filename, repository_path in PRIVATE_DATA_FILES.items():

        destination = cache_directory / filename

        # Reuse completed cached files between Streamlit reruns.
        if destination.is_file() and destination.stat().st_size > 0:
            downloaded_paths[filename] = destination
            continue

        url = (
            f"https://api.github.com/repos/{repository}/contents/"
            f"{repository_path}"
        )

        temporary_path = destination.with_suffix(
            destination.suffix + ".part"
        )

        try:
            with requests.get(
                url,
                headers=headers,
                params={"ref": branch},
                stream=True,
                timeout=(20, 180),
            ) as response:

                if response.status_code == 401:
                    raise RuntimeError(
                        "GitHub authentication failed. Check the token."
                    )

                if response.status_code == 403:
                    raise RuntimeError(
                        "GitHub access denied. Check repository permissions."
                    )

                if response.status_code == 404:
                    raise RuntimeError(
                        f"Private repository file not found: {filename}"
                    )

                response.raise_for_status()

                with open(temporary_path, "wb") as output:
                    for chunk in response.iter_content(
                        chunk_size=1024 * 1024
                    ):
                        if chunk:
                            output.write(chunk)

            if not temporary_path.exists():
                raise RuntimeError("Download did not produce a file.")

            if temporary_path.stat().st_size == 0:
                raise RuntimeError("Downloaded file is empty.")

            temporary_path.replace(destination)

            downloaded_paths[filename] = destination

        except Exception as exc:

            if temporary_path.exists():
                temporary_path.unlink()

            raise RuntimeError(
                f"Unable to retrieve private dataset {filename}: {exc}"
            ) from None

    return downloaded_paths


try:
    _private_data_paths = download_private_operational_data()

    ORDERS_FILE = _private_data_paths["orders_clean.csv"]
    REFUNDS_FILE = _private_data_paths["refunds_clean.csv"]
    STORES_FILE = _private_data_paths["stores_clean.csv"]
    RIDER_FILE = _private_data_paths["cost_rider_by_hour.csv"]
    COSTS_FILE = _private_data_paths["cost_sheet.json"]
    EXPERIMENT_ASSIGNMENTS_FILE = (
        _private_data_paths["experiment_assignment.csv"]
    )

except Exception as exc:
    st.error(f"Private operational data connection failed: {exc}")
    st.stop()


# ============================================================
# CLEANED DATA AND UNIT ECONOMICS
# ============================================================

for required_file in [
    ORDERS_FILE, REFUNDS_FILE, STORES_FILE,
    RIDER_FILE, COSTS_FILE, EXPERIMENT_ASSIGNMENTS_FILE
]:
    if not required_file.is_file() or required_file.stat().st_size == 0:
        st.error(f"Private operational file is unavailable: {required_file.name}")
        st.stop()


@st.cache_data
def load_operational_data():
    orders = pd.read_csv(ORDERS_FILE)
    refunds = pd.read_csv(REFUNDS_FILE)
    stores = pd.read_csv(STORES_FILE)
    rider = pd.read_csv(RIDER_FILE)

    with open(COSTS_FILE, encoding="utf-8") as f:
        costs = json.load(f)

    orders["created_at"] = pd.to_datetime(
        orders["created_at"], utc=True
    ).dt.tz_convert("Asia/Kolkata")

    refunds["original_created_at"] = pd.to_datetime(
        refunds["original_created_at"], utc=True
    ).dt.tz_convert("Asia/Kolkata")

    orders["since_launch"] = orders["since_launch"].astype(bool)
    stores["night_enabled"] = stores["night_enabled"].astype(bool)

    rider_map = rider.set_index("hour")["rider_cost_per_order"]
    orders["rider_cost"] = orders["hour"].map(rider_map)

    if orders["rider_cost"].isna().any():
        raise ValueError("Rider cost missing for one or more order hours.")

    orders["net_revenue_before_refunds"] = (
        costs["gross_margin_on_goods"]
        * (orders["gmv"] - orders["discount"])
        + orders["delivery_fee"]
    )

    orders["variable_contribution"] = (
        orders["net_revenue_before_refunds"]
        - orders["rider_cost"]
        - costs["packaging_cost_per_order"]
    )

    orders["allocated_store_cost"] = 0.0

    night = orders.loc[
        orders["since_launch"]
        & (orders["period"] == "Night")
    ].copy()

    night_stores = stores.loc[
        stores["night_enabled"],
        ["store_id", "city"]
    ].copy()

    if night.empty or night_stores.empty:
        raise ValueError("Night orders or enabled stores are missing.")

    calendar = pd.date_range(
        LAUNCH_DATE.normalize(),
        night["created_at"].max().normalize(),
        freq="D",
        tz="Asia/Kolkata"
    )

    grid = (
        night_stores.assign(_k=1)
        .merge(
            pd.DataFrame({"night_date": calendar, "_k": 1}),
            on="_k"
        )
        .drop(columns="_k")
    )

    night["night_date"] = night["created_at"].dt.normalize()

    counts = (
        night.groupby(["store_id", "night_date"])
        .size()
        .rename("orders_in_store_night")
        .reset_index()
    )

    grid = grid.merge(
        counts,
        on=["store_id", "night_date"],
        how="left",
        validate="one_to_one"
    )

    grid["orders_in_store_night"] = (
        grid["orders_in_store_night"].fillna(0).astype(int)
    )

    grid["fixed_store_cost"] = (
        costs["night_store_cost_per_store_per_night_inr"]
    )

    enabled_ids = set(night_stores["store_id"])

    non_enabled = night.loc[
        ~night["store_id"].isin(enabled_ids)
    ]

    if not non_enabled.empty:
        raise ValueError("Night orders found at non-enabled stores.")

    night = night.merge(
        grid[["store_id", "night_date", "orders_in_store_night"]],
        on=["store_id", "night_date"],
        how="left",
        validate="many_to_one"
    )

    night["allocated_store_cost"] = (
        costs["night_store_cost_per_store_per_night_inr"]
        / night["orders_in_store_night"]
    )

    allocation = night.set_index("order_id")["allocated_store_cost"]

    orders["allocated_store_cost"] = (
        orders["order_id"].map(allocation).fillna(0.0)
    )

    orders["fully_loaded_contribution"] = (
        orders["variable_contribution"]
        - orders["allocated_store_cost"]
    )

    total_fixed = float(grid["fixed_store_cost"].sum())

    allocated_fixed = float(
        grid.loc[
            grid["orders_in_store_night"] > 0,
            "fixed_store_cost"
        ].sum()
    )

    zero_order_cost = float(
        grid.loc[
            grid["orders_in_store_night"] == 0,
            "fixed_store_cost"
        ].sum()
    )

    if abs(total_fixed - allocated_fixed - zero_order_cost) > 0.01:
        raise ValueError("Fixed-cost reconciliation failed.")

    return orders, refunds, stores, rider, costs, grid, {
        "total_fixed_store_cost": total_fixed,
        "allocated_fixed_store_cost": allocated_fixed,
        "unallocated_fixed_store_cost": zero_order_cost,
        "zero_order_store_nights": int(
            (grid["orders_in_store_night"] == 0).sum()
        )
    }


try:
    (
        operational_orders,
        operational_refunds,
        operational_stores,
        operational_rider,
        operational_costs,
        operational_store_grid,
        operational_store_audit
    ) = load_operational_data()

except Exception as exc:
    st.error(f"Operational data validation failed: {exc}")
    st.stop()



money = lambda x: f"â‚¹{x:,.2f}"
percent = lambda x: f"{x:.2f}%"

st.markdown("""
<div style="
    background: linear-gradient(110deg, #10243A, #176078);
    padding: 27px 32px;
    border-radius: 13px;
    margin-bottom: 20px;
    box-shadow: 0 4px 14px rgba(16,36,58,0.12);
">
    <div style="color:#7FE0D0;font-size:12px;font-weight:700;
                letter-spacing:2px;margin-bottom:8px;">
        BUSINESS INTELLIGENCE PLATFORM
    </div>
    <div style="color:#FFFFFF;font-size:31px;font-weight:750;">
        ZIPPTO INTELLIGENCE
    </div>
    <div style="color:#D5E6EF;font-size:14px;margin-top:7px;">
        Night Owl | Unit Economics | Experiment Evaluation
    </div>
</div>
""", unsafe_allow_html=True)

st.caption(
    "ANALYSIS PERIOD: 28 SEP 2026 - 22 NOV 2026"
    "   |   TIMEZONE: ASIA/KOLKATA"
)
# SIDEBAR
# ============================================================

st.sidebar.title("ðŸŒ™ Navigation")

section = st.sidebar.radio(
    "Select analysis",
    [
        "Executive Overview",
        "Night vs Day",
        "City Performance",
        "Free Delivery Experiment",
        "Statistical Validation",
        "Refund Analysis",
        "Store Economics",
        "Data Quality",
        "Ask Your Data"
    ]
)


# ============================================================

# ============================================================

# ============================================================
# AI SMART ANALYTICS PANEL
# ============================================================

st.sidebar.divider()

st.sidebar.markdown(
    """
    <div style="
        background:linear-gradient(120deg,#087F8C,#164E63);
        padding:16px;
        border-radius:11px;
        margin-bottom:12px;
    ">
        <div style="color:#A7F3E8;font-size:11px;
                    font-weight:700;letter-spacing:1.5px;">
            BUSINESS INTELLIGENCE
        </div>
        <div style="color:white;font-size:20px;
                    font-weight:750;margin-top:5px;">
            Smart Analytics
        </div>
        <div style="color:#D9F2F0;font-size:12px;margin-top:5px;">
        </div>
    </div>
    """,
    unsafe_allow_html=True
)

# Strong input visibility rules.
st.sidebar.markdown(
    """
    <style>
    [data-testid="stSidebar"] input,
    [data-testid="stSidebar"] textarea {
        color: #064E3B !important;
        -webkit-text-fill-color: #064E3B !important;
        caret-color: #087F8C !important;
        background-color: #FFFFFF !important;
        opacity: 1 !important;
    }

    [data-testid="stSidebar"] input::placeholder {
        color: #718096 !important;
        -webkit-text-fill-color: #718096 !important;
        opacity: 1 !important;
    }

    [data-testid="stSidebar"] [data-baseweb="select"] span {
        color: #064E3B !important;
        -webkit-text-fill-color: #064E3B !important;
    }

    [data-testid="stSidebar"] [data-baseweb="tag"] {
        background-color: #DDF3F1 !important;
    }

    [data-testid="stSidebar"] [data-baseweb="tag"] span {
        color: #075D6C !important;
        -webkit-text-fill-color: #075D6C !important;
    }

    [data-baseweb="popover"] [role="option"] {
        color: #064E3B !important;
        background-color: #FFFFFF !important;
    }

/* ============================================================
   ZIPPTO ? HIGH CONTRAST METRICS AND READABLE TEXT
   ============================================================ */

/* Sidebar KPI card: white background with dark readable text */
[data-testid="stSidebar"] [data-testid="stMetric"] {
    background: #FFFFFF !important;
    border: 1px solid #CBD5E1 !important;
    border-left: 4px solid #087F8C !important;
    border-radius: 10px !important;
    padding: 14px !important;
}

/* Sidebar KPI labels */
[data-testid="stSidebar"] [data-testid="stMetricLabel"],
[data-testid="stSidebar"] [data-testid="stMetricLabel"] * {
    color: #26384A !important;
    -webkit-text-fill-color: #26384A !important;
    font-weight: 700 !important;
}

/* Sidebar KPI values */
[data-testid="stSidebar"] [data-testid="stMetricValue"],
[data-testid="stSidebar"] [data-testid="stMetricValue"] * {
    color: #10243A !important;
    -webkit-text-fill-color: #10243A !important;
    font-weight: 800 !important;
}

/* Main dashboard text */
.stApp [data-testid="stMarkdownContainer"] p {
    color: #26384A;
}

/* Main dashboard captions */
.stApp .stCaption,
.stApp [data-testid="stCaptionContainer"] {
    color: #34495E !important;
}

/* Main dashboard metric labels */
.stApp [data-testid="stMetricLabel"],
.stApp [data-testid="stMetricLabel"] * {
    color: #26384A !important;
    -webkit-text-fill-color: #26384A !important;
    font-weight: 700 !important;
}

/* Main dashboard metric values */
.stApp [data-testid="stMetricValue"],
.stApp [data-testid="stMetricValue"] * {
    color: #10243A !important;
    -webkit-text-fill-color: #10243A !important;
    font-weight: 800 !important;
}

</style>
    """,
    unsafe_allow_html=True
)

since_launch_orders = operational_orders.loc[
    operational_orders["since_launch"]
].copy()

min_date = since_launch_orders["created_at"].min().date()
max_date = since_launch_orders["created_at"].max().date()

HOUR_BANDS = {
    "Night (00:00?03:59)": (0, 3),
    "Early Morning (04:00?05:59)": (4, 5),
    "Day (06:00?21:59)": (6, 21),
    "Late Evening (22:00?23:59)": (22, 23),
}

available_cities = sorted(
    since_launch_orders["city"].dropna().unique().tolist()
)

# Indian geographical scope: all states and union territories.
india_regions = [
    "Andhra Pradesh", "Arunachal Pradesh", "Assam", "Bihar",
    "Chhattisgarh", "Goa", "Gujarat", "Haryana",
    "Himachal Pradesh", "Jharkhand", "Karnataka", "Kerala",
    "Madhya Pradesh", "Maharashtra", "Manipur", "Meghalaya",
    "Mizoram", "Nagaland", "Odisha", "Punjab",
    "Rajasthan", "Sikkim", "Tamil Nadu", "Telangana",
    "Tripura", "Uttar Pradesh", "Uttarakhand", "West Bengal",
    "Andaman and Nicobar Islands", "Chandigarh",
    "Dadra and Nagar Haveli and Daman and Diu",
    "Delhi", "Jammu and Kashmir", "Ladakh",
    "Lakshadweep", "Puducherry"
]

city_to_state = {
    "Bengaluru": "Karnataka",
    "Gurugram": "Haryana",
    "Hyderabad": "Telangana",
    "Mumbai": "Maharashtra"
}

# ------------------------------------------------------------
# INITIAL SESSION STATE
# ------------------------------------------------------------

if "smart_hour_bands" not in st.session_state:
    st.session_state["smart_hour_bands"] = list(HOUR_BANDS.keys())

if "smart_week_starts" not in st.session_state:
    st.session_state["smart_week_starts"] = []

if "smart_experiment_groups" not in st.session_state:
    st.session_state["smart_experiment_groups"] = []

if "smart_states_v2" not in st.session_state:
    st.session_state["smart_states_v2"] = []

if "smart_period" not in st.session_state:
    st.session_state["smart_period"] = "All"

if "smart_dates" not in st.session_state:
    st.session_state["smart_dates"] = (min_date, max_date)

_initial_dates = st.session_state["smart_dates"]

if not isinstance(_initial_dates, (tuple, list)):
    _initial_dates = (_initial_dates, _initial_dates)

if len(_initial_dates) == 1:
    _initial_dates = (_initial_dates[0], _initial_dates[0])

if "smart_start_date_v3" not in st.session_state:
    st.session_state["smart_start_date_v3"] = _initial_dates[0]

if "smart_end_date_v3" not in st.session_state:
    st.session_state["smart_end_date_v3"] = _initial_dates[1]

if "smart_date_preset" not in st.session_state:
    st.session_state["smart_date_preset"] = "Since Launch"

# ------------------------------------------------------------
# CALLBACKS
# ------------------------------------------------------------

def update_smart_date_preset():

    preset_value = st.session_state["smart_date_preset"]

    if preset_value == "Since Launch":
        start, end = min_date, max_date

    elif preset_value == "Last 7 Days":
        start = max(min_date, max_date - timedelta(days=6))
        end = max_date

    elif preset_value == "Last 30 Days":
        start = max(min_date, max_date - timedelta(days=29))
        end = max_date

    else:
        return

    st.session_state["smart_start_date_v3"] = start
    st.session_state["smart_end_date_v3"] = end
    st.session_state["smart_dates"] = (start, end)


def mark_custom_date():
    st.session_state["smart_date_preset"] = "Custom"


def reset_smart_filters():

    st.session_state["smart_states_v2"] = []
    st.session_state["smart_hour_bands"] = list(HOUR_BANDS.keys())
    st.session_state["smart_week_starts"] = []
    st.session_state["smart_experiment_groups"] = []
    st.session_state["smart_period"] = "All"
    st.session_state["smart_dates"] = (min_date, max_date)
    st.session_state["smart_start_date_v3"] = min_date
    st.session_state["smart_end_date_v3"] = max_date
    st.session_state["smart_date_preset"] = "Since Launch"
# ------------------------------------------------------------
# ------------------------------------------------------------
# DATE FILTERS
# ------------------------------------------------------------

st.sidebar.divider()
st.sidebar.markdown("#### 1. Analysis period")

st.sidebar.selectbox(
    "Choose date preset",
    [
        "Since Launch",
        "Last 7 Days",
        "Last 30 Days",
        "Custom"
    ],
    key="smart_date_preset",
    on_change=update_smart_date_preset
)

st.sidebar.caption(
    f"Available data: {min_date} to {max_date}"
)




st.sidebar.markdown("**Selected date range**")

# Use styled dropdowns instead of native date inputs.
# This ensures selected dates remain readable in the sidebar.

date_options = [
    min_date + timedelta(days=offset)
    for offset in range((max_date - min_date).days + 1)
]

st.sidebar.selectbox(
    "Start Date",
    options=date_options,
    key="smart_start_date_v3",
    format_func=lambda d: d.strftime("%d %b %Y"),
    on_change=mark_custom_date
)

st.sidebar.selectbox(
    "End Date",
    options=date_options,
    key="smart_end_date_v3",
    format_func=lambda d: d.strftime("%d %b %Y"),
    on_change=mark_custom_date
)

# Keep the existing dashboard date-filter interface synchronized.
st.session_state["smart_dates"] = (
    st.session_state["smart_start_date_v3"],
    st.session_state["smart_end_date_v3"]
)

# SELECTED DATE RANGE - NATIVE STREAMLIT DISPLAY

_visible_start = min(
    st.session_state["smart_start_date_v3"],
    st.session_state["smart_end_date_v3"]
)

_visible_end = max(
    st.session_state["smart_start_date_v3"],
    st.session_state["smart_end_date_v3"]
)

st.sidebar.markdown("**ACTIVE DATE RANGE**")

st.sidebar.info(
    f"{_visible_start.strftime('%d %b %Y')} "
    f"? "
    f"{_visible_end.strftime('%d %b %Y')}"
)


# ------------------------------------------------------------
# GEOGRAPHICAL FILTER
# ------------------------------------------------------------

st.sidebar.divider()
st.sidebar.markdown("#### 2. Geographic scope")

st.sidebar.multiselect(
    "Select Indian states / UTs",
    options=india_regions,
    key="smart_states_v2",
    help="Select one or more Indian states or Union Territories."
)

selected_states = st.session_state["smart_states_v2"]

selected_cities = (
    available_cities.copy()
    if not selected_states
    else [
        city for city in available_cities
        if city_to_state.get(city) in selected_states
    ]
)

st.sidebar.caption(
    f"Available dataset cities: {len(selected_cities)} / {len(available_cities)}"
)

# ------------------------------------------------------------
# PERIOD FILTER
# ------------------------------------------------------------

st.sidebar.divider()
st.sidebar.markdown("#### 3. Order segment")

st.sidebar.selectbox(
    "Select order period",
    ["All", "Night", "Day"],
    key="smart_period"
)

st.sidebar.markdown("**Hour-of-day bands**")

st.sidebar.multiselect(
    "Select hour bands",
    options=list(HOUR_BANDS.keys()),
    key="smart_hour_bands",
    help=(
        "Filter orders using their local India Standard Time hour. "
        "All bands are selected by default."
    )
)


# WEEK FILTER
_week_dates = pd.to_datetime(
    since_launch_orders["created_at"], errors="coerce"
)

# Preserve local IST calendar dates before weekly period conversion.
if getattr(_week_dates.dt, "tz", None) is not None:
    _week_dates = _week_dates.dt.tz_localize(None)

_week_starts = sorted(
    _week_dates.dropna()
    .dt.to_period("W-SUN")
    .dt.start_time
    .dt.date
    .unique()
)

st.sidebar.markdown("**Order week**")

st.sidebar.multiselect(
    "Select weeks",
    options=_week_starts,
    format_func=lambda d: d.strftime("%d %b %Y"),
    key="smart_week_starts",
    help="Leave empty to include every available week."
)

# EXPERIMENT GROUP FILTER
_experiment_assignments = pd.read_csv(
    EXPERIMENT_ASSIGNMENTS_FILE
)

_experiment_group_options = sorted(
    _experiment_assignments["experiment_group"]
    .dropna()
    .unique()
    .tolist()
)

st.sidebar.markdown("**Experiment group**")

st.sidebar.multiselect(
    "Select experiment groups",
    options=_experiment_group_options,
    format_func=lambda x: (
        "Control" if x == "control"
        else "Free delivery" if x == "free_delivery"
        else str(x)
    ),
    key="smart_experiment_groups",
    help="Leave empty to include all assigned experiment groups."
)


# ------------------------------------------------------------
# APPLY FILTERS
# ------------------------------------------------------------

selected_states = st.session_state.get(
    "smart_states_v2",
    []
)

selected_cities = (
    available_cities.copy()
    if not selected_states
    else [
        city for city in available_cities
        if city_to_state.get(city) in selected_states
    ]
)
selected_period = st.session_state["smart_period"]
selected_dates = st.session_state["smart_dates"]

if not isinstance(selected_dates, (tuple, list)):
    selected_dates = (selected_dates, selected_dates)

if len(selected_dates) == 1:
    start_date = end_date = selected_dates[0]

else:
    start_date, end_date = selected_dates[0], selected_dates[1]

if start_date > end_date:
    start_date, end_date = end_date, start_date

date_mask = (
    since_launch_orders["created_at"].dt.date.ge(start_date)
    & since_launch_orders["created_at"].dt.date.le(end_date)
)

city_filtered_orders = since_launch_orders.loc[
    date_mask
    & since_launch_orders["city"].isin(selected_cities)
].copy()

filtered_orders = city_filtered_orders.copy()

if selected_period != "All":
    filtered_orders = filtered_orders.loc[
        filtered_orders["period"] == selected_period
    ].copy()

selected_hour_bands = st.session_state["smart_hour_bands"]

if selected_hour_bands:
    selected_hours = [
        hour
        for band in selected_hour_bands
        for hour in range(
            HOUR_BANDS[band][0],
            HOUR_BANDS[band][1] + 1
        )
    ]

    filtered_orders = filtered_orders.loc[
        pd.to_numeric(
            filtered_orders["hour"],
            errors="coerce"
        ).isin(selected_hours)
    ].copy()
else:
    filtered_orders = filtered_orders.iloc[0:0].copy()


# ------------------------------------------------------------
# WEEK AND EXPERIMENT-GROUP FILTERING
# ------------------------------------------------------------

# A customer has at most one randomised assignment.
# many_to_one validation prevents accidental order multiplication.
filtered_orders = filtered_orders.merge(
    _experiment_assignments[
        ["customer_id", "experiment_group", "assigned_at"]
    ],
    on="customer_id",
    how="left",
    validate="many_to_one"
)

# Week is calculated from the order timestamp in the existing
# Asia/Kolkata operational dataset.
_filtered_dates = pd.to_datetime(
    filtered_orders["created_at"],
    errors="coerce"
)

# Preserve local IST calendar dates before weekly period conversion.
if getattr(_filtered_dates.dt, "tz", None) is not None:
    _filtered_dates = _filtered_dates.dt.tz_localize(None)

filtered_orders["week_start"] = (
    _filtered_dates
    .dt.to_period("W-SUN")
    .dt.start_time
    .dt.date
)

selected_weeks = st.session_state["smart_week_starts"]

if selected_weeks:
    filtered_orders = filtered_orders.loc[
        filtered_orders["week_start"].isin(selected_weeks)
    ].copy()

selected_experiment_groups = st.session_state[
    "smart_experiment_groups"
]

if selected_experiment_groups:
    filtered_orders = filtered_orders.loc[
        filtered_orders["experiment_group"].isin(
            selected_experiment_groups
        )
    ].copy()


# ------------------------------------------------------------
# LIVE FILTER SUMMARY
# ------------------------------------------------------------

st.sidebar.divider()
st.sidebar.markdown("#### Analysis summary")

st.sidebar.metric(
    "Matching orders",
    f"{len(filtered_orders):,}"
)

st.sidebar.caption(
    f"Selected cities: {len(selected_cities)} / {len(available_cities)}"
)

st.sidebar.caption(
    f"Order segment: {selected_period}"
)

st.sidebar.caption(
    "Weeks selected: " +
    (
        str(len(selected_weeks))
        if selected_weeks
        else "All"
    )
)

st.sidebar.caption(
    "Experiment groups: " +
    (
        ", ".join(selected_experiment_groups)
        if selected_experiment_groups
        else "All"
    )
)

st.sidebar.caption(
    f"Selected dates: {start_date} to {end_date}"
)

st.sidebar.markdown("---")

# PRIMARY ACTION ? FILTER DATA
show_filtered_data = st.sidebar.button(
    "FILTER DATA",
    use_container_width=True,
    key="show_filtered_data_button"
)

# SECONDARY ACTION ? ALWAYS LAST BUTTON
st.sidebar.button(
    "RESET FILTERS",
    use_container_width=True,
    key="reset_smart_filters",
    on_click=reset_smart_filters
)

st.sidebar.caption("ZIPPTO INTELLIGENCE | BUSINESS ANALYTICS")
st.sidebar.caption("Source: Validated operational dataset")


# ============================================================
# FILTERED DATA VIEW
# ============================================================

if show_filtered_data:

    st.markdown("---")
    st.header("Filtered Orders Dataset")

    if filtered_orders.empty:

        st.warning("No records match the selected filters.")

    else:

        st.success(
            f"Displaying {len(filtered_orders):,} filtered records."
        )

        st.dataframe(
            filtered_orders,
            width="stretch",
            height=600,
            hide_index=True
        )

        csv_data = filtered_orders.to_csv(
            index=False
        ).encode("utf-8")

        st.download_button(
            label="?? Download Filtered Data (CSV)",
            data=csv_data,
            file_name="zippto_filtered_orders.csv",
            mime="text/csv",
            use_container_width=True
        )




# 1. EXECUTIVE OVERVIEW
# ============================================================

if section == "Executive Overview":

    st.header("Executive Overview")
    st.markdown(
        "### Is midnight-to-4 AM delivery economically sustainable?"
    )

    q6 = answers["Q6_contribution_per_order"]
    totals = answers["Q6_total_contribution"]

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Clean delivered orders",
        f'{answers["Q1_clean_delivered_orders"]:,}'
    )

    c2.metric(
        "Net GMV since launch",
        money(answers["Q2_total_net_GMV"])
    )

    c3.metric(
        "Night order share",
        percent(answers["Q3_night_order_share_percent"])
    )

    c4.metric(
        "Night repeat rate",
        percent(answers["Q8_night_repeat_rate_percent"])
    )

    st.divider()

    st.subheader("Contribution per order")

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Day contribution",
        money(q6["Day_contribution"])
    )

    c2.metric(
        "Night variable contribution",
        money(q6["Night_variable_before_fixed_store_cost"])
    )

    c3.metric(
        "Night fully-loaded contribution",
        money(q6["Night_fully_loaded_after_fixed_store_cost"]),
        delta="After fixed store costs",
        delta_color="inverse"
    )

    st.error(
        "KEY FINDING: Night operations generate positive variable "
        "contribution but become loss-making after fixed store costs. "
        "The fully-loaded night contribution is â‚¹21.52 negative per order."
    )

    st.subheader("Contribution breakdown")

    contribution_df = pd.DataFrame({
        "Period": ["Day", "Night"],
        "Contribution per order": [
            q6["Day_contribution"],
            q6["Night_fully_loaded_after_fixed_store_cost"]
        ]
    })

    fig = px.bar(
        contribution_df,
        x="Period",
        y="Contribution per order",
        color="Period",
        title="Fully-loaded contribution per order"
    )

    fig.add_hline(y=0, line_dash="dash")
    st.plotly_chart(fig, width="stretch")

    st.subheader("Overall financial position")

    c1, c2, c3 = st.columns(3)

    c1.metric(
        "Variable contribution",
        money(totals["variable_contribution_before_fixed_store_cost"])
    )

    c2.metric(
        "Fully-loaded contribution",
        money(totals["fully_loaded_contribution_before_refund_sensitivity"])
    )

    c3.metric(
        "After refund sensitivity",
        money(refund["cohort_method"]["contribution_after_refund_sensitivity"])
    )

    st.caption(
        "Refund-adjusted contribution is a sensitivity estimate, "
        "not audited accounting profit."
    )


# ============================================================
# 2. NIGHT VS DAY
# ============================================================

elif section == "Night vs Day":

    st.header("Night vs Day Performance")
    st.caption(
        f"Filtered period: {start_date} to {end_date} | "
        f"Cities selected: {len(selected_cities)}"
    )

    if filtered_orders.empty:
        st.warning("No orders match the selected filters.")
    else:
        period_rows = []

        for period_name in ["Night", "Day"]:
            subset = filtered_orders.loc[
                filtered_orders["period"] == period_name
            ]

            if subset.empty:
                period_rows.append({
                    "Period": period_name,
                    "Orders": 0,
                    "AOV": float("nan"),
                    "On-time delivery (%)": float("nan"),
                    "Variable contribution": float("nan"),
                    "Fully-loaded contribution": float("nan")
                })
                continue

            on_time = (
                subset["delivered_minutes"]
                <= subset["promised_minutes"]
            ).mean() * 100

            period_rows.append({
                "Period": period_name,
                "Orders": len(subset),
                "AOV": subset["gmv"].mean(),
                "On-time delivery (%)": on_time,
                "Variable contribution": (
                    subset["variable_contribution"].mean()
                ),
                "Fully-loaded contribution": (
                    subset["fully_loaded_contribution"].mean()
                )
            })

        period_df = pd.DataFrame(period_rows)

        c1, c2, c3, c4 = st.columns(4)

        night_row = period_df.loc[
            period_df["Period"] == "Night"
        ].iloc[0]

        day_row = period_df.loc[
            period_df["Period"] == "Day"
        ].iloc[0]

        c1.metric("Filtered orders", f"{len(filtered_orders):,}")
        c2.metric("Night orders", f'{int(night_row["Orders"]):,}')
        c3.metric("Night AOV", money(night_row["AOV"]))
        c4.metric(
            "Night fully-loaded contribution",
            money(night_row["Fully-loaded contribution"])
        )

        st.subheader("Average order value")

        fig = px.bar(
            period_df,
            x="Period",
            y="AOV",
            text_auto=".2f",
            title="Average order value: Night vs Day"
        )
        fig.update_layout(yaxis_title="INR per order")
        st.plotly_chart(fig, width="stretch")

        st.subheader("On-time delivery")

        fig = px.bar(
            period_df,
            x="Period",
            y="On-time delivery (%)",
            text_auto=".2f",
            title="On-time delivery: Night vs Day"
        )
        fig.update_layout(
            yaxis_title="On-time deliveries (%)",
            yaxis_range=[0, 100]
        )
        st.plotly_chart(fig, width="stretch")

        st.subheader("Contribution per order")

        contribution_long = period_df.melt(
            id_vars=["Period"],
            value_vars=[
                "Variable contribution",
                "Fully-loaded contribution"
            ],
            var_name="Contribution measure",
            value_name="INR per order"
        )

        fig = px.bar(
            contribution_long,
            x="Period",
            y="INR per order",
            color="Contribution measure",
            barmode="group",
            title="Variable and fully-loaded contribution"
        )
        fig.add_hline(y=0, line_dash="dash")
        st.plotly_chart(fig, width="stretch")

        st.subheader("Order distribution")

        share_df = period_df.loc[
            period_df["Orders"] > 0,
            ["Period", "Orders"]
        ]

        fig = px.pie(
            share_df,
            names="Period",
            values="Orders",
            title="Filtered order distribution"
        )
        st.plotly_chart(fig, width="stretch")

        st.subheader("Period-level financial and operational metrics")

        display_df = period_df.copy()

        for column in [
            "AOV",
            "Variable contribution",
            "Fully-loaded contribution"
        ]:
            display_df[column] = display_df[column].map(
                lambda x: money(x) if pd.notna(x) else "N/A"
            )

        display_df["On-time delivery (%)"] = (
            display_df["On-time delivery (%)"].map(
                lambda x: percent(x) if pd.notna(x) else "N/A"
            )
        )

        st.dataframe(
            display_df,
            width="stretch",
            hide_index=True
        )

        st.info(
            "Store fixed costs were allocated across the complete "
            "store-night dataset before applying these filters. "
            "Filtering does not redistribute fixed costs."
        )


# 3. CITY PERFORMANCE
# ============================================================

elif section == "City Performance":

    st.header("City Performance")
    st.caption(
        f"Filtered period: {start_date} to {end_date}"
    )

    if filtered_orders.empty:
        st.warning("No orders match the selected filters.")
    else:
        gross_city = (
            filtered_orders.groupby("city")["gmv"]
            .sum()
        )

        refund_dates = (
            operational_refunds["original_created_at"].dt.date
        )

        refund_mask = (
            refund_dates.ge(start_date)
            & refund_dates.le(end_date)
            & operational_refunds["original_city"].isin(
                selected_cities
            )
        )

        filtered_refunds = operational_refunds.loc[
            refund_mask
        ].copy()

        refund_city = (
            filtered_refunds.groupby("original_city")["gmv"]
            .sum()
        )

        city_names = sorted(
            set(gross_city.index) | set(refund_city.index)
        )

        city_rows = []

        for city in city_names:
            city_orders = filtered_orders.loc[
                filtered_orders["city"] == city
            ]

            night_city_orders = city_orders.loc[
                city_orders["period"] == "Night"
            ]

            city_rows.append({
                "City": city,
                "Delivered orders": len(city_orders),
                "Night orders": len(night_city_orders),
                "Gross GMV": float(gross_city.get(city, 0.0)),
                "Refund GMV": float(refund_city.get(city, 0.0)),
                "Net GMV": float(
                    gross_city.get(city, 0.0)
                    + refund_city.get(city, 0.0)
                ),
                "Night fully-loaded contribution/order": (
                    night_city_orders[
                        "fully_loaded_contribution"
                    ].mean()
                    if not night_city_orders.empty
                    else float("nan")
                )
            })

        city_df = pd.DataFrame(city_rows)

        c1, c2, c3 = st.columns(3)

        c1.metric(
            "Delivered orders",
            f'{city_df["Delivered orders"].sum():,}'
        )

        c2.metric(
            "Net GMV",
            money(city_df["Net GMV"].sum())
        )

        c3.metric(
            "Refund GMV",
            money(city_df["Refund GMV"].sum())
        )

        st.subheader("Net GMV by city")

        fig = px.bar(
            city_df.sort_values("Net GMV", ascending=False),
            x="City",
            y="Net GMV",
            text_auto=".3s",
            title="Net GMV by city after linked refunds"
        )
        st.plotly_chart(fig, width="stretch")

        st.subheader("Night fully-loaded contribution by city")

        fig = px.bar(
            city_df.sort_values(
                "Night fully-loaded contribution/order"
            ),
            x="City",
            y="Night fully-loaded contribution/order",
            title="Night contribution per order by city"
        )
        fig.add_hline(y=0, line_dash="dash")
        st.plotly_chart(fig, width="stretch")

        st.subheader("City financial table")

        display_city = city_df.copy()

        for column in [
            "Gross GMV",
            "Refund GMV",
            "Net GMV",
            "Night fully-loaded contribution/order"
        ]:
            display_city[column] = display_city[column].map(
                lambda x: money(x) if pd.notna(x) else "N/A"
            )

        st.dataframe(
            display_city,
            width="stretch",
            hide_index=True
        )

        st.caption(
            "Refunds are attributed to the original order's city "
            "and filtered using the original order date. "
            "Night contribution retains the full-data fixed-cost "
            "allocation made before filtering."
        )


# 4. FREE DELIVERY EXPERIMENT
# ============================================================

elif section == "Free Delivery Experiment":

    st.header("Free Delivery Experiment")

    st.markdown(
        "Comparison of customers assigned to free delivery and control."
    )

    control = groups["control"]
    treatment = groups["free_delivery"]

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Control users", f'{control["assigned_users"]:,}')
    c2.metric("Treatment users", f'{treatment["assigned_users"]:,}')

    c3.metric(
        "Control night orders",
        f'{control["total_night_orders"]:,}'
    )

    c4.metric(
        "Treatment night orders",
        f'{treatment["total_night_orders"]:,}'
    )

    st.subheader("Group comparison")

    metrics = [
        ("Night orders per user", "night_orders_per_assigned_user"),
        ("Night GMV per user", "night_GMV_per_assigned_user"),
        (
            "Variable contribution per user",
            "night_variable_contribution_per_assigned_user"
        ),
        (
            "Fully-loaded contribution per user",
            "night_fully_loaded_contribution_per_assigned_user"
        )
    ]

    experiment_df = pd.DataFrame([
        {
            "Metric": label,
            "Control": control[key],
            "Free delivery": treatment[key]
        }
        for label, key in metrics
    ])

    st.dataframe(
        experiment_df,
        width="stretch",
        hide_index=True
    )

    st.subheader("Experiment outcome comparison")

    metric_config = {
        "Night orders per assigned user": (
            "night_orders_per_assigned_user",
            "Orders per assigned user",
            ".3f"
        ),
        "Night GMV per assigned user": (
            "night_GMV_per_assigned_user",
            "INR per assigned user",
            ".2f"
        ),
        "Night variable contribution per assigned user": (
            "night_variable_contribution_per_assigned_user",
            "INR per assigned user",
            ".2f"
        ),
        "Night fully-loaded contribution per assigned user": (
            "night_fully_loaded_contribution_per_assigned_user",
            "INR per assigned user",
            ".2f"
        )
    }

    selected_metric = st.selectbox(
        "Select experiment outcome",
        list(metric_config.keys())
    )

    metric_key, axis_label, number_format = metric_config[
        selected_metric
    ]

    comparison_df = pd.DataFrame({
        "Experiment group": ["Control", "Free delivery"],
        "Value": [
            control[metric_key],
            treatment[metric_key]
        ]
    })

    fig = px.bar(
        comparison_df,
        x="Experiment group",
        y="Value",
        text_auto=number_format,
        title=selected_metric
    )

    fig.update_layout(
        yaxis_title=axis_label,
        xaxis_title="",
        showlegend=False
    )

    st.plotly_chart(fig, width="stretch")

    st.subheader("Treatment effects")

    for label, key in [
        ("Night orders per assigned user", "night_orders_per_assigned_user"),
        ("Night GMV per assigned user", "night_GMV_per_assigned_user"),
        (
            "Night variable contribution per assigned user",
            "night_variable_contribution_per_assigned_user"
        ),
        (
            "Night fully-loaded contribution per assigned user",
            "night_fully_loaded_contribution_per_assigned_user"
        )
    ]:
        item = comparison[key]
        low, high = item["confidence_interval_95"]

        with st.expander(label):
            st.write(
                f'Treatment minus control: {item["treatment_minus_control"]:.6f}'
            )
            st.write(
                f'95% confidence interval: [{low:.6f}, {high:.6f}]'
            )
            st.write(
                f'Welch p-value: {item["welch_p_value"]:.6g}'
            )

    conversion = comparison["night_conversion"]

    st.subheader("Night conversion")

    st.metric(
        "Conversion difference",
        f'{conversion["difference_percentage_points"]:.4f} percentage points',
        delta=f'p-value: {conversion["two_proportion_z_test_p_value"]:.4f}'
    )

    st.warning(
        "Free delivery increases night orders and GMV per assigned user, "
        "but reduces variable contribution per assigned user by 30.96%. "
        "The conversion difference is not statistically significant. "
        "The experiment does not support unconditional free-delivery rollout."
    )

    if not weekly.empty:
        st.subheader("Weekly experiment trend")

        if "experiment_group" in weekly.columns:
            metric_labels = {
                "Night orders per assigned user": (
                    "night_orders_per_assigned_user",
                    "Orders per assigned user"
                ),
                "Night GMV per assigned user": (
                    "night_GMV_per_assigned_user",
                    "INR per assigned user"
                ),
                "Night variable contribution per assigned user": (
                    "night_variable_contribution_per_assigned_user",
                    "INR per assigned user"
                )
            }

            selected_label = st.selectbox(
                "Select weekly outcome",
                list(metric_labels.keys())
            )

            metric_choice, axis_label = metric_labels[selected_label]

            fig = px.line(
                weekly,
                x="week_start",
                y=metric_choice,
                color="experiment_group",
                markers=True,
                title=f"Weekly trend: {selected_label}"
            )

            fig.update_layout(
                xaxis_title="Week",
                yaxis_title=axis_label,
                legend_title="Experiment group"
            )

            st.plotly_chart(fig, width="stretch")


# ============================================================
# 5. STATISTICAL VALIDATION
# ============================================================

elif section == "Statistical Validation":

    st.header("Statistical Validation")

    st.write("Method:", stats["method"])

    panel = stats["panel"]

    c1, c2, c3 = st.columns(3)

    c1.metric("Assigned customers", f'{panel["assigned_customers"]:,}')
    c2.metric("Weeks", panel["weeks"])
    c3.metric("Panel observations", f'{panel["observations"]:,}')

    st.subheader("Weekly interaction tests")

    interaction = stats["weekly_interaction_tests"]

    interaction_rows = []

    for name, values in interaction.items():
        interaction_rows.append({
            "Outcome": name,
            "Wald statistic": values.get("wald_statistic"),
            "Degrees of freedom": values.get("degrees_of_freedom"),
            "p-value": values.get("p_value")
        })

    st.dataframe(
        pd.DataFrame(interaction_rows),
        width="stretch",
        hide_index=True
    )

    st.subheader("Linear treatment trends")

    trends = stats["linear_treatment_trends"]

    for name, values in trends.items():
        with st.expander(name.replace("_", " ").title()):
            st.json(values)

    st.subheader("Multiple-testing correction")

    st.json(stats["holm_multiple_testing"])

    st.subheader("Interpretation")

    for statement in stats["interpretation"]:
        st.write("â€¢ " + str(statement))

    st.caption(
        "Holm correction applies to the eight specified statistical tests "
        "in the analysis scope, not every exploratory comparison."
    )


# ============================================================
# 6. REFUND ANALYSIS
# ============================================================

elif section == "Refund Analysis":

    st.header("Refund Analysis")

    rates = answers["Q9_refund_rate_percent_gmv_basis"]

    c1, c2, c3 = st.columns(3)

    c1.metric("Night refund rate", percent(rates["Night"]))
    c2.metric("Day refund rate", percent(rates["Day"]))

    c3.metric(
        "Refund records",
        f'{refund["cohort_method"]["refund_count"]:,}'
    )

    st.subheader("Refund rate comparison")

    refund_df = pd.DataFrame({
        "Period": ["Night", "Day"],
        "Refund rate": [rates["Night"], rates["Day"]]
    })

    fig = px.bar(
        refund_df,
        x="Period",
        y="Refund rate",
        title="Refund rate by order period",
        text_auto=".2f"
    )

    fig.update_layout(
        xaxis_title="Order period",
        yaxis_title="Refunded GMV (% of GMV)",
        yaxis_range=[0, max(refund_df["Refund rate"]) * 1.25]
    )

    st.plotly_chart(fig, width="stretch")

    st.subheader("Refund sensitivity")

    cohort = refund["cohort_method"]
    strict = refund["strict_processing_cutoff_method"]
    late = refund["late_processed_refunds"]

    c1, c2 = st.columns(2)

    c1.metric(
        "Contribution before sensitivity",
        money(cohort["contribution_before_refund_sensitivity"])
    )

    c2.metric(
        "Contribution after sensitivity",
        money(cohort["contribution_after_refund_sensitivity"])
    )

    refund_table = pd.DataFrame([
        {
            "Method": "Original-order cohort",
            "Refund count": cohort["refund_count"],
            "Refunded GMV": cohort["refunded_GMV"],
            "Contribution adjustment": cohort["refund_contribution_adjustment"],
            "Contribution after adjustment": cohort["contribution_after_refund_sensitivity"]
        },
        {
            "Method": "Strict processing cutoff",
            "Refund count": strict["refund_count"],
            "Refunded GMV": strict["refunded_GMV"],
            "Contribution adjustment": strict["refund_contribution_adjustment"],
            "Contribution after adjustment": strict["contribution_after_refund_sensitivity"]
        }
    ])

    st.dataframe(
        refund_table,
        width="stretch",
        hide_index=True
    )

    st.write(
        f'Late-processed refunds: {late["refund_count"]:,} records, '
        f'with {money(late["refunded_GMV"])} refunded GMV.'
    )

    st.info(
        "Method assumption: refunded GMV reduces goods gross-margin "
        "revenue at the configured 22% margin. Discount and delivery-fee "
        "reversals are not assumed. This is a sensitivity estimate."
    )

    st.write(
        "Primary methodology:",
        refund["cohort_method"]["description"]
    )


# ============================================================
# 7. STORE ECONOMICS
# ============================================================

elif section == "Store Economics":

    st.header("Store Economics")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric("Night-enabled stores", store["night_enabled_stores"])
    c2.metric("Nights analysed", store["nights_in_period"])
    c3.metric("Store-nights", store["store_nights"])

    c4.metric(
        "Fixed store cost",
        money(store["total_fixed_store_cost"])
    )

    st.subheader("Fixed-cost allocation")

    allocation_df = pd.DataFrame({
        "Category": [
            "Allocated fixed cost",
            "Unallocated fixed cost"
        ],
        "Amount": [
            store["allocated_fixed_store_cost"],
            store["unallocated_fixed_store_cost"]
        ]
    })

    fig = px.bar(
        allocation_df,
        x="Category",
        y="Amount",
        title="Night fixed-cost allocation"
    )

    st.plotly_chart(fig, width="stretch")

    st.subheader("Store-cost audit")

    audit_table = pd.DataFrame({
        "Metric": [
            "Zero-order store-nights",
            "Night orders at non-enabled stores",
            "Fixed-cost reconciliation difference"
        ],
        "Value": [
            store["zero_order_store_nights"],
            store["night_orders_at_non_enabled_stores"],
            store["fixed_cost_reconciliation_difference"]
        ]
    })

    st.dataframe(
        audit_table,
        width="stretch",
        hide_index=True
    )

    if abs(store["fixed_cost_reconciliation_difference"]) < 0.01:
        st.success("Fixed store-cost allocation reconciles successfully.")
    else:
        st.error("Fixed store-cost reconciliation difference detected.")

    st.write(
        "Night variable contribution:",
        money(answers["Q6_total_contribution"]["night_variable_contribution"])
    )

    st.write(
        "Night fully-loaded contribution:",
        money(answers["Q6_total_contribution"]["night_fully_loaded_contribution"])
    )


# ============================================================
# 8. DATA QUALITY
# ============================================================

elif section == "Data Quality":

    st.header("Data Quality and Audit")

    c1, c2, c3, c4 = st.columns(4)

    c1.metric(
        "Clean delivered orders",
        f'{audit["clean_delivered_orders"]:,}'
    )

    c2.metric(
        "Raw order rows",
        f'{audit["raw_order_rows"]:,}'
    )

    c3.metric(
        "Duplicate rows removed",
        f'{audit["total_raw_duplicate_rows"]:,}'
    )

    c4.metric(
        "UTC timestamp rows",
        f'{audit["utc_timestamp_rows"]:,}'
    )

    st.subheader("Data reconciliation")

    quality_items = {
        "Raw order rows": audit["raw_order_rows"],
        "Raw duplicate rows": audit["total_raw_duplicate_rows"],
        "Clean delivered orders": audit["clean_delivered_orders"],
        "Clean refunds": audit["clean_refunds"],
        "UTC timestamp rows": audit["utc_timestamp_rows"],
        "IST naive timestamp rows": audit["ist_naive_timestamp_rows"],
        "Unmatched refunds": audit["unmatched_refunds"],
        "Refund customer mismatches": audit["refund_customer_mismatches"],
        "Cancelled rows excluded": audit["cancelled_rows_excluded"],
        "Test rows removed": audit["test_rows_removed"]
    }

    quality_df = pd.DataFrame(
        list(quality_items.items()),
        columns=["Audit metric", "Value"]
    )

    st.dataframe(
        quality_df,
        width="stretch",
        hide_index=True
    )

    st.subheader("Timestamp source audit")

    st.json(audit["timestamp_type_by_source"])

    st.subheader("Complete data-quality audit")

    with st.expander("View complete audit JSON"):
        st.json(audit)


# ============================================================
# 9. ASK YOUR DATA
# ============================================================

elif section == "Ask Your Data":

    st.header("Ask Your Data")

    st.markdown(
        "Ask business questions about Zippto's validated analysis "
        "and receive answers supported by project evidence."
    )

    st.info(
        "This is an evidence-grounded, deterministic analytics assistant. "
        "It uses validated project reports rather than a live LLM. "
        "Answers cover the full project analysis period and do not "
        "automatically change with the dashboard filters."
    )

    assistant_sources = load_sources()

    if "ask_data_messages" not in st.session_state:
        st.session_state["ask_data_messages"] = []

    st.subheader("Suggested questions")

    suggestions = [
        "Is night delivery profitable?",
        "Which city has the worst night contribution?",
        "Did free delivery improve performance?",
        "What is the four week forecast?",
    ]

    suggestion_columns = st.columns(2)
    selected_question = None

    for index, suggestion in enumerate(suggestions):
        if suggestion_columns[index % 2].button(
            suggestion,
            key=f"ask_data_suggestion_{index}",
            use_container_width=True
        ):
            selected_question = suggestion

    st.divider()

    # Process a submitted question or a suggested question.
    typed_question = st.chat_input(
        "Ask a question about Zippto's business data..."
    )

    current_question = typed_question or selected_question

    if current_question:
        previous_user_question = next(
            (
                message.get("content")
                for message in reversed(st.session_state["ask_data_messages"])
                if message.get("role") == "user"
            ),
            None
        )

        resolved_question = resolve_follow_up_question(
            current_question,
            previous_user_question
        )

        response = answer_question(
            resolved_question,
            assistant_sources
        )

        st.session_state["ask_data_messages"].append({
            "role": "user",
            "content": current_question
        })

        st.session_state["ask_data_messages"].append({
            "role": "assistant",
            "content": response["answer"],
            "evidence": response["evidence"],
            "source": response["source"],
            "supported": response["supported"]
        })

    # Render persistent conversation history.
    for message in st.session_state["ask_data_messages"]:

        with st.chat_message(message["role"]):

            st.markdown(message["content"])

            if message["role"] == "assistant":

                if not message.get("supported", True):
                    st.warning(
                        "This question is outside the currently "
                        "supported analysis topics."
                    )

                evidence = message.get("evidence", [])

                if evidence:
                    with st.expander("View supporting evidence"):
                        for item in evidence:
                            st.markdown(f"- {item}")

                source = message.get("source")

                if source:
                    st.caption(f"Source: {source}")


# ============================================================
# FOOTER
# ============================================================

st.divider()

st.caption(
    "Zippto Intelligence | Night Owl Business Analysis | "
    "Metrics loaded from validated analysis outputs."
)

