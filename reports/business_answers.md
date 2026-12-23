# Zippto Night Owl — Business Analysis

## Executive Summary

- Clean delivered orders: 316,981
- Night order share: 16.89%
- Night AOV: ₹475.08
- Day AOV: ₹575.3
- Night fully-loaded contribution/order: ₹-21.52
- Day contribution/order: ₹97.17
- Contribution after refund sensitivity: ₹12,984,588.50

## Business Questions

### Consolidated 12-Question Answer Table

The following table answers all 12 questions in data/questions.md. Supporting expressions describe the reproducible Pandas calculations used by the analysis.

| Q | Business question | Answer | Supporting calculation / query |
|---:|---|---|---|
| 1 | How many delivered orders after cleaning (all 16 weeks)? | 316,981 | `len(cleaned_delivered_orders)` |
| 2 | What is net GMV by city since launch? Rank cities. | Bengaluru: ?32,123,771.74; Mumbai: ?29,164,027.49; Gurugram: ?17,017,372.66; Hyderabad: ?16,815,852.52; Total: ?95,121,024.41 | `gross_gmv_by_city + refund_gmv_by_original_city` |
| 3 | What share of orders since launch are night orders? | 16.89% | `100 * night_orders / since_launch_orders` |
| 4 | What is average order value (GMV) at night and during the day? | Night: ?475.08; Day: ?575.30 | `groupby(period)["gmv"].mean()` |
| 5 | What percentage of orders are on time at night and during the day? | Night: 80.31%; Day: 66.58% | `100 * mean(delivered_minutes <= promised_minutes)` by period |
| 6 | What is contribution margin per order at night and during the day, including night-store costs? | Night variable: ?48.71; Night fully loaded: ?-21.52; Day: ?97.17 | `(night variable contribution - total night fixed store cost) / night orders`; day mean contribution |
| 7 | Which city has the most negative fully-loaded contribution per night order? | Hyderabad: ?-52.14; Gurugram: ?-50.65; Mumbai: ?-9.41; Bengaluru: ?-1.77 | `groupby(city).night_fully_loaded_contribution.mean().sort_values()` |
| 8 | What percentage of customers with at least one night order placed two or more? | 85.72% (7,687 / 8,968 customers) | `100 * customers_with_2plus_night_orders / customers_with_1plus_night_order` |
| 9 | What is the refund rate as a percentage of GMV at night and during the day? | Night: 2.72%; Day: 1.81% | `100 * abs(refunded_gmv_by_original_period) / gross_gmv_by_period` |
| 10 | How many duplicate order rows were removed? | 3,702 | `audit["total_raw_duplicate_rows"]` |
| 11 | How many raw rows had timestamps stamped UTC? | 102,224 | `audit["utc_timestamp_rows"]` |
| 12 | What were night orders per assigned user in free delivery versus control, and the percentage lift? | Control: 0.650129; Free delivery: 0.746706; Lift: +14.85% | `mean(night_orders per assigned user, including zero-order users)`; `(treatment / control - 1) * 100` |

Q12 uses an intent-to-treat comparison: all assigned users, including users with zero night orders, remain in their original experiment group.

### Q1 clean delivered orders

```json
316981
```

### Q2 net GMV by city since launch

```json
{
  "Bengaluru": 32123771.74,
  "Mumbai": 29164027.49,
  "Gurugram": 17017372.66,
  "Hyderabad": 16815852.52
}
```

### Q2 total net GMV

```json
95121024.41
```

### Q3 night order share percent

```json
16.89
```

### Q4 AOV

```json
{
  "Night": 475.08,
  "Day": 575.3
}
```

### Q5 on time percent

```json
{
  "Night": 80.31,
  "Day": 66.58
}
```

### Q6 contribution per order

```json
{
  "Night_variable_before_fixed_store_cost": 48.71,
  "Night_fully_loaded_after_fixed_store_cost": -21.52,
  "Day_contribution": 97.17
}
```

### Q6 total contribution

```json
{
  "variable_contribution_before_fixed_store_cost": 15459600.33,
  "fully_loaded_contribution_before_refund_sensitivity": 13398800.33,
  "night_variable_contribution": 1429286.57,
  "night_fully_loaded_contribution": -631513.43,
  "day_fully_loaded_contribution": 14030313.76
}
```

