from pathlib import Path
import json
import re


ROOT = Path(__file__).resolve().parent.parent
REPORTS = ROOT / "reports"

SOURCE_FILES = {
    "business": REPORTS / "business_results.json",
    "daytime": REPORTS / "night_user_daytime_analysis.json",
    "forecast": REPORTS / "four_week_demand_forecast.json",
    "audit": ROOT / "data" / "processed" / "data_quality_audit.json",
}

CITIES = {
    "bengaluru": "Bengaluru",
    "bangalore": "Bengaluru",
    "gurugram": "Gurugram",
    "gurgaon": "Gurugram",
    "hyderabad": "Hyderabad",
    "mumbai": "Mumbai",
}


def load_sources():
    """Load the validated project reports."""
    sources = {}

    for name, path in SOURCE_FILES.items():
        if not path.exists():
            raise FileNotFoundError(f"Required report missing: {path}")

        with path.open("r", encoding="utf-8") as file:
            sources[name] = json.load(file)

    return sources


def money(value):
    return f"₹{value:,.2f}"


def number(value):
    return f"{value:,.0f}"


def find_city(question):
    text = question.lower()

    for alias, city in CITIES.items():
        if re.search(r"\b" + re.escape(alias) + r"\b", text):
            return city

    return None


def result(answer, evidence, source, category):
    return {
        "answer": answer,
        "evidence": evidence,
        "source": source,
        "category": category,
        "supported": True,
    }


def resolve_follow_up_question(question, previous_question=None):
    """
    Resolve short conversational follow-ups using the previous user question.
    Independent questions are left unchanged.
    """
    if not isinstance(question, str):
        return question

    if not previous_question or not isinstance(previous_question, str):
        return question

    normalized = " ".join(question.lower().strip().split())

    follow_up_phrases = {
        "why", "why?", "how so", "how so?",
        "explain more", "explain more please",
        "tell me more", "more details",
        "can you elaborate", "elaborate",
        "what does that mean", "what does this mean",
        "give me more details"
    }

    is_follow_up = (
        normalized in follow_up_phrases
        or normalized.startswith((
            "what about ",
            "how about ",
            "and ",
            "then what about "
        ))
    )

    if is_follow_up:
        return f"{question} {previous_question}"

    return question


