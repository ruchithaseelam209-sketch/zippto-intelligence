from pathlib import Path
import json

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st


# ============================================================
# CONFIGURATION
# ============================================================

ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "reports"
PROCESSED = ROOT / "data" / "processed"

RESULTS_FILE = REPORTS / "business_results.json"
AUDIT_FILE = PROCESSED / "data_quality_audit.json"

st.set_page_config(
    page_title="Zippto Intelligence",
    page_icon="🌙",
    layout="wide",
    initial_sidebar_state="expanded"
)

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
    max-width: 1500px;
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
    color: #60758B !important;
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
    max-width: 1500px;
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
    color: #62778C !important;
    font-size: 0.85rem !important;
    font-weight: 650 !important;
}

[data-testid="stMetricValue"] {
    color: #142D4E !important;
    font-size: 1.65rem !important;
    font-weight: 750 !important;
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
    color: #17324D;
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
    color: #65798D;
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

money = lambda x: f"₹{x:,.2f}"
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

st.sidebar.title("🌙 Navigation")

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
        "Data Quality"
    ]
)

st.sidebar.divider()
st.sidebar.caption("Zippto Intelligence | Analytical Dashboard")
st.sidebar.caption("Source: Validated project analysis")


# ============================================================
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
        "The fully-loaded night contribution is ₹21.52 negative per order."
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
    st.plotly_chart(fig, use_container_width=True)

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

    q4 = answers["Q4_AOV"]
    q5 = answers["Q5_on_time_percent"]
    q6 = answers["Q6_contribution_per_order"]

    # Separate charts prevent mixing percentages and INR values.

    st.subheader("Average order value")

    aov_df = pd.DataFrame({
        "Period": ["Night", "Day"],
        "AOV (INR)": [q4["Night"], q4["Day"]]
    })

    fig = px.bar(
        aov_df,
        x="Period",
        y="AOV (INR)",
        text_auto=".2f",
        title="Average order value: Night vs Day"
    )
    fig.update_layout(yaxis_title="INR per order")
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("On-time delivery")

    on_time_df = pd.DataFrame({
        "Period": ["Night", "Day"],
        "On-time delivery (%)": [q5["Night"], q5["Day"]]
    })

    fig = px.bar(
        on_time_df,
        x="Period",
        y="On-time delivery (%)",
        text_auto=".2f",
        title="On-time delivery: Night vs Day"
    )
    fig.update_layout(
        yaxis_title="On-time deliveries (%)",
        yaxis_range=[0, 100]
    )
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Contribution per order")

    contribution_df = pd.DataFrame({
        "Period": ["Night", "Day"],
        "Contribution (INR/order)": [
            q6["Night_fully_loaded_after_fixed_store_cost"],
            q6["Day_contribution"]
        ]
    })

    fig = px.bar(
        contribution_df,
        x="Period",
        y="Contribution (INR/order)",
        text_auto=".2f",
        title="Contribution per order: Night vs Day"
    )
    fig.update_layout(
        yaxis_title="INR per order",
        xaxis_title=""
    )
    st.plotly_chart(fig, use_container_width=True)

    st.caption(
        "Night contribution is fully loaded after allocating fixed store "
        "costs. Day contribution is the reported day contribution measure."
    )

    order_share = answers["Q3_night_order_share_percent"]

    share_df = pd.DataFrame({
        "Period": ["Night", "Day"],
        "Order share": [order_share, 100 - order_share]
    })

    fig = px.pie(
        share_df,
        names="Period",
        values="Order share",
        title="Order distribution"
    )
    st.plotly_chart(fig, use_container_width=True)

    st.subheader("Operational interpretation")

    st.write(
        f"Night AOV is {money(q4['Night'])}, compared with "
        f"{money(q4['Day'])} during the day."
    )

    st.write(
        f"Night on-time delivery is {percent(q5['Night'])}, "
        f"compared with {percent(q5['Day'])} during the day."
    )

    st.write(
        "Despite better on-time delivery, night operations have "
        "substantially weaker fully-loaded contribution per order."
    )


# ============================================================
# 3. CITY PERFORMANCE
# ============================================================

elif section == "City Performance":

    st.header("City Performance")

    city_gmv = answers["Q2_net_GMV_by_city_since_launch"]
    city_contribution = (
        answers["Q7_city_night_fully_loaded_contribution_per_order"]
    )

    city_df = pd.DataFrame({
        "City": list(city_gmv.keys()),
        "Net GMV": list(city_gmv.values())
    })

    contribution_df = pd.DataFrame({
        "City": list(city_contribution.keys()),
        "Night contribution per order": list(
            city_contribution.values()
        )
    })

    c1, c2 = st.columns(2)

    with c1:
        fig = px.bar(
            city_df.sort_values("Net GMV", ascending=False),
            x="City",
            y="Net GMV",
            title="Net GMV by city",
            text_auto=".3s"
        )
        st.plotly_chart(fig, use_container_width=True)

    with c2:
        fig = px.bar(
            contribution_df.sort_values(
                "Night contribution per order"
            ),
            x="City",
            y="Night contribution per order",
            title="Night fully-loaded contribution per order"
        )
        fig.add_hline(y=0, line_dash="dash")
        st.plotly_chart(fig, use_container_width=True)

    st.subheader("City financial table")

    city_table = city_df.merge(
        contribution_df,
        on="City"
    )

    city_table["Net GMV"] = city_table["Net GMV"].map(money)
    city_table["Night contribution per order"] = (
        city_table["Night contribution per order"].map(money)
    )

    st.dataframe(
        city_table,
        use_container_width=True,
        hide_index=True
    )

    st.warning(
        "All four cities have negative fully-loaded night contribution "
        "per order. Hyderabad and Gurugram have the largest negative "
        "values in this analysis."
    )


# ============================================================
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
        use_container_width=True,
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

    st.plotly_chart(fig, use_container_width=True)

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

            st.plotly_chart(fig, use_container_width=True)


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
        use_container_width=True,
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
        st.write("• " + str(statement))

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

    st.plotly_chart(fig, use_container_width=True)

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
        use_container_width=True,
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

    st.plotly_chart(fig, use_container_width=True)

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
        use_container_width=True,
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
        use_container_width=True,
        hide_index=True
    )

    st.subheader("Timestamp source audit")

    st.json(audit["timestamp_type_by_source"])

    st.subheader("Complete data-quality audit")

    with st.expander("View complete audit JSON"):
        st.json(audit)


# ============================================================
# FOOTER
# ============================================================

st.divider()

st.caption(
    "Zippto Intelligence | Night Owl Business Analysis | "
    "Metrics loaded from validated analysis outputs."
)