### Q6 store cost audit

```json
{
  "night_enabled_stores": 16,
  "nights_in_period": 56,
  "store_nights": 896,
  "zero_order_store_nights": 0,
  "total_fixed_store_cost": 2060800.0,
  "allocated_fixed_store_cost": 2060800.0,
  "unallocated_fixed_store_cost": 0.0,
  "night_orders_at_non_enabled_stores": 0,
  "fixed_cost_reconciliation_difference": 0.0
}
```

### Q7 city night fully loaded contribution per order

```json
{
  "Hyderabad": -52.14,
  "Gurugram": -50.65,
  "Mumbai": -9.41,
  "Bengaluru": -1.77
}
```

### Q8 night repeat rate percent

```json
85.72
```

### Q8 night customers

```json
8968
```

### Q8 repeat night customers

```json
7687
```

### Q9 refund rate percent gmv basis

```json
{
  "Night": 2.72,
  "Day": 1.81
}
```

### Q9 refund rows since launch

```json
5677
```

### Q9 refunded GMV since launch

```json
-1882781.03
```

### Q10 duplicate rows removed

```json
3702
```

### Q11 UTC timestamp rows

```json
102224
```

## Experiment Analysis

### Experiment design

- Analysis follows intent-to-treat.
- The assigned customer is the experimental unit.
- Users with zero night orders remain in the denominator.
- Primary outcome: night variable contribution per assigned user.
- Shared fixed store costs are excluded from the primary experiment outcome.

- AOV is reported separately from GMV per assigned user. Pooled order-level AOV and customer-level AOV are calculated among purchasers only.
- The exploratory AOV comparison is conditional on purchasing; it is not an unconditional causal estimate and is not included in the existing Holm-adjusted testing family.

### Group summaries

```json
{
  "control": {
    "assigned_users": 20902,
    "users_with_night_orders": 4426,
    "total_night_orders": 13589,
    "pooled_night_order_aov": 474.54,
    "mean_customer_night_aov_among_purchasers": 474.34,
    "median_customer_night_aov_among_purchasers": 454.0,
    "night_conversion_percent": 21.18,
    "night_orders_per_assigned_user": 0.650129,
    "night_GMV_per_assigned_user": 308.51,
    "night_variable_contribution_per_assigned_user": 40.3,
    "night_fully_loaded_contribution_per_assigned_user": -5.41
  },
  "free_delivery": {
    "assigned_users": 21098,
    "users_with_night_orders": 4542,
    "total_night_orders": 15754,
    "pooled_night_order_aov": 475.54,
    "mean_customer_night_aov_among_purchasers": 473.89,
    "median_customer_night_aov_among_purchasers": 454.79,
    "night_conversion_percent": 21.53,
    "night_orders_per_assigned_user": 0.746706,
    "night_GMV_per_assigned_user": 355.09,
    "night_variable_contribution_per_assigned_user": 27.82,
    "night_fully_loaded_contribution_per_assigned_user": -24.58
  }
}
```

### Treatment versus control

