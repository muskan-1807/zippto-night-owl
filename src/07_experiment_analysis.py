import duckdb
import pandas as pd
import numpy as np

from scipy import stats
from pathlib import Path

REPORT_DIR = Path("reports")
CLEAN_DIR = Path("data/cleaned")

con = duckdb.connect("data/zippto.duckdb")

# ==========================================
# 1. Customer-level experiment dataset
# ==========================================

experiment = con.execute("""

WITH pre_launch AS (

    SELECT
        customer_id,
        COUNT(*) AS pre_orders,
        SUM(gmv) AS pre_gmv,
        SUM(net_gmv) AS pre_net_gmv
    FROM orders_cleaned
    WHERE since_launch = FALSE
    GROUP BY customer_id

),

post_launch_night AS (

    SELECT
        customer_id,
        COUNT(*) AS night_orders,
        SUM(gmv) AS night_gmv,
        SUM(net_gmv) AS night_net_gmv,
        SUM(discount) AS night_discount,
        SUM(delivery_fee) AS night_delivery_fee,
        SUM(net_revenue) AS night_revenue,
        SUM(variable_cost) AS night_variable_cost,
        SUM(allocated_store_cost) AS night_store_cost,
        SUM(cm_before_store_cost) AS night_variable_cm,
        SUM(contribution_margin) AS night_cm,
        SUM(refund_amount) AS night_refunds
    FROM orders_economics
    WHERE hour_band = 'Night'
    GROUP BY customer_id

),

post_launch_day AS (

    SELECT
        customer_id,
        COUNT(*) AS post_day_orders,
        SUM(gmv) AS post_day_gmv,
        SUM(contribution_margin) AS post_day_cm
    FROM orders_economics
    WHERE hour_band = 'Day'
    GROUP BY customer_id

)

SELECT
    e.customer_id,
    e.experiment_group,
    e.assigned_at,
    c.city,
    c.signup_date,

    COALESCE(p.pre_orders, 0) AS pre_orders,
    COALESCE(p.pre_gmv, 0) AS pre_gmv,
    COALESCE(p.pre_net_gmv, 0) AS pre_net_gmv,

    COALESCE(n.night_orders, 0) AS night_orders,
    COALESCE(n.night_gmv, 0) AS night_gmv,
    COALESCE(n.night_net_gmv, 0) AS night_net_gmv,
    COALESCE(n.night_discount, 0) AS night_discount,
    COALESCE(n.night_delivery_fee, 0) AS night_delivery_fee,
    COALESCE(n.night_revenue, 0) AS night_revenue,
    COALESCE(n.night_variable_cost, 0) AS night_variable_cost,
    COALESCE(n.night_store_cost, 0) AS night_store_cost,
    COALESCE(n.night_variable_cm, 0) AS night_variable_cm,
    COALESCE(n.night_cm, 0) AS night_cm,
    COALESCE(n.night_refunds, 0) AS night_refunds,

    COALESCE(d.post_day_orders, 0) AS post_day_orders,
    COALESCE(d.post_day_gmv, 0) AS post_day_gmv,
    COALESCE(d.post_day_cm, 0) AS post_day_cm

FROM experiment_assignment e

JOIN customers c
    ON e.customer_id = c.customer_id

LEFT JOIN pre_launch p
    ON e.customer_id = p.customer_id

LEFT JOIN post_launch_night n
    ON e.customer_id = n.customer_id

LEFT JOIN post_launch_day d
    ON e.customer_id = d.customer_id

""").df()

# ==========================================
# 2. Customer behaviour features
# ==========================================

experiment["night_converted"] = (
    experiment["night_orders"] > 0
).astype(int)

experiment["night_repeat"] = (
    experiment["night_orders"] >= 2
).astype(int)

experiment["pre_active"] = (
    experiment["pre_orders"] > 0
).astype(int)

experiment["customer_tenure_days"] = (
    pd.to_datetime(experiment["assigned_at"])
    - pd.to_datetime(experiment["signup_date"])
).dt.days

experiment["total_post_orders"] = (
    experiment["night_orders"]
    + experiment["post_day_orders"]
)

experiment["total_post_cm"] = (
    experiment["night_cm"]
    + experiment["post_day_cm"]
)

