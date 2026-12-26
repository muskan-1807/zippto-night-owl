-- ==========================================
-- ZIPPTO NIGHT OWL
-- Mandatory Business Questions
-- ==========================================


-- Q1: Total cleaned delivered orders
-- Across all 16 weeks

SELECT
    COUNT(*) AS total_delivered_orders
FROM orders_cleaned;


-- Q2: Net GMV by city since launch
-- Ranked from highest to lowest

SELECT
    city,
    ROUND(SUM(gmv), 2) AS gross_gmv,
    ROUND(SUM(refund_amount), 2) AS refunds,
    ROUND(SUM(net_gmv), 2) AS net_gmv,
    RANK() OVER (
        ORDER BY SUM(net_gmv) DESC
    ) AS city_rank
FROM orders_economics
GROUP BY city
ORDER BY city_rank;


-- Q3: Percentage of night orders since launch

SELECT
    COUNT(*) AS total_orders,
    COUNT(*) FILTER (
        WHERE hour_band = 'Night'
    ) AS night_orders,
    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE hour_band = 'Night'
        ) / COUNT(*),
        2
    ) AS night_order_share_pct
FROM orders_economics;


-- Q4: Average order value - Night vs Day
-- AOV is based on gross GMV

SELECT
    hour_band,
    COUNT(*) AS total_orders,
    ROUND(SUM(gmv), 2) AS gross_gmv,
    ROUND(AVG(gmv), 2) AS average_order_value
FROM orders_economics
GROUP BY hour_band
ORDER BY hour_band;


-- Q5: On-time delivery percentage
-- Delivered within promised minutes

SELECT
    hour_band,
    COUNT(*) AS total_orders,
    COUNT(*) FILTER (
        WHERE delivered_minutes <= promised_minutes
    ) AS on_time_orders,
    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE delivered_minutes <= promised_minutes
        ) / COUNT(*),
        2
    ) AS on_time_pct
FROM orders_economics
GROUP BY hour_band
ORDER BY hour_band;


-- Q6: Contribution margin per order
-- Including every enabled store-night cost

WITH economics AS (

    SELECT
        'Day' AS hour_band,
        COUNT(*) AS total_orders,
        SUM(net_revenue) AS net_revenue,
        SUM(variable_cost) AS variable_cost,
        0.0 AS fixed_store_cost
    FROM orders_economics
    WHERE hour_band = 'Day'

    UNION ALL

    SELECT
        'Night' AS hour_band,
        SUM(night_order_count) AS total_orders,
        SUM(night_revenue) AS net_revenue,
        SUM(variable_cost) AS variable_cost,
        SUM(fixed_store_cost) AS fixed_store_cost
    FROM store_night_economics

)

SELECT
    hour_band,
    total_orders,
    ROUND(net_revenue, 2) AS net_revenue,
    ROUND(variable_cost, 2) AS variable_cost,
    ROUND(fixed_store_cost, 2) AS fixed_store_cost,
    ROUND(
        net_revenue
        - variable_cost
        - fixed_store_cost,
        2
    ) AS total_contribution_margin,
    ROUND(
        (
            net_revenue
            - variable_cost
            - fixed_store_cost
        ) / NULLIF(total_orders, 0),
        2
    ) AS cm_per_order
FROM economics
ORDER BY hour_band;
-- Q7: City with the lowest contribution
-- margin per night order

SELECT
    city,
    SUM(night_order_count) AS night_orders,
    ROUND(
        SUM(contribution_margin), 2
    ) AS total_contribution_margin,
    ROUND(
        SUM(contribution_margin)
        / NULLIF(SUM(night_order_count), 0),
        2
    ) AS cm_per_night_order
FROM store_night_economics
GROUP BY city
ORDER BY cm_per_night_order ASC
LIMIT 1;


-- Q8: Night customer repeat rate
-- Customers with at least 2 night orders
-- divided by customers with at least 1

WITH customer_night_orders AS (

    SELECT
        customer_id,
        COUNT(*) AS night_orders
    FROM orders_economics
    WHERE hour_band = 'Night'
    GROUP BY customer_id

)

SELECT
    COUNT(*) AS unique_night_customers,
    COUNT(*) FILTER (
        WHERE night_orders >= 2
    ) AS repeat_night_customers,
    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE night_orders >= 2
        ) / NULLIF(COUNT(*), 0),
        2
    ) AS night_repeat_rate_pct
FROM customer_night_orders;


-- Q9: Refunded GMV percentage
-- Night vs Day

SELECT
    hour_band,
    ROUND(SUM(gmv), 2) AS gross_gmv,
    ROUND(SUM(refund_amount), 2) AS refunded_gmv,
    ROUND(
        100.0 * SUM(refund_amount)
        / NULLIF(SUM(gmv), 0),
        2
    ) AS refund_rate_pct
FROM orders_economics
GROUP BY hour_band
ORDER BY hour_band;


-- Q10: Duplicate order records removed

SELECT
    COUNT(*) AS raw_rows,
    COUNT(DISTINCT order_id) AS unique_order_ids,
    COUNT(*) - COUNT(DISTINCT order_id)
        AS duplicate_rows_removed
FROM orders_raw;


-- Q11: Raw timestamps stored in UTC

SELECT
    COUNT(*) AS total_raw_rows,
    COUNT(*) FILTER (
        WHERE created_at LIKE '%Z'
    ) AS utc_timestamp_rows,
    ROUND(
        100.0 * COUNT(*) FILTER (
            WHERE created_at LIKE '%Z'
        ) / COUNT(*),
        2
    ) AS utc_timestamp_pct
FROM orders_raw;


-- Q12: Night orders per assigned user
-- Free delivery vs Control and relative lift

WITH user_orders AS (

    SELECT
        e.customer_id,
        e.experiment_group,
        COUNT(o.order_id) AS night_orders
    FROM experiment_assignment e
    LEFT JOIN orders_economics o
        ON e.customer_id = o.customer_id
        AND o.hour_band = 'Night'
        AND o.created_at_ist >= e.assigned_at
    GROUP BY
        e.customer_id,
        e.experiment_group

),

group_metrics AS (

    SELECT
        experiment_group,
        COUNT(*) AS assigned_users,
        SUM(night_orders) AS total_night_orders,
        AVG(night_orders) AS orders_per_user
    FROM user_orders
    GROUP BY experiment_group

),

control_metric AS (

    SELECT orders_per_user AS control_rate
    FROM group_metrics
    WHERE experiment_group = 'control'

)

SELECT
    g.experiment_group,
    g.assigned_users,
    g.total_night_orders,
    ROUND(g.orders_per_user, 4)
        AS night_orders_per_user,
    ROUND(
        100.0 * (
            g.orders_per_user
            / NULLIF(c.control_rate, 0) - 1
        ),
        2
    ) AS lift_vs_control_pct
FROM group_metrics g
CROSS JOIN control_metric c
ORDER BY g.experiment_group;