"""
Zippto Night Owl — Corrected Business and Experiment Analysis

Run from project root:
    python src/analyze_business.py

Outputs:
    reports/business_results.json
    reports/business_answers.md

Methodological safeguards:
- Night is 00:00–03:59 IST.
- Business contribution includes allocated fixed store costs.
- Experiment's primary incremental outcome excludes shared fixed store costs.
- Fully-loaded contribution is reported separately.
- Assigned users with zero night orders remain in the experiment.
- Conversion uses a two-proportion z-test.
- Continuous outcomes use Welch's independent two-sample t-test.
"""

from __future__ import annotations

import json
import math
from pathlib import Path

import numpy as np
import pandas as pd
from scipy import stats
import statsmodels.api as sm
from statsmodels.stats.multitest import multipletests


BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
PROCESSED_DIR = DATA_DIR / "processed"
REPORTS_DIR = BASE_DIR / "reports"

LAUNCH_DATE = pd.Timestamp(
    "2026-09-28 00:00:00",
    tz="Asia/Kolkata"
)

TIMEZONE = "Asia/Kolkata"

NIGHT_START_HOUR = 0
NIGHT_END_HOUR = 4

VALID_GROUPS = {"control", "free_delivery"}

REPORTS_DIR.mkdir(parents=True, exist_ok=True)


# ---------------------------------------------------------------------
# Helpers and validation
# ---------------------------------------------------------------------

def require_columns(df, columns, label):

    missing = sorted(set(columns) - set(df.columns))

    if missing:
        raise ValueError(
            f"{label} missing required columns: {missing}"
        )


def parse_ist(values):
    """
    Parse timestamps containing explicit timezone offsets.

    The cleaned project timestamps are expected to contain
    offsets such as +05:30 or UTC markers.

    Naive timestamps are interpreted as UTC by utc=True.
    They must not be used as naive IST timestamps.
    """

    parsed = pd.to_datetime(
        values,
        errors="coerce",
        utc=True
    )

    return parsed.dt.tz_convert(TIMEZONE)


def json_safe(value):

    if isinstance(value, dict):

        return {
            str(k): json_safe(v)
            for k, v in value.items()
        }

    if isinstance(value, (list, tuple, np.ndarray)):

        return [
            json_safe(v)
            for v in value
        ]

    if isinstance(value, np.integer):
        return int(value)

    if isinstance(value, np.bool_):
        return bool(value)

    if isinstance(value, (np.floating, float)):

        x = float(value)

        return x if math.isfinite(x) else None

    if value is None or value is pd.NA or value is pd.NaT:
        return None

    if isinstance(value, pd.Timestamp):
        return value.isoformat()

    return value


def safe_mean_lift(treatment, control):

    if (
        control is None
        or not np.isfinite(control)
        or control <= 0
    ):
        return None

    return (treatment / control - 1.0) * 100.0


def welch_test(a, b):

    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)

    a = a[np.isfinite(a)]
    b = b[np.isfinite(b)]

    if len(a) < 2 or len(b) < 2:
        return None

    result = stats.ttest_ind(
        a,
        b,
        equal_var=False,
        nan_policy="omit"
    )

    p = float(result.pvalue)

    return p if math.isfinite(p) else None


def welch_ci(a, b, confidence=0.95):

    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)

    a = a[np.isfinite(a)]
    b = b[np.isfinite(b)]

    if len(a) < 2 or len(b) < 2:
        return None

    difference = float(a.mean() - b.mean())

    va = a.var(ddof=1)
    vb = b.var(ddof=1)

    ca = va / len(a)
    cb = vb / len(b)

    se = math.sqrt(ca + cb)

    if se == 0:
        return [difference, difference]

    denom = (
        ca**2 / (len(a) - 1)
        + cb**2 / (len(b) - 1)
    )

    if denom == 0:
        return [difference, difference]

    df = (ca + cb)**2 / denom

    critical = stats.t.ppf(
        (1 + confidence) / 2,
        df
    )

    return [
        float(difference - critical * se),
        float(difference + critical * se)
    ]


def two_prop_test(success_t, n_t, success_c, n_c):
    """
    Two-sided pooled two-proportion z-test.
    """

    if min(n_t, n_c) <= 0:
        return None

    p_pool = (
        success_t + success_c
    ) / (n_t + n_c)

    se = math.sqrt(
        p_pool
        * (1 - p_pool)
        * (1 / n_t + 1 / n_c)
    )

    if se == 0:

        return (
            1.0
            if success_t / n_t == success_c / n_c
            else 0.0
        )

    z = (
        (success_t / n_t)
        - (success_c / n_c)
    ) / se

    return float(
        2 * stats.norm.sf(abs(z))
    )


def wilson_interval(successes, n, confidence=0.95):

    if n <= 0:
        return None

    z = stats.norm.ppf(
        (1 + confidence) / 2
    )

    p = successes / n

    denom = 1 + z * z / n

    center = (
        p + z * z / (2 * n)
    ) / denom

    half = (
        z
        * math.sqrt(
            p * (1 - p) / n
            + z * z / (4 * n * n)
        )
        / denom
    )

    return [
        float(max(0, center - half)),
        float(min(1, center + half))
    ]


def two_prop_difference_ci(
    success_t,
    n_t,
    success_c,
    n_c
):
    """
    Conservative unpooled Wilson-score interval
    for treatment conversion minus control conversion.
    """

    treatment_interval = wilson_interval(
        success_t,
        n_t
    )

    control_interval = wilson_interval(
        success_c,
        n_c
    )

    if (
        treatment_interval is None
        or control_interval is None
    ):
        return None

    return [
        float(
            treatment_interval[0]
            - control_interval[1]
        ),
        float(
            treatment_interval[1]
            - control_interval[0]
        )
    ]


def p_display(p):

    if p is None:
        return None

    if p == 0:
        return "< machine precision"

    return float(p)


def pct(numerator, denominator):

    if denominator:
        return float(
            100 * numerator / denominator
        )

    return None


def metric(value, digits=2):

    if value is None or not np.isfinite(value):
        return None

    return round(float(value), digits)


# ---------------------------------------------------------------------
# Load and validate inputs
# ---------------------------------------------------------------------

def load_inputs():

    files = {

        "orders":
            PROCESSED_DIR / "orders_clean.csv",

        "refunds":
            PROCESSED_DIR / "refunds_clean.csv",

        "stores":
            PROCESSED_DIR / "stores_clean.csv",

        "audit":
            PROCESSED_DIR / "data_quality_audit.json",

        "assignments":
            DATA_DIR / "experiment_assignment.csv",

        "rider":
            DATA_DIR / "cost_rider_by_hour.csv",

        "costs":
            DATA_DIR / "cost_sheet.json"
    }

    missing = [
        str(path)
        for path in files.values()
        if not path.exists()
    ]

    if missing:

        raise FileNotFoundError(
            "Missing inputs. Run the cleaning pipeline first: "
            + ", ".join(missing)
        )

    orders = pd.read_csv(files["orders"])

    refunds = pd.read_csv(files["refunds"])

    stores = pd.read_csv(files["stores"])

    assignments = pd.read_csv(files["assignments"])

    rider = pd.read_csv(files["rider"])

    audit = json.loads(
        files["audit"].read_text(
            encoding="utf-8"
        )
    )

    costs = json.loads(
        files["costs"].read_text(
            encoding="utf-8"
        )
    )

    require_columns(
        orders,
        [
            "order_id",
            "customer_id",
            "store_id",
            "city",
            "created_at",
            "gmv",
            "discount",
            "delivery_fee",
            "promised_minutes",
            "delivered_minutes"
        ],
        "orders_clean.csv"
    )

    require_columns(
        refunds,
        [
            "gmv",
            "original_order_id",
            "original_city",
            "original_created_at"
        ],
        "refunds_clean.csv"
    )

    require_columns(
        stores,
        [
            "store_id",
            "city",
            "night_enabled"
        ],
        "stores_clean.csv"
    )

    require_columns(
        assignments,
        [
            "customer_id",
            "experiment_group"
        ],
        "experiment_assignment.csv"
    )

    require_columns(
        rider,
        [
            "hour",
            "rider_cost_per_order"
        ],
        "cost_rider_by_hour.csv"
    )

    # Normalize identifier types before joins.

    for frame, column in [

        (orders, "customer_id"),

        (assignments, "customer_id"),

        (orders, "store_id"),

        (stores, "store_id"),

        (orders, "order_id")

    ]:

        frame[column] = (
            frame[column]
            .astype("string")
            .str.strip()
        )

    orders["created_at"] = parse_ist(
        orders["created_at"]
    )

    refunds["original_created_at"] = parse_ist(
        refunds["original_created_at"]
    )

    if orders["created_at"].isna().any():

        raise ValueError(
            "Invalid timestamps found in cleaned orders."
        )

    if refunds["original_created_at"].isna().any():

        raise ValueError(
            "Invalid original timestamps found in cleaned refunds."
        )

    if (
        orders["order_id"].isna().any()
        or orders["order_id"].duplicated().any()
    ):

        raise ValueError(
            "Clean delivered order IDs must be non-null and unique."
        )

    if (
        assignments["customer_id"].isna().any()
        or assignments["customer_id"].duplicated().any()
    ):

        raise ValueError(
            "Experiment assignments must have unique, "
            "non-null customer IDs."
        )

    numeric_order_cols = [

        "gmv",

        "discount",

        "delivery_fee",

        "promised_minutes",

        "delivered_minutes"

    ]

    for col in numeric_order_cols:

        orders[col] = pd.to_numeric(
            orders[col],
            errors="coerce"
        )

    refunds["gmv"] = pd.to_numeric(
        refunds["gmv"],
        errors="coerce"
    )

    rider["hour"] = pd.to_numeric(
        rider["hour"],
        errors="coerce"
    )

    rider["rider_cost_per_order"] = pd.to_numeric(
        rider["rider_cost_per_order"],
        errors="coerce"
    )

    if orders[numeric_order_cols].isna().any().any():

        raise ValueError(
            "Missing/non-numeric order financial "
            "or delivery values."
        )

    if refunds["gmv"].isna().any():

        raise ValueError(
            "Missing/non-numeric refund GMV."
        )

    if (
        orders[
            ["gmv", "discount", "delivery_fee"]
        ] < 0
    ).any().any():

        raise ValueError(
            "Negative order GMV, discount, "
            "or delivery fee detected."
        )

    if (
        orders["discount"] > orders["gmv"]
    ).any():

        raise ValueError(
            "Discount exceeds GMV in at least one order."
        )

    if (
        orders[
            ["promised_minutes", "delivered_minutes"]
        ] < 0
    ).any().any():

        raise ValueError(
            "Negative delivery-time values detected."
        )

    if (
        rider["hour"].isna().any()
        or rider["rider_cost_per_order"].isna().any()
    ):

        raise ValueError(
            "Invalid rider-cost rows."
        )

    if rider["hour"].duplicated().any():

        raise ValueError(
            "Rider cost table has duplicate hour values."
        )

    if set(rider["hour"].astype(int)) != set(range(24)):

        raise ValueError(
            "Rider cost table must contain exactly "
            "hours 0 through 23."
        )

    if (
        rider["rider_cost_per_order"] < 0
    ).any():

        raise ValueError(
            "Rider costs cannot be negative."
        )

    rider["hour"] = rider["hour"].astype(int)

    for key in [

        "gross_margin_on_goods",

        "packaging_cost_per_order",

        "night_store_cost_per_store_per_night_inr"

    ]:

        if key not in costs:

            raise ValueError(
                f"cost_sheet.json missing '{key}'."
            )

        costs[key] = float(costs[key])

    if not (
        0 <= costs["gross_margin_on_goods"] <= 1
    ):

        raise ValueError(
            "gross_margin_on_goods must be between 0 and 1."
        )

    if (
        costs["packaging_cost_per_order"] < 0
        or costs[
            "night_store_cost_per_store_per_night_inr"
        ] < 0
    ):

        raise ValueError(
            "Packaging and fixed store costs cannot be negative."
        )

    stores["night_enabled"] = (

        stores["night_enabled"]
        .astype(str)
        .str.strip()
        .str.lower()
        .isin(["true", "1", "yes"])

    )

    if (
        stores["store_id"].isna().any()
        or stores["store_id"].duplicated().any()
    ):

        raise ValueError(
            "Store IDs must be non-null and unique."
        )

    unknown_stores = (
        set(orders["store_id"])
        - set(stores["store_id"])
    )

    if unknown_stores:

        raise ValueError(
            "Orders reference unknown stores: "
            f"{list(unknown_stores)[:10]}"
        )

    assignments["experiment_group"] = (

        assignments["experiment_group"]
        .astype(str)
        .str.strip()
        .str.lower()

    )

    unexpected = (
        set(assignments["experiment_group"])
        - VALID_GROUPS
    )

    if unexpected:

        raise ValueError(
            f"Unexpected experiment groups: {unexpected}"
        )

    if (
        set(assignments["experiment_group"])
        != VALID_GROUPS
    ):

        raise ValueError(
            "Both control and free_delivery groups "
            "must be present."
        )

    orders["hour"] = orders["created_at"].dt.hour

    orders["date"] = orders["created_at"].dt.date

    orders["period"] = np.where(

        orders["hour"].between(
            NIGHT_START_HOUR,
            NIGHT_END_HOUR - 1
        ),

        "Night",

        "Day"

    )

    orders["since_launch"] = (
        orders["created_at"] >= LAUNCH_DATE
    )

    return (
        orders,
        refunds,
        stores,
        assignments,
        rider,
        costs,
        audit
    )
