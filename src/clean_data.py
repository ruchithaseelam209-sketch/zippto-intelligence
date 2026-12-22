import pandas as pd
import json
from pathlib import Path

# =====================================================
# 1. PATHS AND CONFIGURATION
# =====================================================

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = BASE_DIR / "data"
OUTPUT_DIR = DATA_DIR / "processed"

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

LAUNCH_DATE = pd.Timestamp(
    "2026-09-28 00:00:00",
    tz="Asia/Kolkata"
)

CITY_MAP = {
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "blr": "Bengaluru",
    "mumbai": "Mumbai",
    "bombay": "Mumbai",
    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad",
    "hyd": "Hyderabad"
}

audit = {}


# =====================================================
# 2. HELPER FUNCTIONS
# =====================================================

def standardize_city(df):

    df = df.copy()

    df["city"] = (
        df["city"]
        .astype(str)
        .str.strip()
        .str.lower()
        .map(CITY_MAP)
    )

    if df["city"].isna().any():
        raise ValueError("Unknown city values found!")

    return df


def convert_to_ist(value):

    timestamp = pd.Timestamp(value)

    if timestamp.tzinfo is None:
        return timestamp.tz_localize("Asia/Kolkata")

    return timestamp.tz_convert("Asia/Kolkata")


def deduplicate(df, key):

    before = len(df)

    if "source_system" in df.columns:

        df = df.assign(
            source_priority=df["source_system"].map(
                {
                    "app": 0,
                    "legacy_pos": 1
                }
            ).fillna(2)
        )

        df = (
            df.sort_values("source_priority")
            .drop_duplicates(key, keep="first")
            .drop(columns="source_priority")
        )

    else:

        df = df.drop_duplicates(key, keep="first")

    removed = before - len(df)

    return df.copy(), removed


# =====================================================
# 3. LOAD RAW DATA
# =====================================================

print("\nLoading raw datasets...")

orders_raw = pd.read_csv(DATA_DIR / "orders.csv")

customers = pd.read_csv(DATA_DIR / "customers.csv")
stores = pd.read_csv(DATA_DIR / "stores.csv")
riders = pd.read_csv(DATA_DIR / "riders.csv")

audit["raw_order_rows"] = len(orders_raw)


# =====================================================
# 4. RAW DATA QUALITY AUDIT
# =====================================================

print("\nRunning raw data quality audit...")

raw_duplicates = orders_raw[
    orders_raw.duplicated("order_id", keep="first")
]

audit["total_raw_duplicate_rows"] = len(raw_duplicates)

audit["duplicates_by_status"] = {
    str(k): int(v)
    for k, v in raw_duplicates.groupby("status").size().items()
}

audit["duplicates_by_status_and_test"] = {
    f"{status}_{test}": int(count)
    for (status, test), count in
    raw_duplicates.groupby(["status", "is_test"]).size().items()
}

audit["raw_test_rows"] = int(orders_raw["is_test"].sum())

audit["unique_test_orders"] = int(
    orders_raw.loc[
        orders_raw["is_test"],
        "order_id"
    ].nunique()
)

audit["duplicate_test_rows"] = int(
    orders_raw.loc[
        orders_raw["is_test"],
        "order_id"
    ].duplicated().sum()
)

audit["raw_status_counts"] = {
    str(k): int(v)
    for k, v in orders_raw["status"].value_counts().items()
}

# Timestamp format audit

timestamp_strings = orders_raw["created_at"].astype(str)

utc_mask = timestamp_strings.str.endswith("Z")

audit["utc_timestamp_rows"] = int(utc_mask.sum())

audit["ist_naive_timestamp_rows"] = int(
    (~utc_mask).sum()
)

audit["timestamp_type_by_source"] = {
    f"{source}_{timestamp_type}": int(count)
    for (source, timestamp_type), count in
    orders_raw.assign(
        timestamp_type=utc_mask.map(
            {
                True: "UTC",
                False: "IST"
            }
        )
    ).groupby(
        ["source_system", "timestamp_type"]
    ).size().items()
}