# ==========================================
# 3. Dataset validations
# ==========================================

assert len(experiment) == 42000

assert experiment["customer_id"].is_unique

assert experiment.isna().sum().sum() == 0

assert experiment["night_orders"].sum() == 29343

assert experiment["post_day_orders"].sum() == 144383

assert experiment["pre_orders"].sum() == 143255

assert experiment["night_converted"].sum() == 8968

assert experiment["night_repeat"].sum() == 7687

assert np.isclose(
    experiment["night_cm"].sum(),
    -631513.43,
    atol=0.01
)

# ==========================================
# 4. Initial experiment summary
# ==========================================

print("\n--- EXPERIMENT DATASET ---")

print("Dataset shape:", experiment.shape)
print("Unique customers:",
      experiment["customer_id"].nunique())

print("Missing values:",
      experiment.isna().sum().sum())

print("\nExperiment groups:")
print(experiment["experiment_group"].value_counts())

print("\n--- CUSTOMER LEVEL SUMMARY ---")

group_summary = experiment.groupby(
    "experiment_group"
).agg(
    assigned_users=("customer_id", "count"),
    pre_orders=("pre_orders", "sum"),
    night_orders=("night_orders", "sum"),
    night_customers=("night_converted", "sum"),
    repeat_customers=("night_repeat", "sum"),
    total_night_gmv=("night_gmv", "sum"),
    total_night_cm=("night_cm", "sum"),
    post_day_orders=("post_day_orders", "sum")
)

print(group_summary.round(2).to_string())

print("\n--- CUSTOMER TENURE CHECK ---")

print(
    experiment["customer_tenure_days"]
    .describe().round(2)
)

print("Customers signed up after assignment:",
      (experiment["customer_tenure_days"] < 0).sum())

# Export customer-level dataset
experiment.to_parquet(
    CLEAN_DIR / "experiment_customer_level.parquet",
    index=False
)

con.close()

print("\nCustomer-level dataset exported successfully!")
print("All experiment dataset validations passed!")
# ==========================================
# 5. RANDOMIZATION VALIDITY
# ==========================================

ALPHA = 0.05

control = experiment[
    experiment["experiment_group"] == "control"
].copy()

treatment = experiment[
    experiment["experiment_group"] == "free_delivery"
].copy()

randomization_results = []

# ==========================================
# 5.1 Sample Ratio Mismatch (SRM)
# ==========================================

observed = [
    len(control),
    len(treatment)
]

expected = [
    len(experiment) / 2,
    len(experiment) / 2
]

srm_stat, srm_p = stats.chisquare(
    f_obs=observed,
    f_exp=expected
)

print("\n--- SAMPLE RATIO MISMATCH TEST ---")

print("Observed:", observed)
print("Expected:", expected)
print("Chi-square statistic:", round(srm_stat, 4))
print("P-value:", round(srm_p, 6))

print(
    "Result:",
    "No significant SRM detected"
    if srm_p >= ALPHA
    else "Potential sample ratio mismatch"
)

randomization_results.append({
    "test": "Sample Ratio Mismatch",
    "statistic": srm_stat,
    "p_value": srm_p,
    "result": (
        "No significant imbalance"
        if srm_p >= ALPHA
        else "Significant imbalance"
    )
})

# ==========================================
# 5.2 City distribution balance
# ==========================================

city_table = pd.crosstab(
    experiment["city"],
    experiment["experiment_group"]
)

city_chi2, city_p, city_dof, city_expected = (
    stats.chi2_contingency(city_table)
)

print("\n--- CITY DISTRIBUTION BALANCE ---")

print(city_table)

print("\nCity distribution percentages:")

print(
    (
        city_table
        .div(city_table.sum(axis=0), axis=1)
        * 100
    ).round(2)
)

print("\nChi-square statistic:", round(city_chi2, 4))
print("Degrees of freedom:", city_dof)
print("P-value:", round(city_p, 6))

randomization_results.append({
    "test": "City Distribution",
    "statistic": city_chi2,
    "p_value": city_p,
    "result": (
        "No significant imbalance"
        if city_p >= ALPHA
        else "Significant imbalance"
    )
})