# ---------------------------------------------------------------------
# Unit economics: variable contribution and fully-loaded contribution
# ---------------------------------------------------------------------

def calculate_unit_economics(orders, stores, rider, costs):

    orders = orders.copy()

    rider_map = rider.set_index("hour")["rider_cost_per_order"]

    orders["rider_cost"] = orders["hour"].map(rider_map)

    if orders["rider_cost"].isna().any():

        raise ValueError(
            "Rider cost does not cover every order hour."
        )

    # Revenue after discounts, before refund sensitivity.

    orders["net_revenue_before_refunds"] = (
        costs["gross_margin_on_goods"]
        * (orders["gmv"] - orders["discount"])
        + orders["delivery_fee"]
    )

    # Variable contribution excludes fixed store costs.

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

    if night_stores.empty:

        raise ValueError(
            "No night-enabled stores are configured."
        )

    if night.empty:

        raise ValueError(
            "No since-launch night orders exist; "
            "cannot build analysis grid."
        )

    last_night = night["created_at"].max().normalize()

    calendar = pd.date_range(
        LAUNCH_DATE.normalize(),
        last_night,
        freq="D",
        tz=TIMEZONE
    )

    # Build a complete store-night grid.
    # This ensures zero-order store-nights are not ignored.

    grid = (
        night_stores.assign(_k=1)
        .merge(
            pd.DataFrame({
                "night_date": calendar,
                "_k": 1
            }),
            on="_k"
        )
        .drop(columns="_k")
    )

    night["night_date"] = (
        night["created_at"].dt.normalize()
    )

    counts = (
        night.groupby(
            ["store_id", "night_date"]
        )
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
        grid["orders_in_store_night"]
        .fillna(0)
        .astype(int)
    )

    grid["fixed_store_cost"] = (
        costs["night_store_cost_per_store_per_night_inr"]
    )

    # Verify that every night order belongs to a night-enabled store.

    enabled_ids = set(night_stores["store_id"])

    non_enabled_night = night.loc[
        ~night["store_id"].isin(enabled_ids)
    ]

    if len(non_enabled_night):

        raise ValueError(
            f"{len(non_enabled_night)} night orders belong "
            "to stores not marked night-enabled. "
            "Resolve or justify these records before analysis."
        )

    # Allocate each store-night's fixed cost across its orders.

    night = night.merge(
        grid[
            [
                "store_id",
                "night_date",
                "orders_in_store_night"
            ]
        ],
        on=["store_id", "night_date"],
        how="left",
        validate="many_to_one"
    )

    night["allocated_store_cost"] = np.where(

        night["orders_in_store_night"] > 0,

        costs["night_store_cost_per_store_per_night_inr"]
        / night["orders_in_store_night"],

        0.0

    )

    allocation = (
        night.set_index("order_id")["allocated_store_cost"]
    )

    orders["allocated_store_cost"] = (
        orders["order_id"]
        .map(allocation)
        .fillna(0.0)
    )

    orders["fully_loaded_contribution"] = (
        orders["variable_contribution"]
        - orders["allocated_store_cost"]
    )

    # Zero-order store-night costs must still be counted.

    zero_order_cost = float(
        grid.loc[
            grid["orders_in_store_night"] == 0,
            "fixed_store_cost"
        ].sum()
    )

    total_fixed_cost = float(
        grid["fixed_store_cost"].sum()
    )

    allocated_fixed_cost = float(
        grid.loc[
            grid["orders_in_store_night"] > 0,
            "fixed_store_cost"
        ].sum()
    )

    store_audit = {

        "night_enabled_stores": int(len(night_stores)),

        "nights_in_period": int(len(calendar)),

        "store_nights": int(len(grid)),

        "zero_order_store_nights": int(
            (grid["orders_in_store_night"] == 0).sum()
        ),

        "total_fixed_store_cost": total_fixed_cost,

        "allocated_fixed_store_cost": allocated_fixed_cost,

        "unallocated_fixed_store_cost": zero_order_cost,

        "night_orders_at_non_enabled_stores": int(
            len(non_enabled_night)
        ),

        "fixed_cost_reconciliation_difference": (
            total_fixed_cost
            - allocated_fixed_cost
            - zero_order_cost
        )

    }

    if not math.isclose(
        total_fixed_cost,
        allocated_fixed_cost + zero_order_cost,
        abs_tol=0.01
    ):

        raise AssertionError(
            "Fixed store-cost allocation does not reconcile."
        )

    return orders, grid, store_audit


# ---------------------------------------------------------------------
# Business questions
# ---------------------------------------------------------------------