```json
{
  "night_orders_per_assigned_user": {
    "control_mean": 0.650129,
    "treatment_mean": 0.746706,
    "treatment_minus_control": 0.096577,
    "percentage_lift": 14.854997818945147,
    "confidence_interval_95": [
      0.06696,
      0.126193
    ],
    "welch_p_value": 1.6609750493178342e-10
  },
  "night_GMV_per_assigned_user": {
    "control_mean": 308.514068,
    "treatment_mean": 355.085468,
    "treatment_minus_control": 46.5714,
    "percentage_lift": 15.095389508873435,
    "confidence_interval_95": [
      32.030561,
      61.112239
    ],
    "welch_p_value": 3.4732845146968095e-10
  },
  "night_variable_contribution_per_assigned_user": {
    "control_mean": 40.29844,
    "treatment_mean": 27.821053,
    "treatment_minus_control": -12.477387,
    "percentage_lift": -30.96245592039306,
    "confidence_interval_95": [
      -14.155448,
      -10.799325
    ],
    "welch_p_value": 5.502783936402812e-48
  },
  "night_fully_loaded_contribution_per_assigned_user": {
    "control_mean": -5.405774,
    "treatment_mean": -24.576829,
    "treatment_minus_control": -19.171055,
    "percentage_lift": null,
    "confidence_interval_95": [
      -20.499974,
      -17.842137
    ],
    "welch_p_value": 4.880992627371461e-174
  },
  "night_aov_among_purchasers": {
    "control_pooled_order_aov": 474.54,
    "treatment_pooled_order_aov": 475.54,
    "control_mean_customer_aov": 474.34,
    "treatment_mean_customer_aov": 473.89,
    "treatment_minus_control_mean_customer_aov": -0.45,
    "confidence_interval_95_mean_customer_aov": [
      -6.447982,
      5.55794
    ],
    "confidence_interval_method": "Welch-Satterthwaite 95% CI",
    "welch_p_value_exploratory_unadjusted": 0.8844623442198324,
    "control_purchasers": 4426,
    "treatment_purchasers": 4542,
    "interpretation": "Conditional descriptive comparison among purchasers; not an unconditional causal effect. This exploratory test is not included in the existing Holm correction."
  },
  "night_conversion": {
    "control_conversion_percent": 21.18,
    "treatment_conversion_percent": 21.53,
    "difference_percentage_points": 0.3531,
    "confidence_interval_95_percentage_points": [
      -0.755429,
      1.461401
    ],
    "two_proportion_z_test_p_value": 0.3772794577213896
  }
}
```

### Randomization balance

```json
{
  "chi_square": 2.4061572696258606,
  "degrees_of_freedom": 3,
  "p_value": 0.4924894781041237,
  "counts": {
    "Bengaluru": {
      "control": 7119,
      "free_delivery": 7255
    },
    "Gurugram": {
      "control": 3798,
      "free_delivery": 3729
    },
    "Hyderabad": {
      "control": 3731,
      "free_delivery": 3727
    },
    "Mumbai": {
      "control": 6254,
      "free_delivery": 6387
    }
  }
}
```

## Statistical Trend and Multiple-Testing Validation

### Methodology

- Model: Customer fixed-effects OLS with customer-clustered standard errors and week fixed effects.
- Customer fixed effects absorb time-invariant customer differences.
- Week fixed effects control for common weekly changes.
- Standard errors are clustered by assigned customer.
- All assigned users remain in the panel, including zero-order weeks.

### Panel validation

| Measure | Value |
|---|---:|
| Assigned customers | 42,000 |
| Experiment weeks | 8 |
| Customer-week observations | 336,000 |
| Zero-order customer-weeks | 311,710 |

### Eight-test Holm-Bonferroni family

| Test | Raw p-value | Holm-adjusted p-value | Significant |
|---|---:|---:|---|
| Night orders per assigned user | 1.660975e-10 | 8.3048752e-10 | Yes |
| Night GMV per assigned user | 3.4732845e-10 | 1.3893138e-09 | Yes |
| Night variable contribution per assigned user | 5.5027839e-48 | 4.4022271e-47 | Yes |
| Night conversion | 0.37727946 | 0.37727946 | No |
| Weekly night-orders interaction | 5.2708368e-12 | 3.1625021e-11 | Yes |
| Weekly night-contribution interaction | 9.3428145e-05 | 0.00018685629 | Yes |
| Night-orders linear trend | 5.3695146e-14 | 3.7586603e-13 | Yes |
| Night-contribution linear trend | 1.42706e-06 | 4.2811801e-06 | Yes |

### Weekly interaction tests

| Outcome | Wald chi-square | Degrees of freedom | Raw p-value | Holm-adjusted p-value |
|---|---:|---:|---:|---:|
| night_orders | 67.262665 | 7 | 5.2708368e-12 | 3.1625021e-11 |
| night_contribution | 30.038496 | 7 | 9.3428145e-05 | 0.00018685629 |

### Linear treatment-gap trends

| Outcome | Weekly gap change | 95% confidence interval | Raw p-value | Holm-adjusted p-value |
|---|---:|---:|---:|---:|
| night_orders | -0.00337466 | [-0.00425390, -0.00249541] | 5.3695146e-14 | 3.7586603e-13 |
| night_contribution | -0.15302054 | [-0.21522819, -0.09081289] | 1.42706e-06 | 4.2811801e-06 |