# ==========================================
# 5.3 Pre-launch behaviour balance
# ==========================================

baseline_metrics = {
    "pre_orders": "Pre-launch orders per user",
    "pre_gmv": "Pre-launch GMV per user",
    "pre_net_gmv": "Pre-launch net GMV per user",
    "pre_active": "Pre-launch active user rate",
    "customer_tenure_days": "Customer tenure"
}

balance_rows = []

for column, metric_name in baseline_metrics.items():

    c = control[column].astype(float)
    t = treatment[column].astype(float)

    c_mean = c.mean()
    t_mean = t.mean()

    difference = t_mean - c_mean

    # Welch's independent samples t-test
    t_stat, p_value = stats.ttest_ind(
        t,
        c,
        equal_var=False
    )

    # Standardized mean difference
    pooled_sd = np.sqrt(
        (t.var(ddof=1) + c.var(ddof=1)) / 2
    )

    smd = (
        difference / pooled_sd
        if pooled_sd > 0
        else np.nan
    )

    balance_rows.append({
        "metric": metric_name,
        "control_mean": c_mean,
        "treatment_mean": t_mean,
        "difference": difference,
        "t_statistic": t_stat,
        "p_value": p_value,
        "smd": smd,
        "statistical_result": (
            "No significant difference"
            if p_value >= ALPHA
            else "Significant difference"
        ),
        "practical_balance": (
            "Balanced"
            if abs(smd) < 0.1
            else "Potential imbalance"
        )
    })

baseline_balance = pd.DataFrame(balance_rows)

print("\n--- PRE-LAUNCH BASELINE BALANCE ---")

print(
    baseline_balance.round(6)
    .to_string(index=False)
)

# ==========================================
# 5.4 Export randomization results
# ==========================================

randomization_df = pd.DataFrame(
    randomization_results
)

randomization_df.to_csv(
    REPORT_DIR / "randomization_tests.csv",
    index=False
)

baseline_balance.to_csv(
    REPORT_DIR / "baseline_balance.csv",
    index=False
)

city_table.to_csv(
    REPORT_DIR / "experiment_city_distribution.csv"
)

print("\n--- RANDOMIZATION SUMMARY ---")

print(randomization_df.round(6).to_string(index=False))

print(
    "\nBaseline metrics with absolute SMD >= 0.1:",
    (baseline_balance["smd"].abs() >= 0.1).sum()
)

print("\nRandomization reports exported successfully!")
# ==========================================
# 6. EXPERIMENT OUTCOME ANALYSIS
# ==========================================

outcome_rows = []

# ==========================================
# 6.1 Difference in means with 95% CI
# ==========================================

def compare_means(
    metric_name,
    column,
    multiplier=1,
    unit=""
):

    c = control[column].astype(float).to_numpy()
    t = treatment[column].astype(float).to_numpy()

    c_mean = np.mean(c)
    t_mean = np.mean(t)

    difference = t_mean - c_mean

    c_var = np.var(c, ddof=1)
    t_var = np.var(t, ddof=1)

    # Welch's standard error
    c_se2 = c_var / len(c)
    t_se2 = t_var / len(t)

    se = np.sqrt(c_se2 + t_se2)

    # Welch-Satterthwaite degrees of freedom
    dof = (
        (c_se2 + t_se2) ** 2
        / (
            c_se2 ** 2 / (len(c) - 1)
            + t_se2 ** 2 / (len(t) - 1)
        )
    )

    critical_value = stats.t.ppf(
        0.975,
        df=dof
    )

    ci_lower = difference - critical_value * se
    ci_upper = difference + critical_value * se

    t_stat, p_value = stats.ttest_ind(
        t,
        c,
        equal_var=False
    )

    relative_lift = (
        100 * difference / c_mean
        if c_mean > 0
        else np.nan
    )

    return {
        "metric": metric_name,
        "unit": unit,
        "control": c_mean * multiplier,
        "free_delivery": t_mean * multiplier,
        "absolute_difference": difference * multiplier,
        "relative_lift_pct": relative_lift,
        "ci_lower_95": ci_lower * multiplier,
        "ci_upper_95": ci_upper * multiplier,
        "p_value": p_value,
        "significant": p_value < ALPHA
    }


