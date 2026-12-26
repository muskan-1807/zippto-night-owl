# Zippto Night Owl - Final Analytical Report

**India AI Open | Data Analyst Build Challenge**

**Author:** Muskan | BIT Mesra

## 1. Executive Decision

Continue midnight delivery selectively, discontinue blanket
free delivery, and restructure underperforming city operations.

Night delivery demonstrates meaningful customer demand but
the current operating model is financially unsustainable.

## 2. Data Quality

- Raw order records: 340,249
- Duplicate rows removed: 3,702
- Test records removed after deduplication: 900
- Cancelled orders excluded: 8,661
- Refund records reconciled: 10,005
- Final delivered orders: 316,981
- UTC timestamps identified: 102,224
- Validation checks passed: 28/28

[Detailed audit](data_quality_audit_detailed.csv) |
[Reconciliation](data_quality_reconciliation.csv) |
[Validation checks](data_quality_validation.csv)

## 3. Unit Economics

| Metric | Day | Night |
|---|---:|---:|
| Post-launch orders | 144,383 | 29,343 |
| AOV (INR) | 575.30 | 475.08 |
| Contribution per order (INR) | 97.17 | -21.52 |
| On-time delivery | 66.58% | 80.31% |
| Refund rate | 1.81% | 2.72% |

Night operations generated INR 1.39 crore in gross GMV
but incurred INR 6.32 lakh in contribution losses.

Night contribution before fixed store costs was INR 14.29 lakh.
Fixed night store costs totaled INR 20.61 lakh.

### City-Level Profitability

| City | Night orders | CM/order (INR) | Recommendation |
|---|---:|---:|---|
| Bengaluru | 10,070 | -1.77 | Retain and optimize |
| Mumbai | 8,973 | -9.41 | Improve order density |
| Gurugram | 5,239 | -50.65 | Restructure |
| Hyderabad | 5,061 | -52.14 | Restructure |

Hyderabad and Gurugram account for approximately 83.81%
of total night contribution losses.

[Unit economics](hour_band_economics.csv) |
[City economics](city_night_economics.csv) |
[Break-even analysis](break_even_analysis.csv)

## 4. Business Questions

All 12 required business questions were answered using
reproducible DuckDB SQL queries.

[Complete answers](business_questions_answers.md) |
[SQL queries](../sql/business_questions.sql)

## 5. Randomized Experiment

The analysis includes all 42,000 assigned customers,
including customers who placed zero orders.

| Metric | Control | Free delivery |
|---|---:|---:|
| Assigned customers | 20,902 | 21,098 |
| Night conversion | 21.18% | 21.53% |
| Night orders per assigned user | 0.6501 | 0.7467 |
| Night AOV (INR) | 474.54 | 475.54 |
| Variable CM per assigned user (INR) | 40.30 | 27.82 |

Key findings:

- No significant sample ratio mismatch (p = 0.339).
- Night order frequency increased by 14.85%.
- Conversion improvement was not statistically significant.
- AOV improvement was not statistically significant.
- Variable contribution declined by INR 12.48 per assigned user.
- The frequency effect weakened substantially over eight weeks.
- Week 1 relative lift was 36.57%; week 8 was approximately zero.

The 95% confidence interval for incremental night orders
per assigned user was 0.0670 to 0.1262.

The 95% confidence interval for incremental variable
contribution per assigned user was INR -14.16 to -10.80.

Long-term habit formation after subsidy removal remains unverified.

[Experiment results](experiment_outcome_tests.csv) |
[Randomization checks](randomization_tests.csv) |
[Bootstrap inference](experiment_bootstrap_results.csv) |
[Novelty analysis](experiment_novelty_test.csv)

## 6. Interactive Dashboard

The dashboard provides eight modules covering executive KPIs,
unit economics, demand, experiments, customer intelligence,
strategy simulation, aggregated data exploration and AI analytics.

[Launch live dashboard](https://zippto-night-owl-muskan.streamlit.app)

[Dashboard source code](../dashboard)

## 7. CFO Decision Memo

Prioritize contribution profitability over subsidized volume.

[Read the one-page CFO memo](Zippto_CFO_Decision_Memo.pdf)

## 8. AI Judgment and Verification

AI assisted with implementation, SQL development,
debugging and analytical interpretation.

Outputs were verified through reconciliation,
independent calculations and validation checks.

[Read the AI judgment report](Zippto_AI_Judgment_Report.pdf)

## 9. Bonus: Daytime Spillover

Night customers did not demonstrate a meaningful descriptive
increase in daytime order frequency.

Randomized daytime outcomes were not statistically
significant after multiple-testing correction.

[Spillover analysis](daytime_spillover_notes.md) |
[Statistical results](daytime_spillover_experiment.csv)

## 10. Bonus: Four-Week Forecast

Forecast period: November 23 to December 20, 2026,
immediately following the observed dataset.

| Metric | Four-week forecast |
|---|---:|
| Night orders | 14,256 |
| Gross GMV | INR 67.72 lakh |
| Contribution margin | -INR 3.36 lakh |

Forecasts assume unchanged pricing, costs and operating conditions.
They are projections from the dataset cutoff, not observed outcomes.

[Forecast results](forecast_weekly_summary.csv) |
[Backtesting](forecast_backtesting.csv) |
[Methodology](forecast_methodology.md)

## 11. Bonus: AI Analytics Copilot

Natural-language questions are translated into validated SQL
against pre-aggregated analytical tables.

Safeguards include restricted SQL structures, disabled external
file access, small-group suppression, result limits and API
rate limits.

Privacy-filtered results may differ from full dashboard totals.

[AI Copilot source](../dashboard/ai_copilot.py)

## 12. Limitations

- Only eight post-launch weeks are available.
- Conditional repeat rates do not establish long-term habit.
- Allocated fixed costs are not incremental cash costs.
- Forecasts depend on stable operating assumptions.
- AI-generated interpretations require human verification.
- Privacy safeguards reduce but do not eliminate disclosure risk.
- Transaction-level datasets are excluded from the public repository.

## Final Conclusion

Zippto should preserve promising night markets while
restructuring expensive operations and replacing blanket
delivery subsidies with measurable, targeted experiments.

Growth must translate into sustainable contribution,
not simply higher order volume.