def calculate_business_answers(
    orders,
    refunds,
    audit,
    store_audit,
    costs
):

    since = orders.loc[
        orders["since_launch"]
    ].copy()

    night = since.loc[
        since["period"] == "Night"
    ].copy()

    day = since.loc[
        since["period"] == "Day"
    ].copy()

    refund_since = refunds.loc[
        refunds["original_created_at"] >= LAUNCH_DATE
    ].copy()

    # Net GMV by city.

    gross_city = (
        since.groupby("city")["gmv"].sum()
    )

    refund_city = (
        refund_since.groupby("original_city")["gmv"].sum()
    )

    city_names = sorted(
        set(gross_city.index)
        | set(refund_city.index)
    )

    net_city = {

        city: round(
            float(
                gross_city.get(city, 0.0)
                + refund_city.get(city, 0.0)
            ),
            2
        )

        for city in city_names

    }

    net_city = dict(
        sorted(
            net_city.items(),
            key=lambda x: x[1],
            reverse=True
        )
    )

    # Attribute refunds to the original order's time period.

    refund_since["hour"] = (
        refund_since["original_created_at"].dt.hour
    )

    refund_since["period"] = np.where(
        refund_since["hour"].between(0, 3),
        "Night",
        "Day"
    )

    gross_period = (
        since.groupby("period")["gmv"].sum()
    )

    refund_period = (
        refund_since.groupby("period")["gmv"].sum()
    )

    # Total contribution.

    total_variable_contribution = float(
        since["variable_contribution"].sum()
    )

    total_fully_loaded_order_contribution = float(
        since["fully_loaded_contribution"].sum()
    )

    total_fully_loaded_contribution = (
        total_fully_loaded_order_contribution
        - store_audit["unallocated_fixed_store_cost"]
    )

    night_fixed_cost = float(
        store_audit["total_fixed_store_cost"]
    )

    night_variable_total = float(
        night["variable_contribution"].sum()
    )

    night_fully_loaded_total = (
        night_variable_total - night_fixed_cost
    )

    day_fully_loaded_total = float(
        day["fully_loaded_contribution"].sum()
    )

    # City-level night contribution per order.

    city_night = (
        night.groupby("city")["fully_loaded_contribution"]
        .mean()
        .sort_values()
    )

    # Night repeat customers.

    per_customer = (
        night.groupby("customer_id").size()
    )

    repeat_customers = int(
        (per_customer >= 2).sum()
    )

    night_customers = int(
        len(per_customer)
    )

    return {

        "Q1_clean_delivered_orders": int(len(orders)),

        "Q2_net_GMV_by_city_since_launch": net_city,

        "Q2_total_net_GMV": round(
            sum(net_city.values()),
            2
        ),

        "Q3_night_order_share_percent": metric(
            pct(len(night), len(since))
        ),

        "Q4_AOV": {

            "Night": metric(
                night["gmv"].mean()
            ),

            "Day": metric(
                day["gmv"].mean()
            )

        },

        "Q5_on_time_percent": {

            "Night": metric(
                100 * (
                    night["delivered_minutes"]
                    <= night["promised_minutes"]
                ).mean()
            ),

            "Day": metric(
                100 * (
                    day["delivered_minutes"]
                    <= day["promised_minutes"]
                ).mean()
            )

        },

        "Q6_contribution_per_order": {

            "Night_variable_before_fixed_store_cost": metric(
                night["variable_contribution"].mean()
            ),

            "Night_fully_loaded_after_fixed_store_cost": metric(
                night_fully_loaded_total / len(night)
                if len(night)
                else None
            ),

            "Day_contribution": metric(
                day["fully_loaded_contribution"].mean()
            )

        },

        "Q6_total_contribution": {

            "variable_contribution_before_fixed_store_cost": round(
                total_variable_contribution,
                2
            ),

            "fully_loaded_contribution_before_refund_sensitivity": round(
                total_fully_loaded_contribution,
                2
            ),

            "night_variable_contribution": round(
                night_variable_total,
                2
            ),

            "night_fully_loaded_contribution": round(
                night_fully_loaded_total,
                2
            ),

            "day_fully_loaded_contribution": round(
                day_fully_loaded_total,
                2
            )

        },

        "Q6_store_cost_audit": store_audit,

        "Q7_city_night_fully_loaded_contribution_per_order": {

            str(city): round(float(value), 2)

            for city, value in city_night.items()

        },

        "Q8_night_repeat_rate_percent": metric(
            pct(repeat_customers, night_customers)
        ),

        "Q8_night_customers": night_customers,

        "Q8_repeat_night_customers": repeat_customers,

        "Q9_refund_rate_percent_gmv_basis": {

            period: metric(
                pct(
                    abs(float(refund_period.get(period, 0.0))),
                    float(gross_period.get(period, 0.0))
                )
            )

            for period in ["Night", "Day"]

        },

        "Q9_refund_rows_since_launch": int(
            len(refund_since)
        ),

        "Q9_refunded_GMV_since_launch": round(
            float(refund_since["gmv"].sum()),
            2
        ),

        "Q10_duplicate_rows_removed": int(
            audit["total_raw_duplicate_rows"]
        ),

        "Q11_UTC_timestamp_rows": int(
            audit["utc_timestamp_rows"]
        )

    }
# ---------------------------------------------------------------------
# Experiment analysis
# ---------------------------------------------------------------------

def calculate_experiment_analysis(
    orders,
    assignments,
    costs
):
    """
    Intent-to-treat experiment analysis.

    Experimental unit:
        Assigned customer.

    Important:
        Customers with zero night orders remain in the analysis.

    Primary outcome:
        Night variable contribution per assigned user.

    Secondary outcomes:
        Night order frequency.
        Night conversion.
        Night GMV per assigned user.
        Fully-loaded contribution per assigned user.

    Statistical methods:
        Welch's independent two-sample t-test for continuous metrics.
        Two-proportion z-test for conversion.
    """

    assignments = assignments.copy()

    orders = orders.copy()

    # Load customer information for randomization checks.

    customers_path = (
        PROCESSED_DIR / "customers_clean.csv"
    )

    if not customers_path.exists():

        raise FileNotFoundError(
            "customers_clean.csv is required for "
            "experiment city-balance analysis."
        )

    customers = pd.read_csv(customers_path)

    require_columns(
        customers,
        [
            "customer_id",
            "city"
        ],
        "customers_clean.csv"
    )

    customers["customer_id"] = (
        customers["customer_id"]
        .astype("string")
        .str.strip()
    )

    if customers["customer_id"].isna().any():

        raise ValueError(
            "customers_clean.csv contains missing customer IDs."
        )

    if customers["customer_id"].duplicated().any():

        raise ValueError(
            "customers_clean.csv contains duplicate customer IDs."
        )

    # Check assignment dates if available.

    if "assigned_at" in assignments.columns:

        assignments["assigned_at"] = parse_ist(
            assignments["assigned_at"]
        )

        if assignments["assigned_at"].isna().any():

            raise ValueError(
                "Invalid assignment timestamps detected."
            )

        if (
            assignments["assigned_at"] < LAUNCH_DATE
        ).any():

            raise ValueError(
                "Experiment assignments before launch detected."
            )

    # Join customer city.

    users = assignments.merge(
        customers[
            ["customer_id", "city"]
        ],
        on="customer_id",
        how="left",
        validate="one_to_one",
        indicator=True
    )

    unmatched = int(
        (users["_merge"] != "both").sum()
    )

    if unmatched:

        raise ValueError(
            f"{unmatched} assigned customers could not "
            "be matched to customers_clean.csv."
        )

    users = users.drop(
        columns="_merge"
    )

    # Randomization balance by city.

    city_table = pd.crosstab(
        users["city"],
        users["experiment_group"]
    )

    if (
        "control" not in city_table.columns
        or "free_delivery" not in city_table.columns
    ):

        raise ValueError(
            "Both experiment groups must appear in "
            "the city-balance table."
        )

    chi2, city_p, city_dof, expected = (
        stats.chi2_contingency(city_table)
    )

    if (expected < 5).any():

        raise ValueError(
            "Some expected city-balance cell counts "
            "are below 5."
        )

    city_balance = {

        "chi_square": float(chi2),

        "degrees_of_freedom": int(city_dof),

        "p_value": float(city_p),

        "counts": {

            str(city): {

                str(group): int(value)

                for group, value in row.items()

            }

            for city, row in city_table.iterrows()

        }

    }

    # Use only since-launch night orders.

    night_orders = orders.loc[

        orders["since_launch"]
        & (orders["period"] == "Night")

    ].copy()

    # Attach experiment group.

    night_orders = night_orders.merge(

        assignments[
            [
                "customer_id",
                "experiment_group"
            ]
        ],

        on="customer_id",

        how="left",

        validate="many_to_one"

    )

    assigned_order_rows = night_orders.loc[
        night_orders["experiment_group"].notna()
    ].copy()

    unassigned_order_rows = night_orders.loc[
        night_orders["experiment_group"].isna()
    ].copy()

    # Calculate outcomes at customer level.

    customer_metrics = (

        assigned_order_rows.groupby("customer_id")

        .agg(

            night_orders=("order_id", "count"),

            night_gmv=("gmv", "sum"),

            night_variable_contribution=(
                "variable_contribution",
                "sum"
            ),

            night_fully_loaded_contribution=(
                "fully_loaded_contribution",
                "sum"
            )

        )

        .reset_index()

    )

    # Keep every assigned user, including users with zero orders.

    users = users.merge(

        customer_metrics,

        on="customer_id",

        how="left",

        validate="one_to_one"

    )

    metric_columns = [

        "night_orders",

        "night_gmv",

        "night_variable_contribution",

        "night_fully_loaded_contribution"

    ]

    users[metric_columns] = (
        users[metric_columns]
        .fillna(0.0)
    )

    users["night_conversion"] = (
        users["night_orders"] > 0
    ).astype(int)

    # Group-level summaries.

    summaries = {}

    for group in [
        "control",
        "free_delivery"
    ]:

        subset = users.loc[
            users["experiment_group"] == group
        ]

        n = len(subset)

        if n == 0:

            raise ValueError(
                f"No assigned users in group {group}."
            )

        summaries[group] = {

            "assigned_users": int(n),

            "users_with_night_orders": int(
                subset["night_conversion"].sum()
            ),

            "total_night_orders": int(
                subset["night_orders"].sum()
            ),

            "pooled_night_order_aov": metric(
                assigned_order_rows.loc[
                    assigned_order_rows["experiment_group"] == group,
                    "gmv"
                ].mean()
            ),

            "mean_customer_night_aov_among_purchasers": metric(
                assigned_order_rows.loc[
                    assigned_order_rows["experiment_group"] == group
                ].groupby("customer_id")["gmv"].mean().mean()
            ),

            "median_customer_night_aov_among_purchasers": metric(
                assigned_order_rows.loc[
                    assigned_order_rows["experiment_group"] == group
                ].groupby("customer_id")["gmv"].mean().median()
            ),

            "night_conversion_percent": metric(
                100 * subset["night_conversion"].mean()
            ),

            "night_orders_per_assigned_user": metric(
                subset["night_orders"].mean(),
                6
            ),

            "night_GMV_per_assigned_user": metric(
                subset["night_gmv"].mean()
            ),

            "night_variable_contribution_per_assigned_user": metric(
                subset[
                    "night_variable_contribution"
                ].mean()
            ),

            "night_fully_loaded_contribution_per_assigned_user": metric(
                subset[
                    "night_fully_loaded_contribution"
                ].mean()
            )

        }

    control = users.loc[
        users["experiment_group"] == "control"
    ]

    treatment = users.loc[
        users["experiment_group"] == "free_delivery"
    ]

    # Continuous outcome comparisons.

    continuous_metrics = {

        "night_orders_per_assigned_user":
            "night_orders",

        "night_GMV_per_assigned_user":
            "night_gmv",

        "night_variable_contribution_per_assigned_user":
            "night_variable_contribution",

        "night_fully_loaded_contribution_per_assigned_user":
            "night_fully_loaded_contribution"

    }

    comparisons = {}

    for label, column in continuous_metrics.items():

        a = treatment[column].to_numpy(dtype=float)

        b = control[column].to_numpy(dtype=float)

        difference = float(
            np.mean(a) - np.mean(b)
        )

        ci = welch_ci(a, b)

        p = welch_test(a, b)

        control_mean = float(
            np.mean(b)
        )

        treatment_mean = float(
            np.mean(a)
        )

        comparisons[label] = {

            "control_mean": metric(control_mean, 6),

            "treatment_mean": metric(treatment_mean, 6),

            "treatment_minus_control": metric(
                difference,
                6
            ),

            "percentage_lift": safe_mean_lift(
                treatment_mean,
                control_mean
            ),

            "confidence_interval_95": (

                [
                    metric(ci[0], 6),
                    metric(ci[1], 6)
                ]

                if ci is not None

                else None

            ),

            "welch_p_value": p_display(p)

        }

    # Exploratory AOV comparison among purchasers only.
    # This is conditional on post-treatment purchasing and is
    # not included in the existing multiple-testing family.

    control_order_gmv = assigned_order_rows.loc[
        assigned_order_rows["experiment_group"] == "control"
    ]

    treatment_order_gmv = assigned_order_rows.loc[
        assigned_order_rows["experiment_group"] == "free_delivery"
    ]

    control_customer_aov = (
        control_order_gmv.groupby("customer_id")["gmv"].mean()
    )

    treatment_customer_aov = (
        treatment_order_gmv.groupby("customer_id")["gmv"].mean()
    )

    aov_difference = float(
        treatment_customer_aov.mean()
        - control_customer_aov.mean()
    )

    treatment_aov_values = treatment_customer_aov.to_numpy(dtype=float)
    control_aov_values = control_customer_aov.to_numpy(dtype=float)

    aov_test = stats.ttest_ind(
        treatment_aov_values,
        control_aov_values,
        equal_var=False
    )

    # Welch-Satterthwaite 95% CI for treatment minus control.
    # This is conditional on being a night purchaser.
    n_t = len(treatment_aov_values)
    n_c = len(control_aov_values)
    var_t = float(np.var(treatment_aov_values, ddof=1))
    var_c = float(np.var(control_aov_values, ddof=1))
    se_t = var_t / n_t
    se_c = var_c / n_c
    aov_se = math.sqrt(se_t + se_c)

    welch_df_denominator = (
        (se_t ** 2) / (n_t - 1)
        + (se_c ** 2) / (n_c - 1)
    )

    if aov_se > 0 and welch_df_denominator > 0:
        aov_df = ((se_t + se_c) ** 2) / welch_df_denominator
        aov_critical = float(stats.t.ppf(0.975, aov_df))
        aov_ci = [
            aov_difference - aov_critical * aov_se,
            aov_difference + aov_critical * aov_se
        ]
    else:
        aov_ci = None

    comparisons["night_aov_among_purchasers"] = {

        "control_pooled_order_aov": metric(
            control_order_gmv["gmv"].mean()
        ),

        "treatment_pooled_order_aov": metric(
            treatment_order_gmv["gmv"].mean()
        ),

        "control_mean_customer_aov": metric(
            control_customer_aov.mean()
        ),

        "treatment_mean_customer_aov": metric(
            treatment_customer_aov.mean()
        ),

        "treatment_minus_control_mean_customer_aov": metric(
            aov_difference
        ),

        "confidence_interval_95_mean_customer_aov": (
            [
                metric(aov_ci[0], 6),
                metric(aov_ci[1], 6)
            ]
            if aov_ci is not None
            else None
        ),

        "confidence_interval_method": "Welch-Satterthwaite 95% CI",

        "welch_p_value_exploratory_unadjusted": p_display(
            aov_test.pvalue
        ),

        "control_purchasers": int(len(control_customer_aov)),

        "treatment_purchasers": int(len(treatment_customer_aov)),

        "interpretation": (
            "Conditional descriptive comparison among purchasers; "
            "not an unconditional causal effect. This exploratory "
            "test is not included in the existing Holm correction."
        )

    }

    # Conversion comparison.

    control_success = int(
        control["night_conversion"].sum()
    )

    treatment_success = int(
        treatment["night_conversion"].sum()
    )

    control_n = len(control)

    treatment_n = len(treatment)

    control_conversion = (
        control_success / control_n
    )

    treatment_conversion = (
        treatment_success / treatment_n
    )

    conversion_difference = (
        treatment_conversion - control_conversion
    )

    conversion_p = two_prop_test(

        treatment_success,

        treatment_n,

        control_success,

        control_n

    )

    conversion_ci = two_prop_difference_ci(

        treatment_success,

        treatment_n,

        control_success,

        control_n

    )

    comparisons["night_conversion"] = {

        "control_conversion_percent": metric(
            control_conversion * 100
        ),

        "treatment_conversion_percent": metric(
            treatment_conversion * 100
        ),

        "difference_percentage_points": metric(
            conversion_difference * 100,
            6
        ),

        "confidence_interval_95_percentage_points": (

            [
                metric(conversion_ci[0] * 100, 6),

                metric(conversion_ci[1] * 100, 6)

            ]

            if conversion_ci is not None

            else None

        ),

        "two_proportion_z_test_p_value": p_display(
            conversion_p
        )

    }

    return {

        "experiment_unit": "Assigned customer",

        "analysis_type": "Intent-to-treat",

        "primary_outcome": (
            "Night variable contribution per assigned user"
        ),

        "primary_outcome_excludes_shared_fixed_store_costs": True,

        "group_summaries": summaries,

        "treatment_vs_control": comparisons,

        "randomization_balance": city_balance,

        "assignment_validation": {

            "total_assigned_users": int(len(users)),

            "control_users": int(len(control)),

            "free_delivery_users": int(len(treatment)),

            "unmatched_customer_records": unmatched

        },

        "order_attribution": {

            "assigned_night_order_rows": int(
                len(assigned_order_rows)
            ),

            "unassigned_night_order_rows": int(
                len(unassigned_order_rows)
            ),

            "unassigned_distinct_customers": int(
                unassigned_order_rows["customer_id"].nunique()
            )

        },

        "methodology": {

            "continuous_metrics": (
                "Welch independent two-sample t-tests"
            ),

            "continuous_confidence_intervals": (
                "95% Welch confidence intervals"
            ),

            "conversion_test": (
                "Two-sided pooled two-proportion z-test"
            ),

            "conversion_confidence_interval": (
                "Conservative difference of separate "
                "Wilson score intervals"
            ),

            "zero_order_users_included": True

        }

    }


