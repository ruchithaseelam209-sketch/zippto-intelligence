from pathlib import Path
import json
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "data/processed/orders_clean.csv"
REPORTS = ROOT / "reports"

df = pd.read_csv(SOURCE)

df = df[
    (df["since_launch"] == True)
    & (df["status"] == "DELIVERED")
    & (df["is_test"] == False)
].copy()

df["gmv"] = pd.to_numeric(df["gmv"], errors="coerce")

night = df[df["period"].str.lower() == "night"]
day = df[df["period"].str.lower() == "day"]

night_users = set(night["customer_id"].dropna())
day_users = set(day["customer_id"].dropna())
cross_users = night_users & day_users

day_from_night = day[day["customer_id"].isin(night_users)]

city_rows = []

for city_name in sorted(night["city"].dropna().unique()):
    city_night = night[night["city"] == city_name]
    city_night_users = set(city_night["customer_id"].dropna())
    city_day = day[
        (day["city"] == city_name)
        & (day["customer_id"].isin(city_night_users))
    ]
    city_cross_users = set(city_day["customer_id"].dropna())

    city_rows.append({
        "city": city_name,
        "night_users": len(city_night_users),
        "night_users_also_day": len(city_cross_users),
        "cross_period_pct": round(
            100 * len(city_cross_users) / len(city_night_users), 2
        ) if city_night_users else 0,
        "daytime_orders_from_night_users": len(city_day),
        "daytime_gmv_from_night_users": round(
            float(city_day["gmv"].sum()), 2
        )
    })

multi_city_customers = int(
    (df.groupby("customer_id")["city"].nunique() > 1).sum()
)

results = {
    "definition": (
        "Night user: customer with at least one delivered, non-test, "
        "post-launch order in the Night period."
    ),
    "source": "data/processed/orders_clean.csv",
    "overall": {
        "post_launch_delivered_orders": len(df),
        "night_orders": len(night),
        "day_orders": len(day),
        "night_users": len(night_users),
        "night_users_also_ordering_day": len(cross_users),
        "cross_period_user_pct": round(
            100 * len(cross_users) / len(night_users), 2
        ) if night_users else 0,
        "daytime_orders_from_night_users": len(day_from_night),
        "daytime_gmv_from_night_users": round(
            float(day_from_night["gmv"].sum()), 2
        ),
        "daytime_orders_per_night_user": round(
            len(day_from_night) / len(night_users), 4
        ) if night_users else 0,
        "daytime_orders_per_cross_period_user": round(
            len(day_from_night) / len(cross_users), 4
        ) if cross_users else 0
    },
    "city": city_rows,
    "validation": {
        "customers_in_multiple_cities": multi_city_customers,
        "city_night_users_reconcile": sum(
            x["night_users"] for x in city_rows
        ) == len(night_users),
        "city_cross_period_users_reconcile": sum(
            x["night_users_also_day"] for x in city_rows
        ) == len(cross_users),
        "daytime_orders_do_not_exceed_all_day_orders": (
            len(day_from_night) <= len(day)
        )
    },
    "interpretation_caution": (
        "Daytime GMV from night users is descriptive cross-period activity. "
        "It is not incremental GMV caused by night operations."
    )
}

if multi_city_customers != 0:
    raise SystemExit("Customer city consistency validation failed.")

if (
    results["validation"]["customers_in_multiple_cities"] != 0
    or not results["validation"]["city_night_users_reconcile"]
    or not results["validation"]["city_cross_period_users_reconcile"]
    or not results["validation"]["daytime_orders_do_not_exceed_all_day_orders"]
):
    raise SystemExit("Bonus analysis validation failed.")

REPORTS.mkdir(exist_ok=True)

json_path = REPORTS / "night_user_daytime_analysis.json"
md_path = REPORTS / "night_user_daytime_analysis.md"

json_path.write_text(
    json.dumps(results, indent=2, ensure_ascii=False),
    encoding="utf-8"
)

o = results["overall"]

lines = [
    "# Night Users' Daytime Ordering Analysis",
    "",
    "## Definition and methodology",
    "",
    results["definition"],
    "",
    "The analysis includes delivered, non-test orders after launch. "
    "The period classification uses the cleaned dataset's IST-based "
    "Night and Day labels.",
    "",
    "## Overall results",
    "",
    "| Metric | Result |",
    "|---|---:|",
    f"| Post-launch delivered orders | {o['post_launch_delivered_orders']:,} |",
    f"| Night orders | {o['night_orders']:,} |",
    f"| Day orders | {o['day_orders']:,} |",
    f"| Distinct night users | {o['night_users']:,} |",
    f"| Night users also ordering during day | {o['night_users_also_ordering_day']:,} |",
    f"| Cross-period users | {o['cross_period_user_pct']:.2f}% |",
    f"| Daytime orders from night users | {o['daytime_orders_from_night_users']:,} |",
    f"| Daytime GMV from night users | \u20b9{o['daytime_gmv_from_night_users']:,.2f} |",
    f"| Daytime orders per night user | {o['daytime_orders_per_night_user']:.4f} |",
    f"| Daytime orders per cross-period user | {o['daytime_orders_per_cross_period_user']:.4f} |",
    "",
    "## City-wise results",
    "",
    "| City | Night users | Also order during day | Cross-period % | Daytime orders | Daytime GMV |",
    "|---|---:|---:|---:|---:|---:|"
]

for x in city_rows:
    lines.append(
        f"| {x['city']} | {x['night_users']:,} "
        f"| {x['night_users_also_day']:,} "
        f"| {x['cross_period_pct']:.2f}% "
        f"| {x['daytime_orders_from_night_users']:,} "
        f"| \u20b9{x['daytime_gmv_from_night_users']:,.2f} |"
    )

lines += [
    "",
    "## Business interpretation",
    "",
    f"{o['cross_period_user_pct']:.2f}% of customers with night orders "
    "also placed daytime orders. Night customers therefore have "
    "substantial cross-period engagement.",
    "",
    "## Interpretation caution",
    "",
    results["interpretation_caution"],
    "",
    "## Validation",
    "",
    f"- Customers appearing in multiple cities: {multi_city_customers}",
    "- City-level night-user totals reconcile with the overall total.",
    "- City-level cross-period-user totals reconcile with the overall total.",
    "- Daytime orders attributed to night users do not exceed all daytime orders."
]

md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

print("BONUS ANALYSIS COMPLETE")
print("JSON:", json_path)
print("Markdown:", md_path)
print("Night users:", len(night_users))
print("Cross-period users:", len(cross_users))
print("Cross-period percentage:", o["cross_period_user_pct"])
print("Daytime GMV:", o["daytime_gmv_from_night_users"])
print("Validation:", results["validation"])