# ==========================================
# 6.2 Conversion rate
# ==========================================

outcome_rows.append(
    compare_means(
        "Night conversion rate",
        "night_converted",
        multiplier=100,
        unit="% / percentage points"
    )
)

# ==========================================
# 6.3 Order frequency
# ==========================================

outcome_rows.append(
    compare_means(
        "Night orders per assigned user",
        "night_orders",
        unit="orders/user"
    )
)

# ==========================================
# 6.4 Repeat conversion
# ==========================================

outcome_rows.append(
    compare_means(
        "Users with 2+ night orders",
        "night_repeat",
        multiplier=100,
        unit="% / percentage points"
    )
)

# ==========================================
# 6.5 GMV per assigned user
# ==========================================

outcome_rows.append(
    compare_means(
        "Night GMV per assigned user",
        "night_gmv",
        unit="INR/user"
    )
)

# ==========================================
# 6.6 Contribution margin
# ==========================================

outcome_rows.append(
    compare_means(
        "Night variable CM per assigned user",
        "night_variable_cm",
        unit="INR/user"
    )
)

outcome_rows.append(
    compare_means(
        "Night allocated CM per assigned user",
        "night_cm",
        unit="INR/user"
    )
)

# ==========================================
# 6.7 Daytime spillover
# ==========================================

outcome_rows.append(
    compare_means(
        "Day orders per assigned user",
        "post_day_orders",
        unit="orders/user"
    )
)

# ==========================================
# 6.8 Overall business impact
# ==========================================

outcome_rows.append(
    compare_means(
        "Total post-launch CM per assigned user",
        "total_post_cm",
        unit="INR/user"
    )
)

outcome_results = pd.DataFrame(outcome_rows)

print("\n--- EXPERIMENT OUTCOME TESTS ---")

print(
    outcome_results.round(6)
    .to_string(index=False)
)

# ==========================================
# 6.9 Descriptive group-level metrics
# ==========================================

metrics_rows = []

for group, df in experiment.groupby(
    "experiment_group"
):

    users = len(df)
    orders = df["night_orders"].sum()
    converted = df["night_converted"].sum()
    repeated = df["night_repeat"].sum()

    metrics_rows.append({
        "experiment_group": group,
        "assigned_users": users,
        "night_customers": converted,
        "night_orders": orders,

        "conversion_rate_pct":
            100 * converted / users,

        "orders_per_assigned_user":
            orders / users,

        "orders_per_night_customer":
            orders / converted,

        "repeat_rate_pct":
            100 * repeated / converted,

        "night_aov":
            df["night_gmv"].sum() / orders,

        "delivery_fee_per_order":
            df["night_delivery_fee"].sum() / orders,

        "variable_cm_per_order":
            df["night_variable_cm"].sum() / orders,

        "allocated_cm_per_order":
            df["night_cm"].sum() / orders,

        "total_night_cm":
            df["night_cm"].sum(),

        "night_cm_per_assigned_user":
            df["night_cm"].sum() / users
    })

experiment_metrics = pd.DataFrame(metrics_rows)

print("\n--- EXPERIMENT GROUP METRICS ---")

print(
    experiment_metrics.round(4)
    .to_string(index=False)
)

# ==========================================
# 6.10 Incremental financial impact
# ==========================================

c_orders_per_user = control["night_orders"].mean()
t_orders_per_user = treatment["night_orders"].mean()

incremental_orders = (
    t_orders_per_user - c_orders_per_user
) * len(treatment)

incremental_variable_cm = (
    treatment["night_variable_cm"].mean()
    - control["night_variable_cm"].mean()
) * len(treatment)

incremental_allocated_cm = (
    treatment["night_cm"].mean()
    - control["night_cm"].mean()
) * len(treatment)

print("\n--- ESTIMATED INCREMENTAL IMPACT ---")

print(
    "Incremental night orders:",
    round(incremental_orders, 2)
)

print(
    "Incremental variable contribution:",
    round(incremental_variable_cm, 2)
)

print(
    "Incremental allocated contribution:",
    round(incremental_allocated_cm, 2)
)

