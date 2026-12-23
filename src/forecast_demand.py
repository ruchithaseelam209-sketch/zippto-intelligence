import json
from pathlib import Path

import numpy as np
import pandas as pd


ROOT = Path(__file__).resolve().parent.parent
DATA_FILE = ROOT / "data" / "processed" / "orders_clean.csv"
JSON_FILE = ROOT / "reports" / "four_week_demand_forecast.json"
MD_FILE = ROOT / "reports" / "four_week_demand_forecast.md"

LAUNCH = pd.Timestamp("2026-09-28", tz="Asia/Kolkata")
FORECAST_WEEKS = 4
TRAIN_WEEKS = 6

SELECTED_MODELS = {
    "Bengaluru": "linear_trend",
    "Gurugram": "historical_average",
    "Hyderabad": "historical_average",
    "Mumbai": "linear_trend",
}


def calculate_model(values, model_name, future_steps=4):
    values = np.asarray(values, dtype=float)
    x = np.arange(len(values), dtype=float)
    future_x = np.arange(
        len(values), len(values) + future_steps, dtype=float
    )

    if model_name == "linear_trend":
        slope, intercept = np.polyfit(x, values, 1)
        fitted = intercept + slope * x
        predictions = intercept + slope * future_x

        degrees_freedom = len(values) - 2
        if degrees_freedom <= 0:
            raise ValueError("Insufficient observations for trend model.")

        residual_sd = np.sqrt(
            np.sum((values - fitted) ** 2) / degrees_freedom
        )

        leverage = (
            1 / len(values)
            + (future_x - x.mean()) ** 2
            / np.sum((x - x.mean()) ** 2)
        )

        t_critical = 2.447 if degrees_freedom == 6 else 2.0

    elif model_name == "historical_average":
        fitted = np.repeat(values.mean(), len(values))
        predictions = np.repeat(values.mean(), future_steps)

        degrees_freedom = len(values) - 1
        residual_sd = np.sqrt(
            np.sum((values - fitted) ** 2) / degrees_freedom
        )

        leverage = np.repeat(1 / len(values), future_steps)
        t_critical = 2.571 if degrees_freedom == 7 else 2.0

    else:
        raise ValueError(f"Unknown model: {model_name}")

    margin = t_critical * residual_sd * np.sqrt(1 + leverage)

    lower = np.maximum(0, predictions - margin)
    upper = predictions + margin

    return {
        "predictions": predictions,
        "fitted": fitted,
        "residual_sd": residual_sd,
        "lower": lower,
        "upper": upper,
    }


def evaluate_models(values):
    train = np.asarray(values[:TRAIN_WEEKS], dtype=float)
    actual = np.asarray(values[TRAIN_WEEKS:], dtype=float)

    results = {}

    for model_name in ["historical_average", "linear_trend"]:
        result = calculate_model(
            train, model_name, len(actual)
        )

        predictions = result["predictions"]

        mae = float(np.mean(np.abs(actual - predictions)))
        mape = float(
            np.mean(np.abs((actual - predictions) / actual)) * 100
        )

        results[model_name] = {
            "mae": round(mae, 4),
            "mape_percent": round(mape, 4),
            "predictions": np.round(predictions, 2).tolist(),
        }

    return results