# ---------------------------------------------------------------------
# Weekly experiment trend
# ---------------------------------------------------------------------

def calculate_weekly_trend(
    orders,
    assignments
):
    """
    Weekly intent-to-treat trend.

    Every assigned user remains in each weekly denominator,
    including users with zero night orders that week.
    """

    users = assignments[
        [
            "customer_id",
            "experiment_group"
        ]
    ].copy()

    night = orders.loc[

        orders["since_launch"]
        & (orders["period"] == "Night")

    ].copy()

    night = night.merge(

        assignments[
            [
                "customer_id",
                "experiment_group"
            ]
        ],

        on="customer_id",

        how="inner",

        validate="many_to_one"

    )

    if night.empty:

        raise ValueError(
            "No assigned night orders available for "
            "weekly experiment analysis."
        )

    night["week_start"] = (

        night["created_at"]
        .dt.tz_localize(None)
        .dt.to_period("W-SUN")
        .dt.start_time

    )

    first_week = (
        LAUNCH_DATE
        .tz_localize(None)
        .to_period("W-SUN")
        .start_time
    )

    last_week = (
        night["week_start"].max()
    )

    weeks = pd.date_range(
        first_week,
        last_week,
        freq="7D"
    )

    # Build every assigned-user and week combination.

    grid = (

        users.assign(_k=1)

        .merge(

            pd.DataFrame({
                "week_start": weeks,
                "_k": 1
            }),

            on="_k"

        )

        .drop(columns="_k")

    )

    weekly_orders = (

        night.groupby(
            [
                "customer_id",
                "experiment_group",
                "week_start"
            ]
        )

        .agg(

            night_orders=("order_id", "count"),

            night_gmv=("gmv", "sum"),

            night_variable_contribution=(
                "variable_contribution",
                "sum"
            )

        )

        .reset_index()

    )

    grid = grid.merge(

        weekly_orders,

        on=[
            "customer_id",
            "experiment_group",
            "week_start"
        ],

        how="left",

        validate="one_to_one"

    )

    for col in [

        "night_orders",

        "night_gmv",

        "night_variable_contribution"

    ]:

        grid[col] = grid[col].fillna(0.0)

    result = []

    for week in weeks:

        subset = grid.loc[
            grid["week_start"] == week
        ]

        for group in [
            "control",
            "free_delivery"
        ]:

            group_data = subset.loc[
                subset["experiment_group"] == group
            ]

            n = len(group_data)

            result.append({

                "week_start": week.strftime("%Y-%m-%d"),

                "experiment_group": group,

                "assigned_users": int(n),

                "users_with_night_orders": int(
                    (group_data["night_orders"] > 0).sum()
                ),

                "total_night_orders": int(
                    group_data["night_orders"].sum()
                ),

                "night_orders_per_assigned_user": metric(
                    group_data["night_orders"].mean(),
                    6
                ),

                "night_conversion_percent": metric(
                    100 * (
                        group_data["night_orders"] > 0
                    ).mean()
                ),

                "night_GMV_per_assigned_user": metric(
                    group_data["night_gmv"].mean()
                ),

                "night_variable_contribution_per_assigned_user": metric(
                    group_data[
                        "night_variable_contribution"
                    ].mean()
                )

            })

    return result




# ---------------------------------------------------------------------
# Reproducible experiment statistical validation
# ---------------------------------------------------------------------