if incremental_orders > 0:

    print(
        "Variable contribution per incremental order:",
        round(
            incremental_variable_cm
            / incremental_orders,
            2
        )
    )

# ==========================================
# 6.11 Export results
# ==========================================

outcome_results.to_csv(
    REPORT_DIR / "experiment_outcome_tests.csv",
    index=False
)

experiment_metrics.to_csv(
    REPORT_DIR / "experiment_group_metrics.csv",
    index=False
)

pd.DataFrame([{
    "incremental_night_orders":
        incremental_orders,
    "incremental_variable_cm":
        incremental_variable_cm,
    "incremental_allocated_cm":
        incremental_allocated_cm
}]).to_csv(
    REPORT_DIR / "experiment_incremental_impact.csv",
    index=False
)

print("\nExperiment outcome reports exported successfully!")
# ==========================================
# 7. CUSTOMER LEVEL BOOTSTRAP
# ==========================================

from statsmodels.stats.multitest import multipletests

N_BOOTSTRAP = 2000
rng = np.random.default_rng(42)

ratio_metrics = {
    "Night AOV": "night_gmv",
    "Variable CM per night order": "night_variable_cm",
    "Allocated CM per night order": "night_cm"
}

numerator_columns = list(ratio_metrics.values())

bootstrap_columns = [
    "night_orders"
] + numerator_columns

c_data = control[bootstrap_columns].to_numpy(
    dtype=float
)

t_data = treatment[bootstrap_columns].to_numpy(
    dtype=float
)

c_bootstrap = np.empty(
    (N_BOOTSTRAP, len(ratio_metrics))
)

t_bootstrap = np.empty(
    (N_BOOTSTRAP, len(ratio_metrics))
)

print("\n--- CUSTOMER LEVEL BOOTSTRAP ---")

print("Bootstrap iterations:", N_BOOTSTRAP)
print("Random seed: 42")

# Resample customers, not individual orders

for i in range(N_BOOTSTRAP):

    c_indices = rng.integers(
        0,
        len(c_data),
        size=len(c_data)
    )

    t_indices = rng.integers(
        0,
        len(t_data),
        size=len(t_data)
    )

    c_totals = c_data[c_indices].sum(axis=0)
    t_totals = t_data[t_indices].sum(axis=0)

    c_bootstrap[i] = (
        c_totals[1:] / c_totals[0]
    )

    t_bootstrap[i] = (
        t_totals[1:] / t_totals[0]
    )

    if (i + 1) % 500 == 0:

        print(
            f"Completed {i + 1}/{N_BOOTSTRAP}"
        )

# ==========================================
# 7.1 Bootstrap treatment differences
# ==========================================

bootstrap_rows = []

for j, (metric, column) in enumerate(
    ratio_metrics.items()
):

    c_estimate = (
        control[column].sum()
        / control["night_orders"].sum()
    )

    t_estimate = (
        treatment[column].sum()
        / treatment["night_orders"].sum()
    )

    observed_difference = (
        t_estimate - c_estimate
    )

    bootstrap_differences = (
        t_bootstrap[:, j]
        - c_bootstrap[:, j]
    )

    ci_lower, ci_upper = np.percentile(
        bootstrap_differences,
        [2.5, 97.5]
    )

    bootstrap_se = np.std(
        bootstrap_differences,
        ddof=1
    )

    # Normal approximation using bootstrap SE

    z_statistic = (
        observed_difference / bootstrap_se
    )

    p_value = 2 * stats.norm.sf(
        abs(z_statistic)
    )

    bootstrap_rows.append({
        "metric": metric,
        "control": c_estimate,
        "free_delivery": t_estimate,
        "absolute_difference": observed_difference,
        "bootstrap_se": bootstrap_se,
        "ci_lower_95": ci_lower,
        "ci_upper_95": ci_upper,
        "p_value_approx": p_value,
        "ci_excludes_zero": (
            ci_lower > 0 or ci_upper < 0
        ),
        "bootstrap_iterations": N_BOOTSTRAP
    })

bootstrap_results = pd.DataFrame(
    bootstrap_rows
)

print("\n--- BOOTSTRAP RESULTS ---")

print(
    bootstrap_results.round(6)
    .to_string(index=False)
)