**Holm correction:** 7 of 8 tests are significant at alpha = 0.05.

The exploratory purchaser-only AOV comparison is not part of this eight-test family. It is conditional on purchasing and should not be interpreted as an unconditional causal effect.


## Weekly Experiment Trend

| Week | Group | Assigned users | Night orders | Orders per assigned user | Conversion |
|---|---|---:|---:|---:|---:|
| 2026-09-28 | control | 20902 | 1659 | 0.07937 | 6.61% |
| 2026-09-28 | free_delivery | 21098 | 2287 | 0.108399 | 8.57% |
| 2026-10-05 | control | 20902 | 1649 | 0.078892 | 6.75% |
| 2026-10-05 | free_delivery | 21098 | 2117 | 0.100341 | 8.14% |
| 2026-10-12 | control | 20902 | 1779 | 0.085111 | 7.09% |
| 2026-10-12 | free_delivery | 21098 | 2012 | 0.095364 | 7.67% |
| 2026-10-19 | control | 20902 | 1652 | 0.079035 | 6.75% |
| 2026-10-19 | free_delivery | 21098 | 1908 | 0.090435 | 7.48% |
| 2026-10-26 | control | 20902 | 1675 | 0.080136 | 6.78% |
| 2026-10-26 | free_delivery | 21098 | 1863 | 0.088302 | 7.31% |
| 2026-11-02 | control | 20902 | 1703 | 0.081475 | 6.89% |
| 2026-11-02 | free_delivery | 21098 | 1934 | 0.091667 | 7.54% |
| 2026-11-09 | control | 20902 | 1711 | 0.081858 | 6.77% |
| 2026-11-09 | free_delivery | 21098 | 1856 | 0.08797 | 7.19% |
| 2026-11-16 | control | 20902 | 1761 | 0.08425 | 7.17% |
| 2026-11-16 | free_delivery | 21098 | 1777 | 0.084226 | 6.92% |

## Refund Sensitivity

```json
{
  "primary_method": "original_order_cohort",
  "processing_cutoff_ist": "2026-11-22T23:59:59+05:30",
  "assumption": "Refunded GMV reduces goods gross-margin revenue at the configured gross-margin rate. Discount and delivery-fee reversals are not assumed.",
  "gross_margin_rate": 0.22,
  "cohort_method": {
    "description": "Includes all refunds linked to original orders placed on or after launch, regardless of refund processing date.",
    "refund_count": 5677,
    "refunded_GMV": 1882781.03,
    "refund_contribution_adjustment": 414211.83,
    "contribution_before_refund_sensitivity": 13398800.33,
    "contribution_after_refund_sensitivity": 12984588.5
  },
  "strict_processing_cutoff_method": {
    "description": "Includes only refunds processed by 2026-11-22 23:59:59 IST and linked to original post-launch orders.",
    "refund_count": 5641,
    "refunded_GMV": 1869724.11,
    "refund_contribution_adjustment": 411339.3,
    "contribution_after_refund_sensitivity": 12987461.03
  },
  "late_processed_refunds": {
    "refund_count": 36,
    "refunded_GMV": 13056.92,
    "additional_contribution_adjustment": 2872.52
  },
  "contribution_per_since_launch_order_after_primary_sensitivity": 74.74
}
```

## Store Cost Audit

```json
{
  "night_enabled_stores": 16,
  "nights_in_period": 56,
  "store_nights": 896,
  "zero_order_store_nights": 0,
  "total_fixed_store_cost": 2060800.0,
  "allocated_fixed_store_cost": 2060800.0,
  "unallocated_fixed_store_cost": 0.0,
  "night_orders_at_non_enabled_stores": 0,
  "fixed_cost_reconciliation_difference": 0.0
}
```

## Methodology and Definitions