def answer_question(question, sources=None):
    """
    Answer supported business questions using validated report values.

    Returns a dictionary containing the answer, evidence and source.
    """
    if not isinstance(question, str) or not question.strip():
        return {
            "answer": "Please enter a business question.",
            "evidence": [],
            "source": None,
            "category": "input",
            "supported": False,
        }

    if sources is None:
        sources = load_sources()

    q = question.lower().strip()

    business = sources["business"]
    answers = business["business_answers"]
    experiment = business["experiment_analysis"]
    comparison = experiment["treatment_vs_control"]
    daytime = sources["daytime"]["overall"]
    forecast = sources["forecast"]

    city = find_city(q)

    # DATA METHODOLOGY AND ASSISTANT CAPABILITIES
    if any(term in q for term in [
        "how does your data work", "how does the data work",
        "how do you work", "how does this work",
        "explain your methodology", "your methodology",
        "data methodology", "data sources", "where does your data",
        "how was the data collected",
        "how do you calculate", "how are metrics calculated",
        "how is the data processed", "what data do you use",
        "what reports do you use", "how does this assistant work"
    ]):
        audit = sources["audit"]

        return result(
            "Zippto Intelligence is an evidence-grounded deterministic "
            "analytics assistant. It reads four validated project reports: "
            "business_results.json, night_user_daytime_analysis.json, "
            "four_week_demand_forecast.json and data_quality_audit.json. "
            "The underlying analysis covers 28 September 2026 to "
            "22 November 2026, using Asia/Kolkata as the business timezone. "
            "The data pipeline audits test records, duplicate orders, "
            "cancelled orders and mixed timestamp conventions before "
            "business metrics are calculated. The assistant retrieves "
            "reported results rather than generating or guessing figures. "
            "It is deterministic, not a live LLM, and does not automatically "
            "recalculate answers when dashboard filters change.",
            [
                f"Raw order rows: {number(audit['raw_order_rows'])}",
                f"Test rows removed: {number(audit['test_rows_removed'])}",
                f"Cancelled rows excluded: {number(audit['cancelled_rows_excluded'])}",
                f"Duplicate order rows removed: "
                f"{number(answers['Q10_duplicate_rows_removed'])}",
                f"UTC timestamp rows audited: "
                f"{number(answers['Q11_UTC_timestamp_rows'])}",
                f"Clean delivered orders: "
                f"{number(answers['Q1_clean_delivered_orders'])}",
                "Timezone: Asia/Kolkata",
                "Analysis period: 2026-09-28 to 2026-11-22",
                "Assistant type: deterministic, report-grounded analytics"
            ],
            "data_quality_audit.json; business_results.json; "
            "night_user_daytime_analysis.json; "
            "four_week_demand_forecast.json",
            "methodology",
        )

    # DATA CLEANING EXPLANATION
    if any(term in q for term in [
        "cleaning process", "data cleaning", "cleaning pipeline",
        "how was data cleaned", "how was the data cleaned",
        "how did you clean",
        "data preparation", "data preprocessing"
    ]):
        audit = sources["audit"]

        return result(
            "The data-quality pipeline audited and removed test records, "
            "excluded cancelled orders, removed duplicate order records "
            "and handled mixed timestamp conventions. The resulting "
            "delivered-order dataset contains 316,981 clean delivered "
            "orders. Refund records were handled separately for refund "
            "sensitivity analysis.",
            [
                f"Raw rows: {number(audit['raw_order_rows'])}",
                f"Test rows removed: {number(audit['test_rows_removed'])}",
                f"Cancelled rows excluded: {number(audit['cancelled_rows_excluded'])}",
                f"Duplicate order rows removed: "
                f"{number(answers['Q10_duplicate_rows_removed'])}",
                f"Clean delivered orders: "
                f"{number(answers['Q1_clean_delivered_orders'])}",
                f"UTC timestamp rows: "
                f"{number(answers['Q11_UTC_timestamp_rows'])}"
            ],
            "data_quality_audit.json; business_results.json",
            "data_cleaning",
        )

    # CITY RANKING: BEST / WORST / FULL NIGHT CONTRIBUTION
    city_values = answers["Q7_city_night_fully_loaded_contribution_per_order"]

    if (
        any(word in q for word in [
            "which city", "what city", "city has", "city with",
            "rank the cities", "rank cities", "ranking of cities",
            "most profitable", "best performing city",
            "top performing city", "most profitable city",
            "best city", "top city"
        ])
        and any(word in q for word in [
            "worst", "lowest", "best", "highest", "rank",
            "most", "top", "performing", "profitable"
        ])
        and any(word in q for word in ["night", "contribution", "profit", "margin"])
    ):
        worst_city = min(city_values, key=city_values.get)
        best_city = max(city_values, key=city_values.get)

        if any(word in q for word in ["best", "highest"]):
            ordered = sorted(
                city_values.items(), key=lambda item: item[1], reverse=True
            )
            answer_text = (
                f"{best_city} has the strongest night fully-loaded contribution "
                f"at {money(city_values[best_city])} per order."
            )
        elif any(word in q for word in ["worst", "lowest"]):
            ordered = sorted(city_values.items(), key=lambda item: item[1])
            answer_text = (
                f"{worst_city} has the weakest night fully-loaded contribution "
                f"at {money(city_values[worst_city])} per order."
            )
        else:
            ordered = sorted(
                city_values.items(), key=lambda item: item[1], reverse=True
            )
            answer_text = "Night city contribution ranking, strongest to weakest."

        return result(
            answer_text,
            [
                f"{name}: {money(value)} per order"
                for name, value in ordered
            ],
            "business_results.json ? business_answers Q7_city_night_fully_loaded_contribution_per_order",
            "city_ranking",
        )

    # NIGHT DELIVERY BENEFITS ? BALANCED, EVIDENCE-BASED RESPONSE
    if any(term in q for term in [
        "benefits of night delivery",
        "benefit of night delivery",
        "advantages of night delivery",
        "advantage of night delivery",
        "positive impact of night delivery",
        "what is good about night delivery",
        "why night delivery",
        "benefits of night operations",
        "benefit of night operations",
        "advantages of night operations",
        "advantage of night operations",
        "benefits of operating at night",
        "advantages of operating at night",
        "benefits of night service",
        "why operate at night",
        "why run night operations",
        "positive impact of night operations"
    ]):
        return result(
            "Night delivery shows useful service and customer-engagement "
            "signals, but it is not profitable on a fully-loaded basis. "
            "Night on-time performance is higher than daytime performance, "
            "and most night customers also place daytime orders. However, "
            "night average order value is lower and fully-loaded contribution "
            "per order is negative. The daytime overlap is descriptive, not "
            "proof that night operations caused incremental daytime demand. "
            "The evidence therefore supports customer-engagement potential, "
            "not an unconditional expansion of night operations.",
            [
                "Night on-time delivery: 80.31%",
                "Day on-time delivery: 66.58%",
                "Night repeat-customer rate: 85.72%",
                "Night users also ordering during daytime: 86.31%",
                "Night average order value: ₹475.08",
                "Day average order value: ₹575.30",
                "Night fully-loaded contribution/order: -₹21.52",
                "Day fully-loaded contribution/order: ₹97.17",
                "Night order share: 16.89%",
                "Daytime overlap is observational, not causal evidence."
            ],
            "business_results.json; night_user_daytime_analysis.json",
            "night_benefits",
        )

    # TWO-CITY NIGHT ECONOMICS COMPARISON
    mentioned_cities = list(dict.fromkeys(
        city_name for alias, city_name in CITIES.items()
        if re.search(r"\b" + re.escape(alias) + r"\b", q)
    ))

    if (
        len(mentioned_cities) >= 2
        and any(word in q for word in [
            "compare", "comparison", "versus", " vs ",
            "difference", "between"
        ])
        and any(word in q for word in [
            "night", "contribution", "profit", "margin", "economics"
        ])
    ):
        first, second = mentioned_cities[:2]
        difference = city_values[first] - city_values[second]

        return result(
            f"{first} has {money(abs(difference))} "
            f"{'higher' if difference >= 0 else 'lower'} "
            f"night fully-loaded contribution per order than {second}.",
            [
                f"{name}: {money(city_values[name])} per order"
                for name in mentioned_cities[:2]
            ],
            "business_results.json -> business_answers Q7",
            "city_comparison",
        )

    # CITY-LEVEL NIGHT PROFITABILITY
    if city and any(word in q for word in [
        "profit", "profitable", "margin", "contribution", "loss",
        "economics", "unit economics", "perform", "best", "worst"
    ]):
        value = answers["Q7_city_night_fully_loaded_contribution_per_order"][city]

        interpretation = (
            "positive contribution per order"
            if value > 0 else
            "negative contribution per order"
        )

        return result(
            f"{city}'s night fully-loaded contribution is "
            f"{money(value)} per order. This indicates {interpretation}.",
            [
                f"City: {city}",
                f"Night fully-loaded contribution/order: {money(value)}",
            ],
            "business_results.json → Q7_city_night_fully_loaded_contribution_per_order",
            "city_economics",
        )

    # CITY FORECAST DEMAND RANKING
    if (
        not city
        and any(word in q for word in [
            "highest forecast demand", "most forecast orders",
            "highest predicted demand", "rank cities by forecast",
            "city forecast ranking", "which city has most orders",
            "highest demand", "most demand", "greatest demand",
            "highest number of orders", "most orders",
            "city with highest demand", "city will have the highest",
            "city will have most demand", "city demand ranking"
        ])
    ):
        totals = {
            city_name: sum(
                item["forecast_orders"]
                for item in data["weekly_forecast"]
            )
            for city_name, data in forecast["city_forecasts"].items()
        }
        ordered = sorted(
            totals.items(), key=lambda item: item[1], reverse=True
        )

        return result(
            f"{ordered[0][0]} has the highest four-week forecast "
            f"with {number(ordered[0][1])} orders.",
            [
                f"{name}: {number(value)} forecast orders"
                for name, value in ordered
            ],
            "four_week_demand_forecast.json -> city_forecasts",
            "forecast_city_ranking",
        )

    # CITY-LEVEL FORECAST
    if city and any(word in q for word in [
        "forecast", "predict", "prediction", "expected orders"
    ]):
        city_data = forecast["city_forecasts"][city]
        weeks = city_data["weekly_forecast"]

        lines = [
            f"{item['week_start']}: "
            f"{number(item['forecast_orders'])} orders "
            f"(approx. 95% interval: "
            f"{number(item['lower_95'])}–{number(item['upper_95'])})"
            for item in weeks
        ]

        return result(
            f"Four-week forecast for {city}:\n" + "\n".join(lines),
            [
                f"Selected model: {city_data['selected_model']}",
                f"Historical weeks: {forecast['historical_weeks']}",
                "Intervals are approximate model-conditional prediction intervals.",
            ],
            "four_week_demand_forecast.json → city_forecasts",
            "forecast",
        )

    # FOUR-WEEK TOTAL FORECAST
    if any(word in q for word in [
        "forecast", "predict", "prediction", "expect",
        "expected orders", "next four weeks", "coming four weeks"
    ]):
        if any(word in q for word in [
            "four week", "4 week", "next four", "coming four",
            "total forecast", "next month"
        ]):
            return result(
                f"The total forecast for the four weeks "
                f"{forecast['forecast_start']} to {forecast['forecast_end']} "
                f"is {number(forecast['four_week_total'])} orders.",
                [
                    f"Historical orders: {number(forecast['historical_orders'])}",
                    f"Historical weeks: {forecast['historical_weeks']}",
                    f"Forecast weeks: {len(forecast['weekly_forecasts'])}",
                ],
                "four_week_demand_forecast.json → four_week_total",
                "forecast",
            )

        lines = [
            f"{week['week_start']}: "
            f"{number(week['total_forecast'])} orders"
            for week in forecast["weekly_forecasts"]
        ]

        return result(
            "Weekly demand forecast:\n" + "\n".join(lines),
            [
                f"Four-week total: {number(forecast['four_week_total'])}",
                "City-level models selected using a two-week holdout comparison.",
            ],
            "four_week_demand_forecast.json → weekly_forecasts",
            "forecast",
        )

    # FREE-DELIVERY EXPERIMENT
    if any(word in q for word in [
        "experiment", "free delivery", "free-delivery",
        "treatment", "control", "promotion"
    ]):
        orders = comparison["night_orders_per_assigned_user"]
        contribution = comparison["night_variable_contribution_per_assigned_user"]
        conversion = comparison["night_conversion"]

        return result(
            f"Free delivery increased night orders per assigned user by "
            f"{orders['percentage_lift']:.2f}% "
            f"(p={orders['welch_p_value']:.3g}), showing a statistically "
            f"significant increase in order frequency. However, variable "
            f"contribution per assigned user changed by "
            f"{contribution['percentage_lift']:.2f}% "
            f"(p={contribution['welch_p_value']:.3g}). "
            f"Conversion changed by "
            f"{conversion['difference_percentage_points']:.2f} percentage "
            f"points (p={conversion['two_proportion_z_test_p_value']:.3g}), which is not "
            f"statistically significant. Free delivery stimulated order "
            f"frequency but weakened contribution per assigned user; "
            f"the evidence does not support an unconditional rollout.",
            [
                f"Orders/user: control {orders['control_mean']:.6f}, "
                f"free delivery {orders['treatment_mean']:.6f}",
                f"Orders/user lift: {orders['percentage_lift']:.2f}%",
                f"Orders p-value: {orders['welch_p_value']:.3g}",
                f"Variable contribution/user: "
                f"{money(contribution['control_mean'])} vs "
                f"{money(contribution['treatment_mean'])}",
                f"Contribution change: {contribution['percentage_lift']:.2f}%",
                f"Contribution p-value: {contribution['welch_p_value']:.3g}",
                f"Conversion difference: "
                f"{conversion['difference_percentage_points']:.2f} percentage points",
                f"Conversion p-value: "
                f"{conversion['two_proportion_z_test_p_value']:.3f}",
            ],
            "business_results.json → experiment_analysis.treatment_vs_control",
            "experiment",
        )

    # NIGHT USER DAYTIME BEHAVIOUR
    if (
        any(word in q for word in [
            "daytime", "during the day", "cross-period",
            "cross period", "night users", "night customers"
        ])
        and not any(word in q for word in [
            "repeat", "retention", "returning", "loyalty",
            "aov", "average order value"
        ])
    ):
        return result(
            f"{number(daytime['night_users_also_ordering_day'])} of "
            f"{number(daytime['night_users'])} night users also ordered "
            f"during the day ({daytime['cross_period_user_pct']:.2f}%).",
            [
                f"Daytime orders from night users: "
                f"{number(daytime['daytime_orders_from_night_users'])}",
                f"Daytime GMV from night users: "
                f"{money(daytime['daytime_gmv_from_night_users'])}",
                f"Daytime orders per night user: "
                f"{daytime['daytime_orders_per_night_user']:.4f}",
            ],
            "night_user_daytime_analysis.json → overall",
            "daytime_behaviour",
        )

    # REPEAT RATE
    if any(word in q for word in [
        "repeat", "retention", "returning customers", "loyalty",
        "repeat customer rate", "percentage of night customers"
    ]):
        return result(
            f"The night repeat-customer rate is "
            f"{answers['Q8_night_repeat_rate_percent']:.2f}%.",
            [
                f"Night customers: {number(answers['Q8_night_customers'])}",
                f"Repeat night customers: "
                f"{number(answers['Q8_repeat_night_customers'])}",
            ],
            "business_results.json → business_answers Q8",
            "retention",
        )

    # REFUNDS
    if any(word in q for word in [
        "refund", "refunded", "refund rate"
    ]):
        refund = business["refund_sensitivity"]["cohort_method"]

        return result(
            f"The primary post-launch refund cohort contains "
            f"{number(refund['refund_count'])} refunds, with a "
            f"contribution adjustment of {money(refund['refund_contribution_adjustment'])}.",
            [
                f"Refunded GMV: {money(refund['refunded_GMV'])}",
                f"Contribution before sensitivity: "
                f"{money(refund['contribution_before_refund_sensitivity'])}",
                f"Contribution after sensitivity: "
                f"{money(refund['contribution_after_refund_sensitivity'])}",
            ],
            "business_results.json → refund_sensitivity.cohort_method",
            "refunds",
        )

    # DATA QUALITY
    if any(word in q for word in [
        "data quality", "duplicates", "duplicate",
        "utc", "timestamp", "cleaned", "clean data"
    ]):
        if "duplicate" in q:
            duplicate_answer = (
                f"The cleaning pipeline removed "
                f"{number(answers['Q10_duplicate_rows_removed'])} "
                f"duplicate order rows."
            )
        else:
            duplicate_answer = (
                "The cleaning pipeline removed test records and duplicate "
                "records and audited mixed timestamp conventions."
            )

        return result(
            duplicate_answer,
            [
                f"Raw order rows: {number(sources['audit']['raw_order_rows'])}",
                f"Test rows removed: {number(sources['audit']['test_rows_removed'])}",
                f"Cancelled rows excluded: {number(sources['audit']['cancelled_rows_excluded'])}",
                f"Duplicate rows removed: "
                f"{number(answers['Q10_duplicate_rows_removed'])}",
                f"UTC timestamp rows: "
                f"{number(answers['Q11_UTC_timestamp_rows'])}",
                f"Clean delivered orders: "
                f"{number(answers['Q1_clean_delivered_orders'])}",
            ],
            "business_results.json → business_answers Q1, Q10 and Q11",
            "data_quality",
        )

    # NIGHT VS DAY ECONOMICS
    if (
        any(word in q for word in [
            "profitability", "profitable", "unit economics",
            "contribution", "sustainable", "is it worth",
            "should we expand", "should we launch",
            "losing money", "lose money", "making a loss",
            "negative profit", "unprofitable"
        ])
        and not any(word in q for word in [
            "aov", "average order value", "on time", "on-time",
            "timeliness", "which city", "what city"
        ])
    ):
        cm = answers["Q6_contribution_per_order"]
        totals = answers["Q6_total_contribution"]

        return result(
            "Night operations are variable-contribution positive but "
            "fully-loaded contribution negative. The current economics "
            "do not support broad midnight-to-4 AM expansion.",
            [
                f"Night variable contribution/order: "
                f"{money(cm['Night_variable_before_fixed_store_cost'])}",
                f"Night fully-loaded contribution/order: "
                f"{money(cm['Night_fully_loaded_after_fixed_store_cost'])}",
                f"Day contribution/order: {money(cm['Day_contribution'])}",
                f"Total night fully-loaded contribution: "
                f"{money(totals['night_fully_loaded_contribution'])}",
                f"Night order share: "
                f"{answers['Q3_night_order_share_percent']:.2f}%",
            ],
            "business_results.json → business_answers Q3 and Q6",
            "night_economics",
        )

    # AOV
    if "aov" in q or "average order value" in q:
        values = answers["Q4_AOV"]

        return result(
            f"Night AOV is {money(values['Night'])}, compared with "
            f"day AOV of {money(values['Day'])}.",
            [
                f"Night AOV: {money(values['Night'])}",
                f"Day AOV: {money(values['Day'])}",
            ],
            "business_results.json → business_answers Q4",
            "aov",
        )

    # ON-TIME PERFORMANCE
    if any(word in q for word in [
        "on time", "on-time", "delivery performance",
        "late delivery", "timeliness"
    ]):
        values = answers["Q5_on_time_percent"]

        return result(
            f"Night on-time delivery is {values['Night']:.2f}%, "
            f"compared with {values['Day']:.2f}% during the day.",
            [
                f"Night on-time rate: {values['Night']:.2f}%",
                f"Day on-time rate: {values['Day']:.2f}%",
            ],
            "business_results.json → business_answers Q5",
            "delivery_performance",
        )

    return {
        "answer": (
            "I couldn't confidently map that question to a supported "
            "analysis. Try asking about night profitability, city margins, "
            "AOV, on-time delivery, repeat customers, refunds, free delivery, "
            "daytime behaviour, data cleaning, methodology, city rankings "
            "or the four-week forecast."
        ),
        "evidence": [],
        "source": None,
        "category": "unsupported",
        "supported": False,
    }


if __name__ == "__main__":
    examples = [
        "Is night delivery profitable?",
        "Which city has the worst night contribution?",
        "Did free delivery improve performance?",
        "What is the four week forecast?",
        "What percentage of night users also order during the day?",
        "What is the night repeat rate?",
        "What is the night AOV?",
        "What is the night on-time rate?",
    ]

    for question in examples:
        response = answer_question(question)

        print("\nQUESTION:", question)
        print("ANSWER:", response["answer"])
        print("SOURCE:", response["source"])
