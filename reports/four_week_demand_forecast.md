# Zippto Four-Week Demand Forecast

**Forecast period:** 2026-11-23 to 2026-12-14

## Executive Summary

**Four-week forecast:** 85,818 orders

## Weekly Forecast

| Week | Bengaluru | Gurugram | Hyderabad | Mumbai | Total |
|---|---:|---:|---:|---:|---:|
| 2026-11-23 | 7,215 | 3,876 | 3,830 | 6,599 | 21,520 |
| 2026-11-30 | 7,186 | 3,876 | 3,830 | 6,584 | 21,476 |
| 2026-12-07 | 7,158 | 3,876 | 3,830 | 6,569 | 21,433 |
| 2026-12-14 | 7,129 | 3,876 | 3,830 | 6,554 | 21,389 |

## City Forecasts and Approximate 95% Prediction Intervals

| City | Selected model | Week | Forecast | Lower | Upper |
|---|---|---|---:|---:|---:|
| Bengaluru | linear_trend | 2026-11-23 | 7,215 | 7,096 | 7,334 |
| Bengaluru | linear_trend | 2026-11-30 | 7,186 | 7,058 | 7,314 |
| Bengaluru | linear_trend | 2026-12-07 | 7,158 | 7,020 | 7,295 |
| Bengaluru | linear_trend | 2026-12-14 | 7,129 | 6,981 | 7,277 |
| Gurugram | historical_average | 2026-11-23 | 3,876 | 3,748 | 4,004 |
| Gurugram | historical_average | 2026-11-30 | 3,876 | 3,748 | 4,004 |
| Gurugram | historical_average | 2026-12-07 | 3,876 | 3,748 | 4,004 |
| Gurugram | historical_average | 2026-12-14 | 3,876 | 3,748 | 4,004 |
| Hyderabad | historical_average | 2026-11-23 | 3,830 | 3,658 | 4,002 |
| Hyderabad | historical_average | 2026-11-30 | 3,830 | 3,658 | 4,002 |
| Hyderabad | historical_average | 2026-12-07 | 3,830 | 3,658 | 4,002 |
| Hyderabad | historical_average | 2026-12-14 | 3,830 | 3,658 | 4,002 |
| Mumbai | linear_trend | 2026-11-23 | 6,599 | 6,353 | 6,845 |
| Mumbai | linear_trend | 2026-11-30 | 6,584 | 6,320 | 6,847 |
| Mumbai | linear_trend | 2026-12-07 | 6,569 | 6,285 | 6,852 |
| Mumbai | linear_trend | 2026-12-14 | 6,554 | 6,249 | 6,858 |

## Holdout Model Validation

Six weeks were used for training and the final two weeks for holdout evaluation.

| City | Model | MAE | MAPE |
|---|---|---:|---:|
| Bengaluru | historical_average | 108.83 | 1.500% |
| Bengaluru | linear_trend | 15.16 | 0.208% |
| Gurugram | historical_average | 51.50 | 1.343% |
| Gurugram | linear_trend | 66.36 | 1.731% |
| Hyderabad | historical_average | 49.00 | 1.293% |
| Hyderabad | linear_trend | 87.11 | 2.293% |
| Mumbai | historical_average | 63.67 | 0.962% |
| Mumbai | linear_trend | 9.72 | 0.147% |

## Methodology

City-level model selection uses a six-week training period and two-week holdout comparison. Bengaluru and Mumbai use linear trends; Gurugram and Hyderabad use historical averages. Approximate model-conditional 95% prediction intervals are calculated from residual variation. Only eight historical weeks are available.

## Limitations and Interpretation

- Only eight post-launch weekly observations are available.
- Two holdout weeks provide limited model-selection evidence.
- Intervals rely on approximate residual assumptions.
- No seasonal or holiday effects are estimated.
- Forecasts assume recent operating conditions continue.
- Total forecast is the sum of city point forecasts; city interval endpoints must not be added as a total interval.

These forecasts are directional planning estimates, not guaranteed demand outcomes.
