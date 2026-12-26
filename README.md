# Zippto Night Owl | Data Analytics & AI Intelligence

> Should a quick-commerce company continue midnight delivery and subsidize delivery fees?

An end-to-end analytics solution developed for the India AI Open competition, combining business intelligence, unit economics, statistical experimentation, forecasting and conversational AI.

## Executive Summary

Analyzed 340,249 raw order records across four cities to evaluate the financial sustainability and customer impact of midnight delivery.

### Key Business Findings

| Metric | Result |
|---|---:|
| Cleaned delivered orders | 316,981 |
| Post-launch night orders | 29,343 |
| Night order share | 16.89% |
| Night GMV | INR 1.39 crore |
| Night contribution margin | -INR 6.32 lakh |
| Night contribution per order | -INR 21.52 |
| Night customer repeat rate | 85.72% |
| Night on-time delivery | 80.31% |
| Free-delivery order frequency lift | 14.85% |
| Data validation checks passed | 28/28 |

## Strategic Recommendation

Continue midnight delivery selectively rather than expanding the existing model.

- Bengaluru: Retain operations and optimize toward break-even.
- Mumbai: Improve order density and reduce operating costs.
- Hyderabad and Gurugram: Restructure night operations.
- Replace blanket free delivery with targeted incentives.
- Monitor profitability, retention and incremental contribution.

## Interactive Dashboard

The dashboard includes eight analytical modules:

1. Executive Overview
2. Unit Economics
3. Demand Intelligence
4. Experiment Lab
5. Customer Intelligence
6. Strategy Simulator
7. Data Explorer
8. Ask Your Data - AI Copilot

Features include dynamic filters, interactive visualizations, profitability drilldowns, scenario simulation and CSV exports.

## Analytical Deliverables

| Module | Description |
|---|---|
| M1 | Data quality audit and reconciliation |
| M2 | City-level and hour-band unit economics |
| M3 | Answers to 12 business questions with SQL |
| M4 | Randomized experiment and statistical inference |
| M5 | Interactive business intelligence dashboard |
| M6 | One-page CFO decision memo |
| M7 | AI judgment and verification report |
| Bonus 1 | Daytime spillover analysis |
| Bonus 2 | Four-week demand and profitability forecast |
| Bonus 3 | Natural-language AI analytics copilot |

## Experiment Analysis

Evaluated 42,000 assigned customers using intention-to-treat analysis.

- Randomization and baseline balance checks
- Welch's statistical tests
- Customer-level bootstrap confidence intervals
- Holm multiple-testing correction
- Weekly treatment-effect and novelty analysis

Free delivery increased night order frequency by 14.85%, but reduced variable contribution per assigned user by approximately INR 12.48.

The observed treatment effect weakened substantially over eight weeks. Long-term habit formation after subsidy removal remains unverified.

## AI Analytics Copilot

Natural-language business questions are translated into validated DuckDB SQL queries using Groq-powered language models.

Safety controls include:

- Single SELECT statement validation
- Approved table and function restrictions
- External file access disabled during generated query execution
- Customer identifiers excluded from AI query tables
- Query result limits
- Transparent SQL and result tables

AI-generated interpretations require verification against the underlying results.

## Technology Stack

- Python
- Pandas and NumPy
- DuckDB and SQL
- Streamlit and Plotly
- SciPy and Statsmodels
- Scikit-learn
- Groq API
- SQLGlot
- Apache Parquet

## Project Structure

    zippto/
    |-- dashboard/       Interactive dashboard and AI copilot
    |-- data/            Analytical datasets
    |-- notebooks/       Notebook workspace
    |-- reports/         Business findings and decision reports
    |-- sql/             Business SQL queries
    |-- src/             Analysis and processing scripts
    |-- .streamlit/      Dashboard configuration
    |-- requirements.txt
    |-- README.md

## Run Locally

Install dependencies:

    pip install -r requirements.txt

Prepare the required analytical datasets from the authorized competition data.

Launch the dashboard:

    python -m streamlit run dashboard/app.py

For the optional AI Copilot, configure GROQ_API_KEY in a local .env file or Streamlit Secrets.

Never commit API credentials.

## Reports

- [CFO Decision Memo](reports/Zippto_CFO_Decision_Memo.pdf)
- [AI Judgment Report](reports/Zippto_AI_Judgment_Report.pdf)
- [Business Questions and Answers](reports/business_questions_answers.md)
- [Detailed Data Quality Audit](reports/data_quality_audit_detailed.csv)

## Limitations

- Analysis covers the available 16-week dataset.
- Post-launch experiment observations cover eight weeks.
- Forecasts are conditional on unchanged operating assumptions.
- Allocated fixed costs are not equivalent to incremental cash costs.
- Observational customer behavior does not establish causality.
- AI-generated interpretations may contain errors.

## Author

Muskan

B.Tech - Electronics and Communication Engineering
BIT Mesra

Developed for the India AI Open - Data Analyst Build Challenge.

## Live Dashboard

[Launch Zippto Night Owl Analytics](https://zippto-night-owl-muskan.streamlit.app)

The dashboard is hosted separately using Streamlit Community Cloud.

## Data Availability and Reproducibility

Raw competition datasets, transaction-level Parquet files,
local databases and API credentials are intentionally excluded
from this public repository.

Authorized participants can obtain the original dataset
from the competition platform.

Extract the authorized dataset into `data/raw/`.

From the project root, install dependencies:

    pip install -r requirements.txt

Run the analysis pipeline in the following order:

    python src/01_data_inspection.py
    python src/02_data_cleaning.py
    python src/03_unit_economics.py
    python src/04_sql_setup.py
    python src/05_sql_validation.py
    python src/06_business_questions.py
    python src/07_experiment_analysis.py
    python src/08_final_data_quality.py
    python src/09_daytime_spillover.py
    python src/10_four_week_forecast.py
    python src/11_prepare_deployment_data.py

Launch the dashboard:

    python -m streamlit run dashboard/app.py

## Additional Analytical Evidence

| Analysis | Report |
|---|---|
| City profitability | [City Night Economics](reports/city_night_economics.csv) |
| Break-even analysis | [Break-even Scenarios](reports/break_even_analysis.csv) |
| Randomization | [Randomization Tests](reports/randomization_tests.csv) |
| Experiment outcomes | [Statistical Results](reports/experiment_outcome_tests.csv) |
| Bootstrap inference | [Bootstrap Results](reports/experiment_bootstrap_results.csv) |
| Novelty effect | [Novelty Test](reports/experiment_novelty_test.csv) |
| Daytime spillover | [Spillover Analysis](reports/daytime_spillover_notes.md) |
| Four-week forecast | [Forecast Results](reports/forecast_weekly_summary.csv) |
| Forecast methodology | [Methodology](reports/forecast_methodology.md) |
| SQL source | [Business Queries](sql/business_questions.sql) |
| Data validation | [Validation Results](reports/data_quality_validation.csv) |

## Additional Privacy and AI Safeguards

- Aggregated Data Explorer with CSV exports.
- Suppression of groups with fewer than 10 distinct customers.
- AI queries restricted to pre-aggregated analytical tables.
- Joins, subqueries and window functions blocked in generated SQL.
- Session-level and shared process-level API rate limits.
- Privacy-filtered AI results may differ from full dashboard totals.

These safeguards reduce exposure but do not guarantee
complete anonymization or abuse prevention.

