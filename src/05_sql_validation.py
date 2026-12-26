import duckdb
import pandas as pd

con = duckdb.connect("data/zippto.duckdb")

# ==========================================
# 1. Primary key validations
# ==========================================

print("\n--- PRIMARY KEY VALIDATION ---")

key_checks = {
    "customers": "customer_id",
    "experiment_assignment": "customer_id",
    "stores": "store_id",
    "riders": "rider_id",
    "orders_cleaned": "order_id",
    "orders_economics": "order_id"
}

for table, key in key_checks.items():

    result = con.execute(f"""
        SELECT
            COUNT(*) AS total_rows,
            COUNT(DISTINCT {key}) AS unique_ids,
            COUNT(*) - COUNT({key}) AS null_ids,
            COUNT({key}) - COUNT(DISTINCT {key})
                AS duplicate_ids
        FROM {table}
    """).df()

    print(f"\n{table}:")
    print(result.to_string(index=False))


# ==========================================
# 2. Foreign key validations
# ==========================================

print("\n--- FOREIGN KEY VALIDATION ---")

relationships = [
    ("orders_cleaned", "customers", "customer_id"),
    ("orders_cleaned", "stores", "store_id"),
    ("orders_cleaned", "riders", "rider_id"),
    ("customers", "experiment_assignment", "customer_id"),
    ("experiment_assignment", "customers", "customer_id")
]

for left, right, key in relationships:

    unmatched = con.execute(f"""
        SELECT COUNT(*)
        FROM {left} AS a
        LEFT JOIN {right} AS b
            ON a.{key} = b.{key}
        WHERE b.{key} IS NULL
    """).fetchone()[0]

    print(f"{left} -> {right}: {unmatched} unmatched")


# ==========================================
# 3. Experiment group distribution
# ==========================================

print("\n--- EXPERIMENT GROUP DISTRIBUTION ---")

print(con.execute("""
    SELECT
        experiment_group,
        COUNT(*) AS assigned_users,
        ROUND(
            100.0 * COUNT(*) /
            SUM(COUNT(*)) OVER (), 2
        ) AS percentage
    FROM experiment_assignment
    GROUP BY experiment_group
""").df().to_string(index=False))


# ==========================================
# 4. Experiment assignment dates
# ==========================================

print("\n--- EXPERIMENT ASSIGNMENT DATES ---")

print(con.execute("""
    SELECT
        assigned_at,
        COUNT(*) AS assigned_users
    FROM experiment_assignment
    GROUP BY assigned_at
    ORDER BY assigned_at
""").df().to_string(index=False))


# ==========================================
# 5. City-wise experiment distribution
# ==========================================

print("\n--- CITY WISE EXPERIMENT DISTRIBUTION ---")

print(con.execute("""
    SELECT
        c.city,
        e.experiment_group,
        COUNT(*) AS assigned_users
    FROM customers c
    JOIN experiment_assignment e
        ON c.customer_id = e.customer_id
    GROUP BY c.city, e.experiment_group
    ORDER BY c.city, e.experiment_group
""").df().to_string(index=False))


# ==========================================
# 6. Dimension missing values
# ==========================================

print("\n--- DIMENSION MISSING VALUES ---")

for table in [
    "customers",
    "experiment_assignment",
    "stores",
    "riders"
]:
    df = con.execute(f"SELECT * FROM {table}").df()

    print(f"\n{table}:")
    print(df.isna().sum().to_string())

con.close()

print("\nDatabase validation checks completed!")