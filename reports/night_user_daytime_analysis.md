# Night Users' Daytime Ordering Analysis

## Definition and methodology

Night user: customer with at least one delivered, non-test, post-launch order in the Night period.

The analysis includes delivered, non-test orders after launch. The period classification uses the cleaned dataset's IST-based Night and Day labels.

## Overall results

| Metric | Result |
|---|---:|
| Post-launch delivered orders | 173,726 |
| Night orders | 29,343 |
| Day orders | 144,383 |
| Distinct night users | 8,968 |
| Night users also ordering during day | 7,740 |
| Cross-period users | 86.31% |
| Daytime orders from night users | 30,842 |
| Daytime GMV from night users | ₹17,725,652.68 |
| Daytime orders per night user | 3.4391 |
| Daytime orders per cross-period user | 3.9848 |

## City-wise results

| City | Night users | Also order during day | Cross-period % | Daytime orders | Daytime GMV |
|---|---:|---:|---:|---:|---:|
| Bengaluru | 3,089 | 2,664 | 86.24% | 10,527 | ₹6,089,284.69 |
| Gurugram | 1,583 | 1,364 | 86.17% | 5,236 | ₹2,997,448.05 |
| Hyderabad | 1,560 | 1,342 | 86.03% | 5,253 | ₹2,996,443.32 |
| Mumbai | 2,736 | 2,370 | 86.62% | 9,826 | ₹5,642,476.62 |

## Business interpretation

86.31% of customers with night orders also placed daytime orders. Night customers therefore have substantial cross-period engagement.

## Interpretation caution

Daytime GMV from night users is descriptive cross-period activity. It is not incremental GMV caused by night operations.

## Validation

- Customers appearing in multiple cities: 0
- City-level night-user totals reconcile with the overall total.
- City-level cross-period-user totals reconcile with the overall total.
- Daytime orders attributed to night users do not exceed all daytime orders.