- Night is defined as 00:00–03:59 IST.
- Business metrics use cleaned delivered orders.
- Refunds are attributed to their original order.
- Experiment analysis uses assigned users as the unit.
- Users with zero night orders remain in the experiment.
- Welch's independent two-sample t-test is used for user-level mean comparisons.
- Confidence intervals for continuous outcomes are 95% Welch intervals.
- Conversion uses a two-sided pooled two-proportion z-test.
- Conversion confidence intervals use the difference of separate Wilson score intervals.
- Primary refund sensitivity uses the original-order cohort: refunds linked to post-launch orders, regardless of processing date.
- An alternative strict processing-date scenario includes only refunds processed by 2026-11-22 23:59:59 IST.
- The original-order cohort includes 36 refunds processed after the analysis cutoff; both scenarios are reported separately.
- Refunded GMV is assumed to reduce goods gross-margin revenue at the configured gross-margin rate.
- Discount and delivery-fee reversals are not assumed.

## City x Hour-Band Unit Economics

Population: cleaned delivered post-launch orders. All hour bands use Asia/Kolkata (IST).

| City | Hour band (IST) | Orders | Net revenue (?) | Rider cost (?) | Variable contribution (?) | Allocated fixed cost (?) | Fully-loaded contribution (?) | Variable/order (?) | Fully-loaded/order (?) |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Bengaluru | 00-03 | 10,070 | 1,151,934.28 | 584,060.00 | 497,384.28 | 515,200.00 | -17,815.72 | 49.39 | -1.77 |
| Bengaluru | 04-05 | 0 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | N/A | N/A |
| Bengaluru | 06-21 | 43,722 | 6,073,257.10 | 1,486,548.00 | 4,280,655.10 | 0.00 | 4,280,655.10 | 97.91 | 97.91 |
| Bengaluru | 22-23 | 4,957 | 683,333.26 | 208,194.00 | 440,440.26 | 0.00 | 440,440.26 | 88.85 | 88.85 |
| Gurugram | 00-03 | 5,239 | 590,355.05 | 303,862.00 | 249,820.05 | 515,200.00 | -265,379.95 | 47.68 | -50.65 |
| Gurugram | 04-05 | 0 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | N/A | N/A |
| Gurugram | 06-21 | 23,159 | 3,229,644.89 | 787,406.00 | 2,280,125.89 | 0.00 | 2,280,125.89 | 98.46 | 98.46 |
| Gurugram | 22-23 | 2,611 | 363,615.23 | 109,662.00 | 235,676.23 | 0.00 | 235,676.23 | 90.26 | 90.26 |
| Hyderabad | 00-03 | 5,061 | 580,268.83 | 293,538.00 | 251,303.83 | 515,200.00 | -263,896.17 | 49.65 | -52.14 |
| Hyderabad | 04-05 | 0 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | N/A | N/A |
| Hyderabad | 06-21 | 23,025 | 3,195,334.39 | 782,850.00 | 2,251,309.39 | 0.00 | 2,251,309.39 | 97.78 | 97.78 |
| Hyderabad | 22-23 | 2,556 | 358,783.62 | 107,352.00 | 233,539.62 | 0.00 | 233,539.62 | 91.37 | 91.37 |
| Mumbai | 00-03 | 8,973 | 1,014,023.42 | 520,434.00 | 430,778.42 | 515,200.00 | -84,421.58 | 48.01 | -9.41 |
| Mumbai | 04-05 | 0 | 0.00 | 0.00 | 0.00 | 0.00 | 0.00 | N/A | N/A |
| Mumbai | 06-21 | 39,821 | 5,531,511.87 | 1,353,914.00 | 3,898,850.87 | 0.00 | 3,898,850.87 | 97.91 | 97.91 |
| Mumbai | 22-23 | 4,532 | 631,784.40 | 190,344.00 | 409,716.40 | 0.00 | 409,716.40 | 90.41 | 90.41 |

### Consolidated Hour-Band Totals

| Hour band (IST) | Orders | Variable contribution (?) | Fully-loaded contribution (?) |
|---|---:|---:|---:|
| 00-03 | 29,343 | 1,429,286.57 | -631,513.43 |
| 04-05 | 0 | 0.00 | 0.00 |
| 06-21 | 129,727 | 12,710,941.25 | 12,710,941.25 |
| 22-23 | 14,656 | 1,319,372.51 | 1,319,372.51 |

N/A indicates that per-order contribution is undefined because the corresponding city/hour-band combination has zero orders.