bootstrap_results.to_csv(
    REPORT_DIR / "experiment_bootstrap_results.csv",
    index=False
)

# ==========================================
# 7.2 Multiple testing correction
# ==========================================

all_tests = pd.concat([

    outcome_results[
        ["metric", "p_value"]
    ],

    bootstrap_results[
        ["metric", "p_value_approx"]
    ].rename(
        columns={"p_value_approx": "p_value"}
    )

], ignore_index=True)

reject, adjusted_p, _, _ = multipletests(
    all_tests["p_value"],
    alpha=0.05,
    method="holm"
)

all_tests["adjusted_p_value"] = adjusted_p

all_tests["significant_after_correction"] = reject

print("\n--- MULTIPLE TESTING CORRECTION ---")

print(
    all_tests.to_string(
        index=False,
        float_format=lambda x: f"{x:.6g}"
    )
)

all_tests.to_csv(
    REPORT_DIR / "experiment_adjusted_pvalues.csv",
    index=False
)

print("\nBootstrap and multiple testing reports exported!")
# ==========================================
# 8. BASELINE ADJUSTED SENSITIVITY ANALYSIS
# ==========================================

import statsmodels.formula.api as smf

regression_data = experiment.copy()

# Binary treatment indicator
regression_data["treatment"] = (
    regression_data["experiment_group"]
    == "free_delivery"
).astype(int)

# Outcomes to evaluate
adjusted_metrics = {
    "night_converted": (
        "Night conversion rate", 100
    ),
    "night_orders": (
        "Night orders per assigned user", 1
    ),
    "night_repeat": (
        "Users with 2+ night orders", 100
    ),
    "night_gmv": (
        "Night GMV per assigned user", 1
    ),
    "night_variable_cm": (
        "Night variable CM per assigned user", 1
    ),
    "night_cm": (
        "Night allocated CM per assigned user", 1
    ),
    "post_day_orders": (
        "Day orders per assigned user", 1
    ),
    "total_post_cm": (
        "Total post-launch CM per assigned user", 1
    )
}

adjusted_rows = []

print("\n--- BASELINE ADJUSTED ANALYSIS ---")

for outcome, (metric_name, multiplier) in (
    adjusted_metrics.items()
):

    # Control for pre-treatment characteristics
    formula = (
        f"{outcome} ~ treatment"
        " + pre_orders"
        " + pre_gmv"
        " + pre_active"
        " + customer_tenure_days"
        " + C(city)"
    )

    # OLS with heteroskedasticity-robust errors
    model = smf.ols(
        formula=formula,
        data=regression_data
    ).fit(cov_type="HC3")

    coefficient = model.params["treatment"]

    p_value = model.pvalues["treatment"]

    confidence_interval = (
        model.conf_int().loc["treatment"]
    )

    unadjusted_effect = (
        treatment[outcome].mean()
        - control[outcome].mean()
    )

    adjusted_rows.append({
        "metric": metric_name,

        "unadjusted_effect":
            unadjusted_effect * multiplier,

        "adjusted_effect":
            coefficient * multiplier,

        "ci_lower_95":
            confidence_interval.iloc[0]
            * multiplier,

        "ci_upper_95":
            confidence_interval.iloc[1]
            * multiplier,

        "p_value": p_value,

        "significant":
            p_value < ALPHA,

        "r_squared":
            model.rsquared,

        "sample_size":
            int(model.nobs)
    })

adjusted_results = pd.DataFrame(
    adjusted_rows
)

# Multiple testing correction
reject, adjusted_p, _, _ = multipletests(
    adjusted_results["p_value"],
    alpha=0.05,
    method="holm"
)

adjusted_results["holm_adjusted_p"] = (
    adjusted_p
)

adjusted_results[
    "significant_after_correction"
] = reject

print(
    adjusted_results.to_string(
        index=False,
        float_format=lambda x: f"{x:.6g}"
    )
)

# ==========================================
# 8.1 Compare adjusted vs unadjusted results
# ==========================================

print("\n--- ROBUSTNESS CHECK ---")

for _, row in adjusted_results.iterrows():

    same_direction = (
        np.sign(row["unadjusted_effect"])
        == np.sign(row["adjusted_effect"])
    )

    print(
        row["metric"],
        ":",
        "Consistent direction"
        if same_direction
        else "Direction changed"
    )

