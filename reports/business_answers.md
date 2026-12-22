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

### Group summaries

```json
{
  "control": {
    "assigned_users": 20902,
    "users_with_night_orders": 4426,
    "total_night_orders": 13589,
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

## Statistical Trend and Multiple-Testing Validation

The weekly experiment panel contains 42,000 assigned customers observed
across eight weeks, producing 336,000 customer-week observations.
Ordinary least squares models use customer-clustered standard errors
to account for repeated observations from the same customer.

### Weekly treatment-effect interaction tests

| Outcome | Wald statistic | Degrees of freedom | p-value |
|---|---:|---:|---:|
| Night orders per assigned user | 67.2623 | 7 | 5.27e-12 |
| Night contribution per assigned user | 30.0383 | 7 | 9.34e-05 |

Both interaction tests are statistically significant. This indicates
that treatment effects vary across experiment weeks. It does not,
by itself, establish a monotonic decline.

### Linear treatment-gap trends

| Outcome | Estimated weekly change in treatment-control gap | 95% confidence interval | p-value |
|---|---:|---:|---:|
| Night orders per assigned user | -0.0033747 | [-0.0042539, -0.0024954] | 5.37e-14 |
| Night contribution per assigned user | -0.1530205 INR | [-0.2152284, -0.0908127] INR | 1.43e-06 |

Both estimated linear trends are negative and statistically significant.
These coefficients describe the average fitted weekly change in the
treatment-control gap; they do not imply that every individual week
must decline.

### Holm multiple-testing correction

Holm-Bonferroni correction was applied to the eight reported tests:
night orders, night GMV, night variable contribution, conversion,
weekly order interaction, weekly contribution interaction, linear
order trend and linear contribution trend.

| Test | Holm-adjusted p-value | Significant at 5%? |
|---|---:|---|
| Night orders per user | 8.30e-10 | Yes |
| Night GMV per user | 1.39e-09 | Yes |
| Night contribution per user | 4.40e-47 | Yes |
| Night conversion | 0.377279 | No |
| Orders weekly interaction | 3.16e-11 | Yes |
| Contribution weekly interaction | 0.0001869 | Yes |
| Orders linear trend | 3.76e-13 | Yes |
| Contribution linear trend | 4.28e-06 | Yes |

The seven significant findings remain significant after this correction.
The conversion difference remains statistically non-significant.

The correction applies to these eight selected tests; it should not
be interpreted as correcting every analysis or subgroup comparison
performed in the project.

### Business interpretation

Free delivery is associated with higher night order frequency and GMV,
but lower night variable contribution per assigned customer. The
treatment-control advantage in orders and contribution also deteriorates
over the experiment period.

Therefore, increased order activity should not be treated as proof of
improved economics. Any broader rollout should be evaluated against
incremental contribution, subsidy cost and operational capacity.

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

## Contribution Margin Formula

Net revenue = Gross margin rate × (GMV − Discount) + Delivery fee

Variable contribution = Net revenue − Rider cost − Packaging cost

Fully-loaded contribution = Variable contribution − Allocated fixed night-store cost

Zero-order store-night costs are deducted separately from total fully-loaded contribution.

## Interpretation Caution

Statistical significance does not automatically imply commercial attractiveness. Experiment outcomes must be evaluated alongside contribution economics, operational constraints and the cost of free delivery.
