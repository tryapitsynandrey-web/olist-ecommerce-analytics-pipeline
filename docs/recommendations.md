# Recommendations

Each point starts from a number the SQL in this repository produces on the full Olist dataset (figures from a run on 2026-12-12). They are suggestions for a team that owns the data, not results of any change that was tried.

| Finding | Source | Suggestion |
|---|---|---|
| Late orders average a 2.27 review score; on-time orders average 4.29 (6,409 vs 89,944 reviews). | `sql/analysis/04_review_score_drivers.sql` query 2 | Late deliveries are associated with much lower review scores. This comparison does not show that cutting lateness would raise scores, but it is the first thing to test. Track the late-delivery rate next to the review score. |
| Late-delivery rate reaches 17.4% in Maranhão (MA) against 6.8% overall, among states with 500+ deliveries. | dashboard Delivery tab, `sql/analysis/06_dashboard_inputs.sql` query 3 | Check whether the estimate shown at purchase is too optimistic for the worst states before looking at carriers. The data cannot tell the two apart. |
| Vouchers have the highest cancellation rate, 2.43%, against 0.58% for credit cards and 0.48% for boleto. | `sql/analysis/05_payment_type_behavior.sql` query 2 | Look at voucher orders first if cancellations matter. Boleto, the bank-slip method often assumed to be risky, cancels less often than credit cards here. |
| Credit cards carry 76,505 orders and R$ 12.5M of R$ 16.0M payment value (about 78%). | `sql/analysis/05_payment_type_behavior.sql` query 1 | Card payment availability is the dependency to watch. |
| Almost every customer buys once: 2,801 of 93,358 customers with a delivered order (3.0%) have more than one. Monthly cohort retention after month 0 stays below 1%. | `sql/analysis/02_cohorts_and_retention.sql` query 1, plus a count of delivered orders per `customer_unique_id` | Retention numbers are too small to segment further; repeat-purchase work needs data this sample does not have (marketing, CRM contacts). |

## What the data cannot answer

- Margin or profitability: there are no costs, fees or refunds.
- Why an order was late: carrier, warehouse and seller handling times are not separated.
- Whether a suggestion would work: nothing here is an experiment.