# Verify timestamp classification

if audit["utc_timestamp_rows"] + audit["ist_naive_timestamp_rows"] != len(orders_raw):
    raise ValueError("Timestamp audit does not reconcile!")


# =====================================================
# 5. STANDARDIZE CITY NAMES
# =====================================================

print("Standardizing city names...")

orders_raw = standardize_city(orders_raw)

customers = standardize_city(customers)

stores = standardize_city(stores)

riders = standardize_city(riders)


# =====================================================
# 6. IDENTIFY ORDER TYPES
# =====================================================

refunds_raw = orders_raw[
    orders_raw["status"] == "REFUNDED"
].copy()

delivered_raw = orders_raw[
    orders_raw["status"] == "DELIVERED"
].copy()

cancelled_raw = orders_raw[
    orders_raw["status"] == "CANCELLED"
].copy()

audit["raw_refund_rows"] = len(refunds_raw)

audit["raw_delivered_rows"] = len(delivered_raw)

audit["raw_cancelled_rows"] = len(cancelled_raw)


# =====================================================
# 7. REMOVE TEST ORDERS
# =====================================================

print("Removing test orders...")

test_mask = orders_raw["is_test"].astype(bool)

audit["test_rows_removed"] = int(test_mask.sum())

orders_without_tests = orders_raw[
    ~test_mask
].copy()

refunds_raw = refunds_raw[
    ~refunds_raw["is_test"].astype(bool)
].copy()

delivered_raw = delivered_raw[
    ~delivered_raw["is_test"].astype(bool)
].copy()

cancelled_raw = cancelled_raw[
    ~cancelled_raw["is_test"].astype(bool)
].copy()

audit["cancelled_rows_excluded_after_test_filter"] = len(
    cancelled_raw
)


# =====================================================
# 8. DEDUPLICATE DELIVERED ORDERS
# =====================================================

print("Deduplicating delivered orders...")

delivered, delivered_duplicates = deduplicate(
    delivered_raw,
    "order_id"
)

audit["delivered_duplicates_removed"] = delivered_duplicates


# =====================================================
# 9. DEDUPLICATE REFUNDS
# =====================================================

print("Deduplicating refunds...")

refunds, refund_duplicates = deduplicate(
    refunds_raw,
    "order_id"
)

audit["refund_duplicates_removed"] = refund_duplicates


# =====================================================
# 10. VALIDATE DUPLICATE RECONCILIATION
# =====================================================

# =====================================================
# 10. VALIDATE DUPLICATE RECONCILIATION
# =====================================================

audit["cancelled_duplicates_removed"] = int(
    cancelled_raw.duplicated("order_id").sum()
)

audit["test_duplicate_rows_removed"] = (
    audit["duplicate_test_rows"]
)

audit["duplicates_removed_after_test_filter"] = (
    audit["delivered_duplicates_removed"]
    + audit["refund_duplicates_removed"]
    + audit["cancelled_duplicates_removed"]
)

audit["duplicate_reconciliation_total"] = (
    audit["duplicates_removed_after_test_filter"]
    + audit["test_duplicate_rows_removed"]
)

if (
    audit["duplicate_reconciliation_total"]
    != audit["total_raw_duplicate_rows"]
):
    raise ValueError(
        "Duplicate reconciliation failed!"
    )


# =====================================================
# 11. CONVERT TIMESTAMPS TO IST
# =====================================================

print("Converting timestamps to IST...")

delivered["created_at"] = delivered["created_at"].apply(
    convert_to_ist
)

refunds["created_at"] = refunds["created_at"].apply(
    convert_to_ist
)


# =====================================================
# 12. LINK REFUNDS TO ORIGINAL ORDERS
# =====================================================

print("Linking refunds to original orders...")

refunds["original_order_id"] = (
    refunds["order_id"]
    .str.replace(r"-R$", "", regex=True)
)