def calculate_experiment_statistical_validation(
    orders,
    assignments,
    experiment
):
    """
    Recalculate weekly experiment inference from current input data.

    Panel:
        One row per assigned customer per experiment week.
        Zero-order customer-weeks are retained.

    Model:
        Customer fixed-effects OLS.
        Week fixed effects.
        Customer-clustered covariance.

    Multiple testing:
        Holm-Bonferroni across four experiment tests and
        four weekly statistical tests.
    """

    users = assignments[
        ["customer_id", "experiment_group"]
    ].copy()

    if users["customer_id"].duplicated().any():
        raise ValueError(
            "Experiment assignments contain duplicate customers."
        )

    if set(users["experiment_group"].unique()) != VALID_GROUPS:
        raise ValueError(
            "Unexpected experiment groups in assignments."
        )

    night = orders.loc[
        orders["since_launch"]
        & (orders["period"] == "Night")
    ].copy()

    night = night.merge(
        users,
        on="customer_id",
        how="inner",
        validate="many_to_one"
    )

    if night.empty:
        raise ValueError(
            "No assigned night orders available for statistical analysis."
        )

    night["week_start"] = (
        night["created_at"]
        .dt.tz_localize(None)
        .dt.to_period("W-SUN")
        .dt.start_time
    )

    first_week = (
        LAUNCH_DATE
        .tz_localize(None)
        .to_period("W-SUN")
        .start_time
    )

    last_week = night["week_start"].max()

    weeks = pd.date_range(
        first_week,
        last_week,
        freq="7D"
    )

    if len(weeks) != 8:
        raise ValueError(
            f"Expected 8 experiment weeks; found {len(weeks)}."
        )

    # Construct the complete assigned-customer x week panel.

    grid = (
        users.assign(_key=1)
        .merge(
            pd.DataFrame({
                "week_start": weeks,
                "_key": 1
            }),
            on="_key"
        )
        .drop(columns="_key")
    )

    weekly = (
        night.groupby(
            [
                "customer_id",
                "experiment_group",
                "week_start"
            ],
            observed=True
        )
        .agg(
            night_orders=("order_id", "count"),
            night_contribution=(
                "variable_contribution",
                "sum"
            )
        )
        .reset_index()
    )

    panel = grid.merge(
        weekly,
        on=[
            "customer_id",
            "experiment_group",
            "week_start"
        ],
        how="left",
        validate="one_to_one"
    )

    panel[
        ["night_orders", "night_contribution"]
    ] = panel[
        ["night_orders", "night_contribution"]
    ].fillna(0.0)

    panel["week_index"] = (
        panel["week_start"]
        .map({week: i for i, week in enumerate(weeks)})
        .astype(int)
    )

    panel["treatment"] = (
        panel["experiment_group"] == "free_delivery"
    ).astype(float)

    expected_observations = len(users) * len(weeks)

    if len(panel) != expected_observations:
        raise AssertionError(
            "Customer-week panel observation count mismatch."
        )

    if panel.duplicated(
        ["customer_id", "week_start"]
    ).any():
        raise AssertionError(
            "Duplicate customer-week observations detected."
        )

    if panel[
        ["night_orders", "night_contribution"]
    ].isna().any().any():
        raise AssertionError(
            "Missing panel outcomes after zero filling."
        )

    # Within transformation absorbs customer fixed effects.

    cluster, unique_customers = pd.factorize(
        panel["customer_id"],
        sort=True
    )

    customer_count = len(unique_customers)

    def demean(values):
        values = np.asarray(values, dtype=float)

        was_vector = values.ndim == 1

        if was_vector:
            values = values.reshape(-1, 1)

        counts = np.bincount(cluster)
        sums = np.zeros(
            (customer_count, values.shape[1]),
            dtype=float
        )

        np.add.at(sums, cluster, values)

        means = sums / counts[:, None]
        transformed = values - means[cluster]

        return (
            transformed.ravel()
            if was_vector
            else transformed
        )

    # Seven week indicators; first week is reference.
    base = pd.get_dummies(
        panel["week_index"],
        drop_first=True,
        dtype=float
    ).to_numpy()

    if base.shape[1] != 7:
        raise AssertionError(
            "Expected seven non-reference week indicators."
        )

    treatment = panel["treatment"].to_numpy()

    interaction = treatment[:, None] * base

    interaction_x = np.column_stack([
        base,
        interaction
    ])

    interaction_x_dm = demean(interaction_x)

    def fit_interaction(outcome):
        y = demean(panel[outcome].to_numpy())

        model = sm.OLS(
            y,
            interaction_x_dm
        ).fit(
            cov_type="cluster",
            cov_kwds={"groups": cluster},
            use_t=False
        )

        beta = np.asarray(model.params)[7:]

        covariance = np.asarray(
            model.cov_params()
        )[7:, 7:]

        statistic = float(
            beta @ np.linalg.solve(covariance, beta)
        )

        p_value = float(
            stats.chi2.sf(statistic, 7)
        )

        return statistic, p_value

    # Linear treatment-gap trend, controlling for week effects.

    trend_x = np.column_stack([
        base,
        treatment * panel["week_index"].to_numpy()
    ])

    trend_x_dm = demean(trend_x)

    def fit_trend(outcome):
        y = demean(panel[outcome].to_numpy())

        model = sm.OLS(
            y,
            trend_x_dm
        ).fit(
            cov_type="cluster",
            cov_kwds={"groups": cluster},
            use_t=False
        )

        coefficient = float(model.params[-1])

        confidence = np.asarray(
            model.conf_int()
        )[-1].tolist()

        p_value = float(model.pvalues[-1])

        return coefficient, confidence, p_value

    order_wald, order_interaction_p = fit_interaction(
        "night_orders"
    )

    contribution_wald, contribution_interaction_p = (
        fit_interaction("night_contribution")
    )

    order_slope, order_ci, order_trend_p = fit_trend(
        "night_orders"
    )

    contribution_slope, contribution_ci, contribution_trend_p = (
        fit_trend("night_contribution")
    )

    comparisons = experiment["treatment_vs_control"]

    primary_p_values = {
        "night_orders": float(
            comparisons[
                "night_orders_per_assigned_user"
            ]["welch_p_value"]
        ),
        "night_gmv": float(
            comparisons[
                "night_GMV_per_assigned_user"
            ]["welch_p_value"]
        ),
        "night_contribution": float(
            comparisons[
                "night_variable_contribution_per_assigned_user"
            ]["welch_p_value"]
        ),
        "night_conversion": float(
            comparisons[
                "night_conversion"
            ]["two_proportion_z_test_p_value"]
        )
    }

    raw_p_values = [
        primary_p_values["night_orders"],
        primary_p_values["night_gmv"],
        primary_p_values["night_contribution"],
        primary_p_values["night_conversion"],
        order_interaction_p,
        contribution_interaction_p,
        order_trend_p,
        contribution_trend_p
    ]

    if not np.isfinite(raw_p_values).all():
        raise ValueError(
            "Non-finite p-value encountered."
        )

    if any(p < 0 or p > 1 for p in raw_p_values):
        raise ValueError(
            "Invalid p-value outside [0, 1]."
        )

    adjusted = multipletests(
        raw_p_values,
        alpha=0.05,
        method="holm"
    )[1]

    adjusted = [float(p) for p in adjusted]

    def adjusted_result(raw, corrected):
        return {
            "p_value": float(raw),
            "holm_adjusted_p_value": float(corrected),
            "significant_after_holm": bool(corrected < 0.05)
        }

    results = {
        "method": (
            "Customer fixed-effects OLS with customer-clustered "
            "standard errors and week fixed effects"
        ),
        "panel": {
            "assigned_customers": int(len(users)),
            "weeks": int(len(weeks)),
            "observations": int(len(panel)),
            "zero_order_customer_weeks": int(
                (panel["night_orders"] == 0).sum()
            )
        },
        "weekly_interaction_tests": {
            "night_orders": {
                "wald_statistic": order_wald,
                "degrees_of_freedom": 7,
                **adjusted_result(
                    order_interaction_p,
                    adjusted[4]
                )
            },
            "night_contribution": {
                "wald_statistic": contribution_wald,
                "degrees_of_freedom": 7,
                **adjusted_result(
                    contribution_interaction_p,
                    adjusted[5]
                )
            }
        },
        "linear_treatment_trends": {
            "night_orders": {
                "weekly_treatment_gap_change": order_slope,
                "confidence_interval_95": order_ci,
                **adjusted_result(
                    order_trend_p,
                    adjusted[6]
                )
            },
            "night_contribution": {
                "weekly_treatment_gap_change_inr": contribution_slope,
                "confidence_interval_95_inr": contribution_ci,
                **adjusted_result(
                    contribution_trend_p,
                    adjusted[7]
                )
            }
        },
        "primary_experiment_tests": {
            "night_orders": adjusted_result(
                raw_p_values[0], adjusted[0]
            ),
            "night_gmv": adjusted_result(
                raw_p_values[1], adjusted[1]
            ),
            "night_variable_contribution": adjusted_result(
                raw_p_values[2], adjusted[2]
            ),
            "night_conversion": adjusted_result(
                raw_p_values[3], adjusted[3]
            )
        },
        "holm_multiple_testing": {
            "method": "Holm-Bonferroni",
            "alpha": 0.05,
            "number_of_tests": 8,
            "scope": (
                "Four experiment-level tests and four weekly "
                "statistical tests."
            ),
            "significant_tests": int(
                sum(p < 0.05 for p in adjusted)
            ),
            "non_significant_tests": int(
                sum(p >= 0.05 for p in adjusted)
            )
        },
        "interpretation": [
            "Night orders and night GMV are evaluated per assigned user.",
            "Night variable contribution is evaluated per assigned user.",
            "Conversion is not statistically significant unless its adjusted p-value is below 0.05.",
            "Weekly interaction tests assess whether treatment effects vary across experiment weeks.",
            "Linear trends estimate the weekly change in the treatment-control gap."
        ]
    }

    return json_safe(results)


