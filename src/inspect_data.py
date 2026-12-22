import pandas as pd
from pathlib import Path

# =====================================================
# 1. LOCATE DATASET
# =====================================================

BASE_DIR = Path(__file__).resolve().parents[1]
DATA_DIR = BASE_DIR / "data"

files = [
    "orders.csv",
    "customers.csv",
    "stores.csv",
    "riders.csv",
    "experiment_assignment.csv",
    "cost_rider_by_hour.csv"
]


# =====================================================
# 2. GENERAL DATASET INSPECTION
# =====================================================

for file in files:

    print("\n" + "=" * 60)
    print("FILE:", file)
    print("=" * 60)

    df = pd.read_csv(DATA_DIR / file, low_memory=False)

    print("Rows:", df.shape[0])
    print("Columns:", df.shape[1])

    print("\nColumn Names:")
    print(df.columns.tolist())

    print("\nMissing Values:")
    print(df.isnull().sum())

    print("\nDuplicate Rows:", df.duplicated().sum())


print("\nDataset inspection completed!")


# =====================================================
# 3. LOAD ORDERS DATA
# =====================================================

orders = pd.read_csv(
    DATA_DIR / "orders.csv",
    low_memory=False
)


# =====================================================
# 4. ADDITIONAL ORDER ANALYSIS
# =====================================================

print("\n" + "=" * 60)
print("ADDITIONAL ORDER ANALYSIS")
print("=" * 60)

print("\nOrder Status Counts:")
print(orders["status"].value_counts(dropna=False))

print("\nCity Counts:")
print(orders["city"].value_counts(dropna=False))

print("\nTest Orders:")
print(orders["is_test"].value_counts(dropna=False))

print("\nDuplicate Order IDs:")
print(orders["order_id"].duplicated().sum())

print("\nUnique Source Systems:")
print(orders["source_system"].value_counts(dropna=False))

print("\nDate Range:")
print(orders["created_at"].min())
print(orders["created_at"].max())


# =====================================================
# 5. DUPLICATE ORDER ID ANALYSIS
# =====================================================

print("\n" + "=" * 60)
print("DUPLICATE ORDER ID ANALYSIS")
print("=" * 60)

duplicate_orders = orders[
    orders["order_id"].duplicated(keep=False)
].sort_values("order_id")

print(
    "Rows belonging to duplicate order IDs:",
    len(duplicate_orders)
)

print(
    "Number of duplicate order IDs:",
    duplicate_orders["order_id"].nunique()
)

print("\nFirst 20 duplicate records:")

print(
    duplicate_orders[
        [
            "order_id",
            "customer_id",
            "city",
            "status",
            "gmv",
            "created_at",
            "source_system"
        ]
    ].head(20).to_string(index=False)
)

print("\nStatus distribution among duplicate IDs:")
print(duplicate_orders["status"].value_counts())

print("\nSource system distribution among duplicate IDs:")
print(duplicate_orders["source_system"].value_counts())


# =====================================================
# 6. TIMESTAMP NORMALIZATION FOR COMPARISON
# =====================================================

print("\n" + "=" * 60)
print("DUPLICATE ORDER COMPARISON")
print("=" * 60)

raw_time = orders["created_at"].astype(str)

is_utc = raw_time.str.endswith("Z")

orders["normalized_time"] = pd.Series(
    pd.NaT,
    index=orders.index,
    dtype="datetime64[ns, UTC]"
)

# Convert UTC timestamps
orders.loc[is_utc, "normalized_time"] = pd.to_datetime(
    raw_time[is_utc],
    utc=True
)

# Convert app timestamps from IST to UTC
orders.loc[~is_utc, "normalized_time"] = (
    pd.to_datetime(raw_time[~is_utc])
    .dt.tz_localize("Asia/Kolkata")
    .dt.tz_convert("UTC")
)

duplicate_orders = orders[
    orders["order_id"].duplicated(keep=False)
]

columns_to_check = [
    "customer_id",
    "store_id",
    "rider_id",
    "status",
    "gmv",
    "discount",
    "delivery_fee",
    "promised_minutes",
    "delivered_minutes",
    "normalized_time"
]

comparison = duplicate_orders.groupby("order_id").agg(
    {column: "nunique" for column in columns_to_check}
)

print("\nNumber of duplicate order IDs:", len(comparison))