original_orders = delivered[
    [
        "order_id",
        "customer_id",
        "city",
        "store_id",
        "created_at"
    ]
].copy()

refunds = refunds.merge(
    original_orders,
    left_on="original_order_id",
    right_on="order_id",
    how="left",
    suffixes=("_refund", "_original"),
    validate="one_to_one"
)

audit["unmatched_refunds"] = int(
    refunds["customer_id_original"].isna().sum()
)

if audit["unmatched_refunds"] != 0:

    raise ValueError(
        "Some refunds do not match delivered orders!"
    )

audit["refund_customer_mismatches"] = int(
    (
        refunds["customer_id_refund"]
        != refunds["customer_id_original"]
    ).sum()
)

if audit["refund_customer_mismatches"] != 0:

    raise ValueError(
        "Refund customer IDs do not match original orders!"
    )

refunds["original_order_id"] = refunds["order_id_original"]

refunds["original_city"] = refunds["city_original"]

refunds["original_created_at"] = refunds["created_at_original"]


# =====================================================
# 13. ADD TIME FEATURES
# =====================================================

print("Creating time features...")

delivered["hour"] = delivered["created_at"].dt.hour

delivered["date"] = delivered["created_at"].dt.date

delivered["period"] = delivered["hour"].apply(
    lambda h: "Night" if 0 <= h < 4 else "Day"
)

delivered["since_launch"] = (
    delivered["created_at"] >= LAUNCH_DATE
)


# =====================================================
# 14. REFUND VALIDATION
# =====================================================

if (refunds["gmv"] >= 0).any():

    raise ValueError(
        "Non-negative refund GMV found!"
    )

audit["refund_amount_total"] = round(
    refunds["gmv"].sum(),
    2
)


# =====================================================
# 15. FINAL DATA VALIDATION
# =====================================================

print("Running final validation...")

assert delivered["order_id"].is_unique

assert refunds["order_id_refund"].is_unique

assert delivered["is_test"].sum() == 0

assert refunds["is_test"].sum() == 0

assert delivered["city"].notna().all()

assert refunds["original_city"].notna().all()

assert delivered["created_at"].notna().all()

assert refunds["original_created_at"].notna().all()


# =====================================================
# 16. FINAL AUDIT SUMMARY
# =====================================================

audit["clean_delivered_orders"] = len(delivered)

audit["clean_refunds"] = len(refunds)

audit["clean_cities"] = sorted(
    delivered["city"].unique().tolist()
)

audit["cancelled_rows_excluded"] = len(cancelled_raw)

audit["final_duplicate_delivered_orders"] = int(
    delivered["order_id"].duplicated().sum()
)

audit["final_duplicate_refunds"] = int(
    refunds["order_id_refund"].duplicated().sum()
)


# =====================================================
# 17. SAVE PROCESSED DATA
# =====================================================

print("Saving processed datasets...")

delivered.to_csv(
    OUTPUT_DIR / "orders_clean.csv",
    index=False
)

refunds.to_csv(
    OUTPUT_DIR / "refunds_clean.csv",
    index=False
)

customers.to_csv(
    OUTPUT_DIR / "customers_clean.csv",
    index=False
)

stores.to_csv(
    OUTPUT_DIR / "stores_clean.csv",
    index=False
)

riders.to_csv(
    OUTPUT_DIR / "riders_clean.csv",
    index=False
)

with open(
    OUTPUT_DIR / "data_quality_audit.json",
    "w"
) as file:

    json.dump(
        audit,
        file,
        indent=4,
        default=str
    )


# =====================================================
# 18. PRINT FINAL RESULTS
# =====================================================

print("\n======================================")
print("       ZIPPTO DATA CLEANING")
print("======================================")

for key, value in audit.items():

    print(f"{key}: {value}")

print("\n======================================")
print("DATA CLEANING COMPLETED SUCCESSFULLY")
print("======================================")

print("\nProcessed files saved in:", OUTPUT_DIR)