def generate_statistical_validation_markdown(validation):
    lines = [
        "## Statistical Trend and Multiple-Testing Validation",
        "",
        "### Methodology",
        "",
        f"- Model: {validation['method']}.",
        "- Customer fixed effects absorb time-invariant customer differences.",
        "- Week fixed effects control for common weekly changes.",
        "- Standard errors are clustered by assigned customer.",
        "- All assigned users remain in the panel, including zero-order weeks.",
        "",
        "### Panel validation",
        "",
        "| Measure | Value |",
        "|---|---:|",
        f"| Assigned customers | {validation['panel']['assigned_customers']:,} |",
        f"| Experiment weeks | {validation['panel']['weeks']} |",
        f"| Customer-week observations | {validation['panel']['observations']:,} |",
        f"| Zero-order customer-weeks | {validation['panel']['zero_order_customer_weeks']:,} |",
        "",
        "### Eight-test Holm-Bonferroni family",
        "",
        "| Test | Raw p-value | Holm-adjusted p-value | Significant |",
        "|---|---:|---:|---|"
    ]

    tests = [
        ("Night orders per assigned user",
         validation["primary_experiment_tests"]["night_orders"]),
        ("Night GMV per assigned user",
         validation["primary_experiment_tests"]["night_gmv"]),
        ("Night variable contribution per assigned user",
         validation["primary_experiment_tests"]["night_variable_contribution"]),
        ("Night conversion",
         validation["primary_experiment_tests"]["night_conversion"]),
        ("Weekly night-orders interaction",
         validation["weekly_interaction_tests"]["night_orders"]),
        ("Weekly night-contribution interaction",
         validation["weekly_interaction_tests"]["night_contribution"]),
        ("Night-orders linear trend",
         validation["linear_treatment_trends"]["night_orders"]),
        ("Night-contribution linear trend",
         validation["linear_treatment_trends"]["night_contribution"])
    ]

    for label, result in tests:
        lines.append(
            f"| {label} "
            f"| {result['p_value']:.8g} "
            f"| {result['holm_adjusted_p_value']:.8g} "
            f"| {'Yes' if result['significant_after_holm'] else 'No'} |"
        )

    lines.extend([
        "",
        "### Weekly interaction tests",
        "",
        "| Outcome | Wald chi-square | Degrees of freedom | Raw p-value | Holm-adjusted p-value |",
        "|---|---:|---:|---:|---:|"
    ])

    for name, result in validation["weekly_interaction_tests"].items():
        lines.append(
            f"| {name} "
            f"| {result['wald_statistic']:.6f} "
            f"| {result['degrees_of_freedom']} "
            f"| {result['p_value']:.8g} "
            f"| {result['holm_adjusted_p_value']:.8g} |"
        )

    lines.extend([
        "",
        "### Linear treatment-gap trends",
        "",
        "| Outcome | Weekly gap change | 95% confidence interval | Raw p-value | Holm-adjusted p-value |",
        "|---|---:|---:|---:|---:|"
    ])

    for name, result in validation["linear_treatment_trends"].items():
        coefficient = (
            result.get("weekly_treatment_gap_change")
            if name == "night_orders"
            else result.get("weekly_treatment_gap_change_inr")
        )

        ci = (
            result.get("confidence_interval_95")
            if name == "night_orders"
            else result.get("confidence_interval_95_inr")
        )

        lines.append(
            f"| {name} "
            f"| {coefficient:.8f} "
            f"| [{ci[0]:.8f}, {ci[1]:.8f}] "
            f"| {result['p_value']:.8g} "
            f"| {result['holm_adjusted_p_value']:.8g} |"
        )

    lines.extend([
        "",
        (
            f"**Holm correction:** "
            f"{validation['holm_multiple_testing']['significant_tests']} "
            f"of {validation['holm_multiple_testing']['number_of_tests']} "
            "tests are significant at alpha = 0.05."
        ),
        "",
        "The exploratory purchaser-only AOV comparison is not part of this "
        "eight-test family. It is conditional on purchasing and should not "
        "be interpreted as an unconditional causal effect.",
        ""
    ])

    return "\n".join(lines)



# ---------------------------------------------------------------------
# Refund sensitivity
# ---------------------------------------------------------------------

def calculate_refund_sensitivity(
    business_answers,
    refunds,
    costs,
    orders
):
    """
    Primary: attribute refunds to their original post-launch order cohort.

    Alternative: include only refunds processed by the analysis cutoff.

    Both calculations assume refunded GMV reduces goods gross-margin
    revenue at the configured gross-margin rate.
    Discount and delivery-fee reversals are not assumed.
    """

    refunds = refunds.copy()

    # Convert CSV timestamp strings into timezone-aware IST datetimes.
    refunds["original_created_at"] = (
        pd.to_datetime(
            refunds["original_created_at"],
            errors="raise",
            utc=True
        ).dt.tz_convert(TIMEZONE)
    )

    refunds["created_at_refund"] = (
        pd.to_datetime(
            refunds["created_at_refund"],
            errors="raise",
            utc=True
        ).dt.tz_convert(TIMEZONE)
    )

    since_launch_refunds = refunds.loc[
        refunds["original_created_at"] >= LAUNCH_DATE
    ].copy()

    processing_cutoff = pd.Timestamp(
        "2026-11-22 23:59:59",
        tz=TIMEZONE
    )

    strict_cutoff_refunds = since_launch_refunds.loc[
        since_launch_refunds["created_at_refund"]
        <= processing_cutoff
    ].copy()

    late_refunds = since_launch_refunds.loc[
        since_launch_refunds["created_at_refund"]
        > processing_cutoff
    ].copy()

    cohort_refunded_gmv = abs(
        float(since_launch_refunds["gmv"].sum())
    )

    strict_refunded_gmv = abs(
        float(strict_cutoff_refunds["gmv"].sum())
    )

    late_refunded_gmv = abs(
        float(late_refunds["gmv"].sum())
    )

    gross_margin_rate = costs["gross_margin_on_goods"]

    cohort_adjustment = (
        cohort_refunded_gmv * gross_margin_rate
    )

    strict_adjustment = (
        strict_refunded_gmv * gross_margin_rate
    )

    baseline = float(
        business_answers[
            "Q6_total_contribution"
        ][
            "fully_loaded_contribution_before_refund_sensitivity"
        ]
    )

    cohort_after_refunds = baseline - cohort_adjustment
    strict_after_refunds = baseline - strict_adjustment

    since_launch_orders = int(
        orders["since_launch"].sum()
    )

    return {
        "primary_method": "original_order_cohort",

        "processing_cutoff_ist": processing_cutoff.isoformat(),

        "assumption": (
            "Refunded GMV reduces goods gross-margin revenue "
            "at the configured gross-margin rate. "
            "Discount and delivery-fee reversals are not assumed."
        ),

        "gross_margin_rate": gross_margin_rate,

        "cohort_method": {
            "description": (
                "Includes all refunds linked to original orders "
                "placed on or after launch, regardless of refund "
                "processing date."
            ),
            "refund_count": int(len(since_launch_refunds)),
            "refunded_GMV": round(cohort_refunded_gmv, 2),
            "refund_contribution_adjustment": round(
                cohort_adjustment, 2
            ),
            "contribution_before_refund_sensitivity": round(
                baseline, 2
            ),
            "contribution_after_refund_sensitivity": round(
                cohort_after_refunds, 2
            )
        },

        "strict_processing_cutoff_method": {
            "description": (
                "Includes only refunds processed by "
                "2026-11-22 23:59:59 IST and linked to "
                "original post-launch orders."
            ),
            "refund_count": int(len(strict_cutoff_refunds)),
            "refunded_GMV": round(strict_refunded_gmv, 2),
            "refund_contribution_adjustment": round(
                strict_adjustment, 2
            ),
            "contribution_after_refund_sensitivity": round(
                strict_after_refunds, 2
            )
        },

        "late_processed_refunds": {
            "refund_count": int(len(late_refunds)),
            "refunded_GMV": round(late_refunded_gmv, 2),
            "additional_contribution_adjustment": round(
                late_refunded_gmv * gross_margin_rate, 2
            )
        },

        "contribution_per_since_launch_order_after_primary_sensitivity": metric(
            cohort_after_refunds / since_launch_orders
            if since_launch_orders
            else None
        )
    }


# ---------------------------------------------------------------------
# Generate business report
# ---------------------------------------------------------------------



def calculate_city_hour_band_economics(orders):
    """Calculate city-level unit economics across IST hour bands."""

    data = orders.loc[orders["since_launch"]].copy()
    bands = ["00-03", "04-05", "06-21", "22-23"]

    data["hour_band"] = pd.cut(
        data["hour"],
        bins=[-1, 3, 5, 21, 23],
        labels=bands
    )

    if data["hour_band"].isna().any():
        raise ValueError("Some orders have no hour-band assignment.")

    grouped = data.groupby(
        ["city", "hour_band"],
        observed=True
    ).agg(
        orders=("order_id", "size"),
        net_revenue=("net_revenue_before_refunds", "sum"),
        rider_cost=("rider_cost", "sum"),
        variable_contribution=("variable_contribution", "sum"),
        allocated_fixed_cost=("allocated_store_cost", "sum"),
        fully_loaded_contribution=("fully_loaded_contribution", "sum")
    )

    cities = sorted(data["city"].unique())
    complete_index = pd.MultiIndex.from_product(
        [cities, bands],
        names=["city", "hour_band"]
    )
    grouped = grouped.reindex(complete_index, fill_value=0)

    city_rows = []

    for (city, band), row in grouped.iterrows():
        count = int(row["orders"])
        city_rows.append({
            "city": city,
            "hour_band": str(band),
            "orders": count,
            "net_revenue": round(float(row["net_revenue"]), 2),
            "rider_cost": round(float(row["rider_cost"]), 2),
            "variable_contribution": round(float(row["variable_contribution"]), 2),
            "allocated_fixed_cost": round(float(row["allocated_fixed_cost"]), 2),
            "fully_loaded_contribution": round(float(row["fully_loaded_contribution"]), 2),
            "variable_contribution_per_order": (
                round(float(row["variable_contribution"]) / count, 2)
                if count else None
            ),
            "fully_loaded_contribution_per_order": (
                round(float(row["fully_loaded_contribution"]) / count, 2)
                if count else None
            )
        })

    totals = []

    for band in bands:
        subset = data.loc[data["hour_band"] == band]
        totals.append({
            "hour_band": band,
            "orders": len(subset),
            "variable_contribution": round(
                float(subset["variable_contribution"].sum()), 2
            ),
            "fully_loaded_contribution": round(
                float(subset["fully_loaded_contribution"].sum()), 2
            )
        })

    if sum(row["orders"] for row in totals) != len(data):
        raise AssertionError("Hour-band totals do not reconcile.")

    return {
        "timezone": TIMEZONE,
        "population": "Cleaned delivered post-launch orders",
        "hour_band_definitions": {
            "00-03": "00:00-03:59 IST",
            "04-05": "04:00-05:59 IST",
            "06-21": "06:00-21:59 IST",
            "22-23": "22:00-23:59 IST"
        },
        "city_hour_band": city_rows,
        "totals_by_hour_band": totals,
        "total_orders": len(data)
    }