# ==========================================
# 8.2 Export adjusted results
# ==========================================

adjusted_results.to_csv(
    REPORT_DIR / "experiment_adjusted_effects.csv",
    index=False
)

print(
    "\nBaseline-adjusted analysis "
    "exported successfully!"
)
# ==========================================
# 9. WEEKLY TRENDS AND NOVELTY EFFECT
# ==========================================

con = duckdb.connect("data/zippto.duckdb")

weekly_orders = con.execute("""
    SELECT
        customer_id,
        launch_week,
        COUNT(*) AS night_orders,
        SUM(gmv) AS night_gmv,
        SUM(cm_before_store_cost) AS variable_cm,
        SUM(contribution_margin) AS allocated_cm
    FROM orders_economics
    WHERE hour_band = 'Night'
    GROUP BY customer_id, launch_week
""").df()

con.close()

# ==========================================
# 9.1 Complete customer-week panel
# ==========================================

weeks = pd.DataFrame({
    "launch_week": range(1, 9)
})

weekly_panel = experiment[
    ["customer_id", "experiment_group"]
].merge(
    weeks,
    how="cross"
)

weekly_panel = weekly_panel.merge(
    weekly_orders,
    on=["customer_id", "launch_week"],
    how="left",
    validate="one_to_one"
)

weekly_columns = [
    "night_orders",
    "night_gmv",
    "variable_cm",
    "allocated_cm"
]

weekly_panel[weekly_columns] = (
    weekly_panel[weekly_columns].fillna(0)
)

weekly_panel["converted"] = (
    weekly_panel["night_orders"] > 0
).astype(int)

assert len(weekly_panel) == 42000 * 8

assert weekly_panel["night_orders"].sum() == 29343

assert np.isclose(
    weekly_panel["allocated_cm"].sum(),
    experiment["night_cm"].sum()
)

print("\n--- WEEKLY PANEL VALIDATION ---")

print("Customer-week rows:", len(weekly_panel))

print(
    "Total night orders:",
    weekly_panel["night_orders"].sum()
)

print(
    "Missing values:",
    weekly_panel.isna().sum().sum()
)

# ==========================================
# 9.2 Weekly experiment metrics
# ==========================================

weekly_summary = weekly_panel.groupby(
    ["launch_week", "experiment_group"]
).agg(
    assigned_users=("customer_id", "count"),
    night_orders=("night_orders", "sum"),
    active_users=("converted", "sum"),
    total_gmv=("night_gmv", "sum"),
    variable_cm=("variable_cm", "sum"),
    allocated_cm=("allocated_cm", "sum")
).reset_index()

weekly_summary["orders_per_user"] = (
    weekly_summary["night_orders"]
    / weekly_summary["assigned_users"]
)

weekly_summary["conversion_pct"] = (
    100 * weekly_summary["active_users"]
    / weekly_summary["assigned_users"]
)

weekly_summary["aov"] = (
    weekly_summary["total_gmv"]
    / weekly_summary["night_orders"]
)

weekly_summary["variable_cm_per_user"] = (
    weekly_summary["variable_cm"]
    / weekly_summary["assigned_users"]
)

weekly_summary["allocated_cm_per_order"] = (
    weekly_summary["allocated_cm"]
    / weekly_summary["night_orders"]
)

print("\n--- WEEKLY EXPERIMENT METRICS ---")

print(
    weekly_summary.round(4)
    .to_string(index=False)
)

# ==========================================
# 9.3 Weekly treatment effect with 95% CI
# ==========================================

def weekly_effect(c, t):

    c = np.asarray(c, dtype=float)
    t = np.asarray(t, dtype=float)

    difference = t.mean() - c.mean()

    a = c.var(ddof=1) / len(c)
    b = t.var(ddof=1) / len(t)

    se = np.sqrt(a + b)

    dof = (a + b) ** 2 / (
        a ** 2 / (len(c) - 1)
        + b ** 2 / (len(t) - 1)
    )

    critical = stats.t.ppf(0.975, dof)

    _, p_value = stats.ttest_ind(
        t, c, equal_var=False
    )

    return {
        "control_mean": c.mean(),
        "treatment_mean": t.mean(),
        "absolute_effect": difference,
        "ci_lower_95": difference - critical * se,
        "ci_upper_95": difference + critical * se,
        "p_value": p_value
    }