def main():
    if not DATA_FILE.exists():
        raise FileNotFoundError(DATA_FILE)

    df = pd.read_csv(DATA_FILE)

    required = {
        "created_at", "city", "status", "is_test"
    }

    if not required.issubset(df.columns):
        raise ValueError("Required source columns are missing.")

    df["created_at"] = pd.to_datetime(
        df["created_at"], utc=True
    ).dt.tz_convert("Asia/Kolkata")

    df = df[
        (df["created_at"] >= LAUNCH)
        & (~df["is_test"].astype(bool))
        & (df["status"] == "DELIVERED")
    ].copy()

    df["week_start"] = (
        df["created_at"].dt.tz_localize(None)
        .dt.to_period("W-SUN").dt.start_time
    )

    weekly = (
        df.groupby(["week_start", "city"])
        .size()
        .unstack(fill_value=0)
        .sort_index()
    )

    if len(weekly) != 8:
        raise ValueError(
            f"Expected 8 historical weeks; found {len(weekly)}."
        )

    if set(weekly.columns) != set(SELECTED_MODELS):
        raise ValueError("Unexpected city coverage.")

    if weekly.isna().any().any():
        raise ValueError("Missing city-week observations.")

    if (weekly <= 0).any().any():
        raise ValueError("Non-positive weekly demand detected.")

    gaps = weekly.index.to_series().diff().dropna()
    if not gaps.eq(pd.Timedelta(days=7)).all():
        raise ValueError("Missing or irregular historical weeks.")

    model_validation = {}
    city_results = {}

    forecast_dates = pd.date_range(
        start=weekly.index[-1] + pd.Timedelta(days=7),
        periods=FORECAST_WEEKS,
        freq="7D",
    )

    forecast_rows = []

    for city, model_name in SELECTED_MODELS.items():
        values = weekly[city].to_numpy(dtype=float)

        model_validation[city] = evaluate_models(values)

        result = calculate_model(
            values, model_name, FORECAST_WEEKS
        )

        predictions = result["predictions"]
        lower = result["lower"]
        upper = result["upper"]

        city_results[city] = {
            "selected_model": model_name,
            "residual_standard_deviation": round(
                float(result["residual_sd"]), 4
            ),
            "weekly_forecast": [],
        }

        for i, date in enumerate(forecast_dates):
            point = max(0, int(round(predictions[i])))
            low = max(0, int(round(lower[i])))
            high = max(point, int(round(upper[i])))

            city_results[city]["weekly_forecast"].append({
                "week_start": date.strftime("%Y-%m-%d"),
                "forecast_orders": point,
                "lower_95": low,
                "upper_95": high,
            })

    for i, date in enumerate(forecast_dates):
        city_values = {
            city: city_results[city]["weekly_forecast"][i][
                "forecast_orders"
            ]
            for city in SELECTED_MODELS
        }

        forecast_rows.append({
            "week_start": date.strftime("%Y-%m-%d"),
            "city_forecasts": city_values,
            "total_forecast": sum(city_values.values()),
        })

    result = {
        "title": "Zippto Four-Week Demand Forecast",
        "forecast_start": forecast_dates[0].strftime("%Y-%m-%d"),
        "forecast_end": forecast_dates[-1].strftime("%Y-%m-%d"),
        "historical_weeks": len(weekly),
        "training_weeks": TRAIN_WEEKS,
        "holdout_weeks": len(weekly) - TRAIN_WEEKS,
        "historical_orders": int(len(df)),
        "weekly_history": [
            {
                "week_start": date.strftime("%Y-%m-%d"),
                **{
                    city: int(weekly.loc[date, city])
                    for city in SELECTED_MODELS
                },
                "total": int(weekly.loc[date].sum()),
            }
            for date in weekly.index
        ],
        "model_validation": model_validation,
        "city_forecasts": city_results,
        "weekly_forecasts": forecast_rows,
        "four_week_total": sum(
            row["total_forecast"] for row in forecast_rows
        ),
        "methodology": (
            "City-level model selection uses a six-week training "
            "period and two-week holdout comparison. Bengaluru and "
            "Mumbai use linear trends; Gurugram and Hyderabad use "
            "historical averages. Approximate model-conditional "
            "95% prediction intervals are calculated from residual "
            "variation. Only eight historical weeks are available."
        ),
        "limitations": [
            "Only eight post-launch weekly observations are available.",
            "Two holdout weeks provide limited model-selection evidence.",
            "Intervals rely on approximate residual assumptions.",
            "No seasonal or holiday effects are estimated.",
            "Forecasts assume recent operating conditions continue.",
            "Total forecast is the sum of city point forecasts; "
            "city interval endpoints must not be added as a total interval.",
        ],
    }

    # Reconciliation checks
    assert result["historical_orders"] == 173726
    assert result["four_week_total"] > 0

    for row in forecast_rows:
        assert row["total_forecast"] == sum(
            row["city_forecasts"].values()
        )

    for city, details in city_results.items():
        for item in details["weekly_forecast"]:
            assert 0 <= item["lower_95"] <= item["forecast_orders"]
            assert item["upper_95"] >= item["forecast_orders"]

    JSON_FILE.parent.mkdir(parents=True, exist_ok=True)

    JSON_FILE.write_text(
        json.dumps(result, indent=2, ensure_ascii=False),
        encoding="utf-8",
    )

    lines = [
        "# Zippto Four-Week Demand Forecast",
        "",
        f"**Forecast period:** {result['forecast_start']} to "
        f"{result['forecast_end']}",
        "",
        "## Executive Summary",
        "",
        f"**Four-week forecast:** "
        f"{result['four_week_total']:,} orders",
        "",
        "## Weekly Forecast",
        "",
        "| Week | Bengaluru | Gurugram | Hyderabad | Mumbai | Total |",
        "|---|---:|---:|---:|---:|---:|",
    ]

    for row in forecast_rows:
        cities = row["city_forecasts"]
        lines.append(
            f"| {row['week_start']} | "
            f"{cities['Bengaluru']:,} | "
            f"{cities['Gurugram']:,} | "
            f"{cities['Hyderabad']:,} | "
            f"{cities['Mumbai']:,} | "
            f"{row['total_forecast']:,} |"
        )

    lines += [
        "",
        "## City Forecasts and Approximate 95% Prediction Intervals",
        "",
        "| City | Selected model | Week | Forecast | Lower | Upper |",
        "|---|---|---|---:|---:|---:|",
    ]

    for city, details in city_results.items():
        for item in details["weekly_forecast"]:
            lines.append(
                f"| {city} | {details['selected_model']} | "
                f"{item['week_start']} | "
                f"{item['forecast_orders']:,} | "
                f"{item['lower_95']:,} | "
                f"{item['upper_95']:,} |"
            )

    lines += [
        "",
        "## Holdout Model Validation",
        "",
        "Six weeks were used for training and the final two weeks "
        "for holdout evaluation.",
        "",
        "| City | Model | MAE | MAPE |",
        "|---|---|---:|---:|",
    ]

    for city, models in model_validation.items():
        for model, metrics in models.items():
            lines.append(
                f"| {city} | {model} | "
                f"{metrics['mae']:.2f} | "
                f"{metrics['mape_percent']:.3f}% |"
            )

    lines += [
        "",
        "## Methodology",
        "",
        result["methodology"],
        "",
        "## Limitations and Interpretation",
        "",
    ]

    lines.extend(f"- {item}" for item in result["limitations"])

    lines += [
        "",
        "These forecasts are directional planning estimates, "
        "not guaranteed demand outcomes.",
        "",
    ]

    MD_FILE.write_text("\n".join(lines), encoding="utf-8")

    print("FOUR-WEEK FORECAST COMPLETE")
    print("JSON:", JSON_FILE)
    print("Markdown:", MD_FILE)
    print("Forecast orders:", result["four_week_total"])
    print("Historical orders:", result["historical_orders"])
    print("Validation: ALL CHECKS PASSED")


if __name__ == "__main__":
    main()