### Detailed Machine-Readable Economics

```json
{
  "timezone": "Asia/Kolkata",
  "population": "Cleaned delivered post-launch orders",
  "hour_band_definitions": {
    "00-03": "00:00-03:59 IST",
    "04-05": "04:00-05:59 IST",
    "06-21": "06:00-21:59 IST",
    "22-23": "22:00-23:59 IST"
  },
  "city_hour_band": [
    {
      "city": "Bengaluru",
      "hour_band": "00-03",
      "orders": 10070,
      "net_revenue": 1151934.28,
      "rider_cost": 584060.0,
      "variable_contribution": 497384.28,
      "allocated_fixed_cost": 515200.0,
      "fully_loaded_contribution": -17815.72,
      "variable_contribution_per_order": 49.39,
      "fully_loaded_contribution_per_order": -1.77
    },
    {
      "city": "Bengaluru",
      "hour_band": "04-05",
      "orders": 0,
      "net_revenue": 0.0,
      "rider_cost": 0.0,
      "variable_contribution": 0.0,
      "allocated_fixed_cost": 0.0,
      "fully_loaded_contribution": 0.0,
      "variable_contribution_per_order": null,
      "fully_loaded_contribution_per_order": null
    },
    {
      "city": "Bengaluru",
      "hour_band": "06-21",
      "orders": 43722,
      "net_revenue": 6073257.1,
      "rider_cost": 1486548.0,
      "variable_contribution": 4280655.1,
      "allocated_fixed_cost": 0.0,
      "fully_loaded_contribution": 4280655.1,
      "variable_contribution_per_order": 97.91,
      "fully_loaded_contribution_per_order": 97.91
    },
    {
      "city": "Bengaluru",
      "hour_band": "22-23",
      "orders": 4957,
      "net_revenue": 683333.26,
      "rider_cost": 208194.0,
      "variable_contribution": 440440.26,
      "allocated_fixed_cost": 0.0,
      "fully_loaded_contribution": 440440.26,
      "variable_contribution_per_order": 88.85,
      "fully_loaded_contribution_per_order": 88.85
    },
    {
      "city": "Gurugram",
      "hour_band": "00-03",
      "orders": 5239,
      "net_revenue": 590355.05,
      "rider_cost": 303862.0,
      "variable_contribution": 249820.05,
      "allocated_fixed_cost": 515200.0,
      "fully_loaded_contribution": -265379.95,
      "variable_contribution_per_order": 47.68,
      "fully_loaded_contribution_per_order": -50.65
    },
    {
      "city": "Gurugram",
      "hour_band": "04-05",
      "orders": 0,
      "net_revenue": 0.0,
      "rider_cost": 0.0,
      "variable_contribution": 0.0,
      "allocated_fixed_cost": 0.0,
      "fully_loaded_contribution": 0.0,
      "variable_contribution_per_order": null,
      "fully_loaded_contribution_per_order": null
    },
    {
      "city": "Gurugram",
      "hour_band": "06-21",
      "orders": 23159,
      "net_revenue": 3229644.89,
      "rider_cost": 787406.0,
      "variable_contribution": 2280125.89,
      "allocated_fixed_cost": 0.0,
      "fully_loaded_contribution": 2280125.89,
      "variable_contribution_per_order": 98.46,
      "fully_loaded_contribution_per_order": 98.46
    },
    {
      "city": "Gurugram",
      "hour_band": "22-23",
      "orders": 2611,
      "net_revenue": 363615.23,
      "rider_cost": 109662.0,
      "variable_contribution": 235676.23,
      "allocated_fixed_cost": 0.0,
      "fully_loaded_contribution": 235676.23,
      "variable_contribution_per_order": 90.26,
      "fully_loaded_contribution_per_order": 90.26
    },
    {
      "city": "Hyderabad",
      "hour_band": "00-03",
      "orders": 5061,
      "net_revenue": 580268.83,
      "rider_cost": 293538.0,
      "variable_contribution": 251303.83,
      "allocated_fixed_cost": 515200.0,
      "fully_loaded_contribution": -263896.17,
      "variable_contribution_per_order": 49.65,
      "fully_loaded_contribution_per_order": -52.14
    },
    {
      "city": "Hyderabad",
      "hour_band": "04-05",
      "orders": 0,
      "net_revenue": 0.0,
      "rider_cost": 0.0,
      "variable_contribution": 0.0,
      "allocated_fixed_cost": 0.0,
      "fully_loaded_contribution": 0.0,
      "variable_contribution_per_order": null,
      "fully_loaded_contribution_per_order": null
    },
    {
      "city": "Hyderabad",
      "hour_band": "06-21",
      "orders": 23025,
      "net_revenue": 3195334.39,
      "rider_cost": 782850.0,
      "variable_contribution": 2251309.39,
      "allocated_fixed_cost": 0.0,
      "fully_loaded_contribution": 2251309.39,
      "variable_contribution_per_order": 97.78,
      "fully_loaded_contribution_per_order": 97.78
    },
    {
      "city": "Hyderabad",
      "hour_band": "22-23",
      "orders": 2556,
      "net_revenue": 358783.62,
      "rider_cost": 107352.0,
      "variable_contribution": 233539.62,
      "allocated_fixed_cost": 0.0,
      "fully_loaded_contribution": 233539.62,
      "variable_contribution_per_order": 91.37,
      "fully_loaded_contribution_per_order": 91.37
    },
    {
      "city": "Mumbai",
      "hour_band": "00-03",
      "orders": 8973,
      "net_revenue": 1014023.42,
      "rider_cost": 520434.0,
      "variable_contribution": 430778.42,
      "allocated_fixed_cost": 515200.0,
      "fully_loaded_contribution": -84421.58,
      "variable_contribution_per_order": 48.01,
      "fully_loaded_contribution_per_order": -9.41
    },
    {
      "city": "Mumbai",
      "hour_band": "04-05",
      "orders": 0,
      "net_revenue": 0.0,
      "rider_cost": 0.0,
      "variable_contribution": 0.0,
      "allocated_fixed_cost": 0.0,
      "fully_loaded_contribution": 0.0,
      "variable_contribution_per_order": null,
      "fully_loaded_contribution_per_order": null
    },
    {
      "city": "Mumbai",
      "hour_band": "06-21",
      "orders": 39821,
      "net_revenue": 5531511.87,
      "rider_cost": 1353914.0,
      "variable_contribution": 3898850.87,
      "allocated_fixed_cost": 0.0,
      "fully_loaded_contribution": 3898850.87,
      "variable_contribution_per_order": 97.91,
      "fully_loaded_contribution_per_order": 97.91
    },
    {
      "city": "Mumbai",
      "hour_band": "22-23",
      "orders": 4532,
      "net_revenue": 631784.4,
      "rider_cost": 190344.0,
      "variable_contribution": 409716.4,
      "allocated_fixed_cost": 0.0,
      "fully_loaded_contribution": 409716.4,
      "variable_contribution_per_order": 90.41,
      "fully_loaded_contribution_per_order": 90.41
    }
  ],
  "totals_by_hour_band": [
    {
      "hour_band": "00-03",
      "orders": 29343,
      "variable_contribution": 1429286.57,
      "fully_loaded_contribution": -631513.43
    },
    {
      "hour_band": "04-05",
      "orders": 0,
      "variable_contribution": 0.0,
      "fully_loaded_contribution": 0.0
    },
    {
      "hour_band": "06-21",
      "orders": 129727,
      "variable_contribution": 12710941.25,
      "fully_loaded_contribution": 12710941.25
    },
    {
      "hour_band": "22-23",
      "orders": 14656,
      "variable_contribution": 1319372.51,
      "fully_loaded_contribution": 1319372.51
    }
  ],
  "total_orders": 173726
}
```

## Contribution Margin Formula

Net revenue = Gross margin rate × (GMV − Discount) + Delivery fee

Variable contribution = Net revenue − Rider cost − Packaging cost

Fully-loaded contribution = Variable contribution − Allocated fixed night-store cost

Zero-order store-night costs are deducted separately from total fully-loaded contribution.

## Interpretation Caution

Statistical significance does not automatically imply commercial attractiveness. Experiment outcomes must be evaluated alongside contribution economics, operational constraints and the cost of free delivery.