weekly_effect_rows = []

for week in range(1, 9):

    current = weekly_panel[
        weekly_panel["launch_week"] == week
    ]

    c = current.loc[
        current["experiment_group"] == "control",
        "night_orders"
    ]

    t = current.loc[
        current["experiment_group"] == "free_delivery",
        "night_orders"
    ]

    result = weekly_effect(c, t)

    result["launch_week"] = week

    result["relative_lift_pct"] = (
        100 * result["absolute_effect"]
        / result["control_mean"]
    )

    weekly_effect_rows.append(result)

weekly_effects = pd.DataFrame(
    weekly_effect_rows
)

reject, corrected_p, _, _ = multipletests(
    weekly_effects["p_value"],
    alpha=0.05,
    method="holm"
)

weekly_effects["holm_adjusted_p"] = corrected_p

weekly_effects["significant"] = reject

print("\n--- WEEKLY TREATMENT EFFECTS ---")

print(
    weekly_effects.round(6)
    .to_string(index=False)
)

# ==========================================
# 9.4 Novelty effect test
# ==========================================

# Early period: Weeks 1-2
# Late period: Weeks 7-8

early = weekly_panel[
    weekly_panel["launch_week"].isin([1, 2])
].groupby("customer_id")[
    "night_orders"
].mean().rename("early_orders")

late = weekly_panel[
    weekly_panel["launch_week"].isin([7, 8])
].groupby("customer_id")[
    "night_orders"
].mean().rename("late_orders")

novelty = experiment[
    ["customer_id", "experiment_group"]
].merge(
    early, on="customer_id"
).merge(
    late, on="customer_id"
)

novelty["change"] = (
    novelty["late_orders"]
    - novelty["early_orders"]
)

c_novelty = novelty[
    novelty["experiment_group"] == "control"
]

t_novelty = novelty[
    novelty["experiment_group"] == "free_delivery"
]

early_effect = (
    t_novelty["early_orders"].mean()
    - c_novelty["early_orders"].mean()
)

late_effect = (
    t_novelty["late_orders"].mean()
    - c_novelty["late_orders"].mean()
)

novelty_result = weekly_effect(
    c_novelty["change"],
    t_novelty["change"]
)

novelty_result["early_treatment_effect"] = (
    early_effect
)

novelty_result["late_treatment_effect"] = (
    late_effect
)

print("\n--- NOVELTY EFFECT TEST ---")

print(
    "Early treatment effect:",
    round(early_effect, 6)
)

print(
    "Late treatment effect:",
    round(late_effect, 6)
)

print(
    "Change in treatment effect:",
    round(novelty_result["absolute_effect"], 6)
)

print(
    "95% confidence interval:",
    round(novelty_result["ci_lower_95"], 6),
    "to",
    round(novelty_result["ci_upper_95"], 6)
)

print(
    "P-value:",
    round(novelty_result["p_value"], 6)
)

if novelty_result["p_value"] < 0.05:

    if novelty_result["absolute_effect"] < 0:

        conclusion = (
            "Significant decline in treatment effect"
        )

    else:

        conclusion = (
            "Significant increase in treatment effect"
        )

else:

    conclusion = (
        "No statistically significant change "
        "in treatment effect"
    )

print("Conclusion:", conclusion)

novelty_result["conclusion"] = conclusion

# ==========================================
# 9.5 Export weekly reports
# ==========================================

weekly_summary.to_csv(
    REPORT_DIR / "experiment_weekly_metrics.csv",
    index=False
)

weekly_effects.to_csv(
    REPORT_DIR / "experiment_weekly_effects.csv",
    index=False
)

pd.DataFrame([novelty_result]).to_csv(
    REPORT_DIR / "experiment_novelty_test.csv",
    index=False
)

weekly_panel.to_parquet(
    CLEAN_DIR / "experiment_weekly_panel.parquet",
    index=False
)

print("\nWeekly and novelty reports exported successfully!")