def generate_markdown_report(
    business_answers,
    experiment,
    weekly_trend,
    refund_sensitivity,
    store_audit,
    hour_band_economics,
    statistical_validation
):

    lines = []

    lines.append(
        "# Zippto Night Owl — Business Analysis"
    )

    lines.append("")

    lines.append(
        "## Executive Summary"
    )

    lines.append("")

    q = business_answers

    lines.append(
        f"- Clean delivered orders: "
        f"{q['Q1_clean_delivered_orders']:,}"
    )

    lines.append(
        f"- Night order share: "
        f"{q['Q3_night_order_share_percent']}%"
    )

    lines.append(
        f"- Night AOV: "
        f"₹{q['Q4_AOV']['Night']}"
    )

    lines.append(
        f"- Day AOV: "
        f"₹{q['Q4_AOV']['Day']}"
    )

    lines.append(
        f"- Night fully-loaded contribution/order: "
        f"₹{q['Q6_contribution_per_order']['Night_fully_loaded_after_fixed_store_cost']}"
    )

    lines.append(
        f"- Day contribution/order: "
        f"₹{q['Q6_contribution_per_order']['Day_contribution']}"
    )

    lines.append(
        f"- Contribution after refund sensitivity: "
        f"₹{refund_sensitivity['cohort_method']['contribution_after_refund_sensitivity']:,.2f}"
    )

    lines.append("")

    lines.append(
        "## Business Questions"
    )

    lines.append("")

    lines.append("### Consolidated 12-Question Answer Table")
    lines.append("")
    lines.append(
        "The following table answers all 12 questions in "
        "data/questions.md. Supporting expressions describe "
        "the reproducible Pandas calculations used by the analysis."
    )
    lines.append("")
    lines.append(
        "| Q | Business question | Answer | Supporting calculation / query |"
    )
    lines.append(
        "|---:|---|---|---|"
    )

    q = business_answers
    exp = experiment
    groups = exp["group_summaries"]
    comparisons = exp["treatment_vs_control"]

    q12_control = groups["control"]["night_orders_per_assigned_user"]
    q12_treatment = groups["free_delivery"]["night_orders_per_assigned_user"]
    q12_lift = comparisons["night_orders_per_assigned_user"]["percentage_lift"]

    answer_rows = [
        (
            "1",
            "How many delivered orders after cleaning (all 16 weeks)?",
            f'{q["Q1_clean_delivered_orders"]:,}',
            '`len(cleaned_delivered_orders)`'
        ),
        (
            "2",
            "What is net GMV by city since launch? Rank cities.",
            "; ".join(
                f'{city}: ?{value:,.2f}'
                for city, value in q["Q2_net_GMV_by_city_since_launch"].items()
            ) + f'; Total: ?{q["Q2_total_net_GMV"]:,.2f}',
            '`gross_gmv_by_city + refund_gmv_by_original_city`'
        ),
        (
            "3",
            "What share of orders since launch are night orders?",
            f'{q["Q3_night_order_share_percent"]:.2f}%',
            '`100 * night_orders / since_launch_orders`'
        ),
        (
            "4",
            "What is average order value (GMV) at night and during the day?",
            (
                f'Night: ?{q["Q4_AOV"]["Night"]:,.2f}; '
                f'Day: ?{q["Q4_AOV"]["Day"]:,.2f}'
            ),
            '`groupby(period)["gmv"].mean()`'
        ),
        (
            "5",
            "What percentage of orders are on time at night and during the day?",
            (
                f'Night: {q["Q5_on_time_percent"]["Night"]:.2f}%; '
                f'Day: {q["Q5_on_time_percent"]["Day"]:.2f}%'
            ),
            '`100 * mean(delivered_minutes <= promised_minutes)` by period'
        ),
        (
            "6",
            "What is contribution margin per order at night and during the day, including night-store costs?",
            (
                f'Night variable: ?{q["Q6_contribution_per_order"]["Night_variable_before_fixed_store_cost"]:.2f}; '
                f'Night fully loaded: ?{q["Q6_contribution_per_order"]["Night_fully_loaded_after_fixed_store_cost"]:.2f}; '
                f'Day: ?{q["Q6_contribution_per_order"]["Day_contribution"]:.2f}'
            ),
            '`(night variable contribution - total night fixed store cost) / night orders`; day mean contribution'
        ),
        (
            "7",
            "Which city has the most negative fully-loaded contribution per night order?",
            "; ".join(
                f'{city}: ?{value:.2f}'
                for city, value in sorted(
                    q["Q7_city_night_fully_loaded_contribution_per_order"].items(),
                    key=lambda item: item[1]
                )
            ),
            '`groupby(city).night_fully_loaded_contribution.mean().sort_values()`'
        ),
        (
            "8",
            "What percentage of customers with at least one night order placed two or more?",
            (
                f'{q["Q8_night_repeat_rate_percent"]:.2f}% '
                f'({q["Q8_repeat_night_customers"]:,} / '
                f'{q["Q8_night_customers"]:,} customers)'
            ),
            '`100 * customers_with_2plus_night_orders / customers_with_1plus_night_order`'
        ),
        (
            "9",
            "What is the refund rate as a percentage of GMV at night and during the day?",
            (
                f'Night: {q["Q9_refund_rate_percent_gmv_basis"]["Night"]:.2f}%; '
                f'Day: {q["Q9_refund_rate_percent_gmv_basis"]["Day"]:.2f}%'
            ),
            '`100 * abs(refunded_gmv_by_original_period) / gross_gmv_by_period`'
        ),
        (
            "10",
            "How many duplicate order rows were removed?",
            f'{q["Q10_duplicate_rows_removed"]:,}',
            '`audit["total_raw_duplicate_rows"]`'
        ),
        (
            "11",
            "How many raw rows had timestamps stamped UTC?",
            f'{q["Q11_UTC_timestamp_rows"]:,}',
            '`audit["utc_timestamp_rows"]`'
        ),
        (
            "12",
            "What were night orders per assigned user in free delivery versus control, and the percentage lift?",
            (
                f'Control: {q12_control:.6f}; '
                f'Free delivery: {q12_treatment:.6f}; '
                f'Lift: +{q12_lift:.2f}%'
            ),
            '`mean(night_orders per assigned user, including zero-order users)`; `(treatment / control - 1) * 100`'
        )
    ]

    for number, question, answer, calculation in answer_rows:
        lines.append(
            f"| {number} | {question} | {answer} | {calculation} |"
        )

    lines.append("")
    lines.append(
        "Q12 uses an intent-to-treat comparison: all assigned users, "
        "including users with zero night orders, remain in their "
        "original experiment group."
    )
    lines.append("")

    for key, value in business_answers.items():

        lines.append(
            f"### {key.replace('_', ' ')}"
        )

        lines.append("")

        lines.append(
            "```json"
        )

        lines.append(
            json.dumps(
                json_safe(value),
                indent=2,
                ensure_ascii=False
            )
        )

        lines.append(
            "```"
        )

        lines.append("")

    lines.append(
        "## Experiment Analysis"
    )

    lines.append("")

    lines.append(
        "### Experiment design"
    )

    lines.append("")

    lines.append(
        "- Analysis follows intent-to-treat."
    )

    lines.append(
        "- The assigned customer is the experimental unit."
    )

    lines.append(
        "- Users with zero night orders remain in the denominator."
    )

    lines.append(
        "- Primary outcome: night variable contribution per assigned user."
    )

    lines.append(
        "- Shared fixed store costs are excluded from the primary experiment outcome."
    )

    lines.append("")

    lines.append(
        "- AOV is reported separately from GMV per assigned user. "
        "Pooled order-level AOV and customer-level AOV are calculated "
        "among purchasers only."
    )

    lines.append(
        "- The exploratory AOV comparison is conditional on purchasing; "
        "it is not an unconditional causal estimate and is not included "
        "in the existing Holm-adjusted testing family."
    )

    lines.append("")

    lines.append(
        "### Group summaries"
    )

    lines.append("")

    lines.append(
        "```json"
    )

    lines.append(
        json.dumps(
            json_safe(
                experiment["group_summaries"]
            ),
            indent=2,
            ensure_ascii=False
        )
    )

    lines.append(
        "```"
    )

    lines.append("")

    lines.append(
        "### Treatment versus control"
    )

    lines.append("")

    lines.append(
        "```json"
    )

    lines.append(
        json.dumps(
            json_safe(
                experiment["treatment_vs_control"]
            ),
            indent=2,
            ensure_ascii=False
        )
    )

    lines.append(
        "```"
    )

    lines.append("")

    lines.append(
        "### Randomization balance"
    )

    lines.append("")

    lines.append(
        "```json"
    )

    lines.append(
        json.dumps(
            json_safe(
                experiment["randomization_balance"]
            ),
            indent=2,
            ensure_ascii=False
        )
    )

    lines.append(
        "```"
    )

    lines.append("")

    lines.extend([
        generate_statistical_validation_markdown(
            statistical_validation
        ),
        ""
    ])

    lines.append(
        "## Weekly Experiment Trend"
    )

    lines.append("")

    lines.append(
        "| Week | Group | Assigned users | Night orders | "
        "Orders per assigned user | Conversion |"
    )

    lines.append(
        "|---|---|---:|---:|---:|---:|"
    )

    for row in weekly_trend:

        lines.append(

            "| "
            + str(row["week_start"])
            + " | "
            + str(row["experiment_group"])
            + " | "
            + str(row["assigned_users"])
            + " | "
            + str(row["total_night_orders"])
            + " | "
            + str(row["night_orders_per_assigned_user"])
            + " | "
            + str(row["night_conversion_percent"])
            + "% |"

        )

    lines.append("")

    lines.append(
        "## Refund Sensitivity"
    )

    lines.append("")

    lines.append(
        "```json"
    )

    lines.append(
        json.dumps(
            json_safe(refund_sensitivity),
            indent=2,
            ensure_ascii=False
        )
    )

    lines.append(
        "```"
    )

    lines.append("")

    lines.append(
        "## Store Cost Audit"
    )

    lines.append("")

    lines.append(
        "```json"
    )

    lines.append(
        json.dumps(
            json_safe(store_audit),
            indent=2,
            ensure_ascii=False
        )
    )

    lines.append(
        "```"
    )

    lines.append("")

    lines.append(
        "## Methodology and Definitions"
    )

    lines.append("")

    lines.append(
        "- Night is defined as 00:00–03:59 IST."
    )

    lines.append(
        "- Business metrics use cleaned delivered orders."
    )

    lines.append(
        "- Refunds are attributed to their original order."
    )

    lines.append(
        "- Experiment analysis uses assigned users as the unit."
    )

    lines.append(
        "- Users with zero night orders remain in the experiment."
    )

    lines.append(
        "- Welch's independent two-sample t-test is used "
        "for user-level mean comparisons."
    )

    lines.append(
        "- Confidence intervals for continuous outcomes "
        "are 95% Welch intervals."
    )

    lines.append(
        "- Conversion uses a two-sided pooled "
        "two-proportion z-test."
    )

    lines.append(
        "- Conversion confidence intervals use the "
        "difference of separate Wilson score intervals."
    )

    lines.append(
        "- Primary refund sensitivity uses the original-order cohort: "
        "refunds linked to post-launch orders, regardless of processing date."
    )

    lines.append(
        "- An alternative strict processing-date scenario includes only "
        "refunds processed by 2026-11-22 23:59:59 IST."
    )

    lines.append(
        "- The original-order cohort includes 36 refunds processed after "
        "the analysis cutoff; both scenarios are reported separately."
    )

    lines.append(
        "- Refunded GMV is assumed to reduce goods gross-margin revenue "
        "at the configured gross-margin rate."
    )

    lines.append(
        "- Discount and delivery-fee reversals are not assumed."
    )

    lines.append("")

    lines.append("## City x Hour-Band Unit Economics")
    lines.append("")
    lines.append(
        "Population: cleaned delivered post-launch orders. "
        "All hour bands use Asia/Kolkata (IST)."
    )
    lines.append("")
    lines.append(
        "| City | Hour band (IST) | Orders | Net revenue (?) | "
        "Rider cost (?) | Variable contribution (?) | "
        "Allocated fixed cost (?) | Fully-loaded contribution (?) | "
        "Variable/order (?) | Fully-loaded/order (?) |"
    )
    lines.append(
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|"
    )

    def report_money(value):
        return "N/A" if value is None else f"{value:,.2f}"

    for row in hour_band_economics["city_hour_band"]:
        lines.append(
            f'| {row["city"]} '
            f'| {row["hour_band"]} '
            f'| {row["orders"]:,} '
            f'| {report_money(row["net_revenue"])} '
            f'| {report_money(row["rider_cost"])} '
            f'| {report_money(row["variable_contribution"])} '
            f'| {report_money(row["allocated_fixed_cost"])} '
            f'| {report_money(row["fully_loaded_contribution"])} '
            f'| {report_money(row["variable_contribution_per_order"])} '
            f'| {report_money(row["fully_loaded_contribution_per_order"])} |'
        )

    lines.append("")
    lines.append("### Consolidated Hour-Band Totals")
    lines.append("")
    lines.append(
        "| Hour band (IST) | Orders | Variable contribution (?) | "
        "Fully-loaded contribution (?) |"
    )
    lines.append("|---|---:|---:|---:|")

    for row in hour_band_economics["totals_by_hour_band"]:
        lines.append(
            f'| {row["hour_band"]} '
            f'| {row["orders"]:,} '
            f'| {row["variable_contribution"]:,.2f} '
            f'| {row["fully_loaded_contribution"]:,.2f} |'
        )

    lines.append("")
    lines.append(
        "N/A indicates that per-order contribution is undefined "
        "because the corresponding city/hour-band combination has zero orders."
    )
    lines.append("")
    lines.append("### Detailed Machine-Readable Economics")
    lines.append("")
    lines.append("```json")
    lines.append(json.dumps(json_safe(hour_band_economics), indent=2, ensure_ascii=False))
    lines.append("```")
    lines.append("")

    lines.append(
        "## Contribution Margin Formula"
    )

    lines.append("")

    lines.append(
        "Net revenue = Gross margin rate × "
        "(GMV − Discount) + Delivery fee"
    )

    lines.append("")

    lines.append(
        "Variable contribution = Net revenue "
        "− Rider cost − Packaging cost"
    )

    lines.append("")

    lines.append(
        "Fully-loaded contribution = Variable contribution "
        "− Allocated fixed night-store cost"
    )

    lines.append("")

    lines.append(
        "Zero-order store-night costs are deducted separately "
        "from total fully-loaded contribution."
    )

    lines.append("")

    lines.append(
        "## Interpretation Caution"
    )

    lines.append("")

    lines.append(
        "Statistical significance does not automatically imply "
        "commercial attractiveness. Experiment outcomes must "
        "be evaluated alongside contribution economics, "
        "operational constraints and the cost of free delivery."
    )

    lines.append("")

    return "\n".join(lines)