print(
    "\nOrders with matching customer IDs:",
    (comparison["customer_id"] == 1).sum()
)

print(
    "Orders with matching GMV:",
    (comparison["gmv"] == 1).sum()
)

print(
    "Orders with matching normalized timestamps:",
    (comparison["normalized_time"] == 1).sum()
)

print("\nOrders with different values:")
print((comparison > 1).sum())


# =====================================================
# 7. TIMESTAMP FORMAT ANALYSIS
# =====================================================

print("\n" + "=" * 60)
print("TIMESTAMP ANALYSIS")
print("=" * 60)

raw_time = orders["created_at"].astype(str)

print("\nTimestamp formats:")

print(
    "UTC timestamps:",
    raw_time.str.endswith("Z").sum()
)

print(
    "IST timestamps:",
    (~raw_time.str.endswith("Z")).sum()
)

print("\nTimestamp counts by source system:")

print(
    orders.assign(
        timestamp_type=raw_time.str.endswith("Z").map({
            True: "UTC",
            False: "IST"
        })
    ).groupby(
        ["source_system", "timestamp_type"]
    ).size()
)


# =====================================================
# 8. REFUND AND NEGATIVE GMV ANALYSIS
# =====================================================

print("\n" + "=" * 60)
print("REFUND ANALYSIS")
print("=" * 60)

print("\nStatus-wise GMV:")

print(
    orders.groupby("status")["gmv"]
    .agg(["count", "sum", "min", "max"])
)

print("\nNegative GMV rows:")
print((orders["gmv"] < 0).sum())

print("\nNegative GMV by status:")

print(
    orders[orders["gmv"] < 0]["status"]
    .value_counts()
)

print("\nRefunded records with positive GMV:")

print(
    (
        (orders["status"] == "REFUNDED")
        & (orders["gmv"] > 0)
    ).sum()
)

print("\nRefunded records with negative GMV:")

print(
    (
        (orders["status"] == "REFUNDED")
        & (orders["gmv"] < 0)
    ).sum()
)

print("\nRefund analysis completed!")


# =====================================================
# 9. FINAL MESSAGE
# =====================================================

print("\n" + "=" * 60)
print("COMPLETE DATASET PROFILING FINISHED")
print("=" * 60)
# =====================================================
# 10. DUPLICATE RECORD CONFLICT ANALYSIS
# =====================================================

print("\n" + "=" * 60)
print("DUPLICATE RECORD CONFLICT ANALYSIS")
print("=" * 60)

duplicate_orders = orders[
    orders["order_id"].duplicated(keep=False)
].copy()

columns_to_check = [
    "customer_id",
    "store_id",
    "rider_id",
    "status",
    "gmv",
    "discount",
    "delivery_fee",
    "promo_code",
    "promised_minutes",
    "delivered_minutes",
    "is_test",
    "normalized_time"
]

duplicate_comparison = duplicate_orders.groupby(
    "order_id"
)[columns_to_check].nunique(dropna=False)

print("\nNumber of duplicate order IDs:")
print(len(duplicate_comparison))

print("\nNumber of IDs with conflicting values per column:")

print(
    (duplicate_comparison > 1).sum()
)

print("\nDuplicate IDs with conflicting values:")

conflicts = duplicate_comparison[
    (duplicate_comparison > 1).any(axis=1)
]

print("Conflicting order IDs:", len(conflicts))

print("\n" + "=" * 60)
print("TEST ORDER ANALYSIS")
print("=" * 60)

print("\nTest orders by status:")

print(
    orders[orders["is_test"] == True]["status"]
    .value_counts()
)

print("\nTest orders by source system:")

print(
    orders[orders["is_test"] == True]["source_system"]
    .value_counts()
)

print("\nTest order count:", orders["is_test"].sum())

print("\nFinal verification completed!")
# =====================================================
# 11. CITY STANDARDIZATION ANALYSIS
# =====================================================

print("\n" + "=" * 60)
print("CITY STANDARDIZATION ANALYSIS")
print("=" * 60)

city_files = [
    "orders.csv",
    "customers.csv",
    "stores.csv",
    "riders.csv"
]

for file in city_files:

    df = pd.read_csv(DATA_DIR / file, low_memory=False)

    print("\nFile:", file)

    print("\nCity values:")

    print(df["city"].value_counts(dropna=False))


print("\nCity analysis completed!")