# ---------------------------------------------------------------------
# Main execution
# ---------------------------------------------------------------------

def main():

    print("=" * 65)

    print(
        "ZIPTTO NIGHT OWL — BUSINESS ANALYSIS"
    )

    print("=" * 65)

    print("\n1. Loading and validating input files...")

    (
        orders,
        refunds,
        stores,
        assignments,
        rider,
        costs,
        audit
    ) = load_inputs()

    print(
        f"   Orders loaded: {len(orders):,}"
    )

    print(
        f"   Refund records loaded: {len(refunds):,}"
    )

    print(
        f"   Stores loaded: {len(stores):,}"
    )

    print(
        f"   Experiment assignments: {len(assignments):,}"
    )

    print("\n2. Calculating unit economics...")

    (
        orders,
        store_grid,
        store_audit
    ) = calculate_unit_economics(
        orders,
        stores,
        rider,
        costs
    )

    print(
        "   Unit economics completed."
    )

    print("   Calculating city x hour-band economics...")

    hour_band_economics = calculate_city_hour_band_economics(
        orders
    )

    print("   City x hour-band economics completed.")

    print(
        "   Fixed-cost reconciliation difference: "
        f"₹{store_audit['fixed_cost_reconciliation_difference']:,.2f}"
    )

    print("\n3. Calculating business answers...")

    business_answers = calculate_business_answers(
        orders,
        refunds,
        audit,
        store_audit,
        costs
    )

    print(
        "   Business questions completed."
    )

    print("\n4. Calculating experiment analysis...")

    experiment = calculate_experiment_analysis(
        orders,
        assignments,
        costs
    )

    print(
        "   Experiment analysis completed."
    )

    print("\n5. Calculating weekly experiment trends...")

    weekly_trend = calculate_weekly_trend(
        orders,
        assignments
    )

    print(
        f"   Weekly trend rows: {len(weekly_trend)}"
    )

    print("\n6. Recalculating experiment statistical validation...")

    statistical_validation = calculate_experiment_statistical_validation(
        orders,
        assignments,
        experiment
    )

    print("   Statistical validation completed.")
    print(
        "   Holm-significant tests: "
        f"{statistical_validation['holm_multiple_testing']['significant_tests']}/8"
    )

    print("\n7. Calculating refund sensitivity...")

    refund_sensitivity = calculate_refund_sensitivity(
        business_answers,
        refunds,
        costs,
        orders
    )

    print(
        "   Refund sensitivity completed."
    )

    print("\n8. Generating final reports...")



    results = {

        "project": "Zippto Night Owl",

        "analysis_timezone": TIMEZONE,

        "launch_date": LAUNCH_DATE.isoformat(),

        "business_answers": business_answers,

        "experiment_analysis": experiment,

        "weekly_experiment_trend": weekly_trend,

        "refund_sensitivity": refund_sensitivity,

        "store_cost_audit": store_audit,
        "city_hour_band_economics": hour_band_economics,
        "experiment_statistical_validation": statistical_validation

    }

    results_path = (
        REPORTS_DIR / "business_results.json"
    )

    markdown_path = (
        REPORTS_DIR / "business_answers.md"
    )

    results_path.write_text(

        json.dumps(
            json_safe(results),
            indent=2,
            ensure_ascii=False,
            allow_nan=False
        ),

        encoding="utf-8"

    )

    markdown = generate_markdown_report(

        business_answers,

        experiment,

        weekly_trend,

        refund_sensitivity,

        store_audit,

        hour_band_economics,

        statistical_validation

    )

    markdown_path.write_text(
        markdown,
        encoding="utf-8"
    )

    print("\n" + "=" * 65)

    print(
        "ANALYSIS COMPLETED SUCCESSFULLY"
    )

    print("=" * 65)

    print(
        f"\nBusiness results: {results_path}"
    )

    print(
        f"Business report:  {markdown_path}"
    )

    print("\nKey results:")

    print(
        "Night order share: "
        f"{business_answers['Q3_night_order_share_percent']}%"
    )

    print(
        "Night fully-loaded contribution/order: ₹"
        f"{business_answers['Q6_contribution_per_order']['Night_fully_loaded_after_fixed_store_cost']}"
    )

    print(
        "Day contribution/order: ₹"
        f"{business_answers['Q6_contribution_per_order']['Day_contribution']}"
    )

    print(
        "Contribution after refund sensitivity: ₹"
        f"{refund_sensitivity['cohort_method']['contribution_after_refund_sensitivity']:,.2f}"
    )

    print("\nExperiment primary outcome:")

    primary = experiment[
        "treatment_vs_control"
    ][
        "night_variable_contribution_per_assigned_user"
    ]

    print(
        "Treatment minus control: ₹"
        f"{primary['treatment_minus_control']}"
    )

    print(
        "Welch p-value: "
        f"{primary['welch_p_value']}"
    )

    print("\nAll reports generated.")


if __name__ == "__main__":

    main()