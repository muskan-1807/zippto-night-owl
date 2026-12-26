import duckdb
from pathlib import Path

# Project directories
RAW_DIR = Path("data/raw")
CLEAN_DIR = Path("data/cleaned")

# Create persistent DuckDB database
con = duckdb.connect("data/zippto.duckdb")

# Cleaned orders - all 16 weeks
con.execute("""
    CREATE OR REPLACE TABLE orders_cleaned AS
    SELECT *
    FROM read_parquet(
        'data/cleaned/orders_cleaned.parquet'
    )
""")

# Post-launch orders with financial calculations
con.execute("""
    CREATE OR REPLACE TABLE orders_economics AS
    SELECT *
    FROM read_parquet(
        'data/cleaned/orders_economics.parquet'
    )
""")

# Store-night cost ledger
con.execute("""
    CREATE OR REPLACE TABLE store_night_economics AS
    SELECT *
    FROM read_parquet(
        'data/cleaned/store_night_economics.parquet'
    )
""")

# Import raw reference tables
raw_tables = {
    "orders_raw": "orders.csv",
    "customers": "customers.csv",
    "stores": "stores.csv",
    "riders": "riders.csv",
    "experiment_assignment": "experiment_assignment.csv",
    "rider_costs": "cost_rider_by_hour.csv"
}

for table, filename in raw_tables.items():

    con.execute(f"""
        CREATE OR REPLACE TABLE {table} AS
        SELECT *
        FROM read_csv_auto(
            'data/raw/{filename}',
            header=True
        )
    """)

# Preserve original timestamp strings for Q11
con.execute("""
    CREATE OR REPLACE TABLE orders_raw AS
    SELECT *
    FROM read_csv_auto(
        'data/raw/orders.csv',
        header=True,
        types={'created_at': 'VARCHAR'}
    )
""")

# Display all database tables
print("\n--- DATABASE TABLES ---")
print(con.execute("SHOW TABLES").df().to_string(index=False))

# Validate row counts
print("\n--- TABLE ROW COUNTS ---")

tables = con.execute("SHOW TABLES").fetchall()

for (table,) in tables:

    count = con.execute(
        f"SELECT COUNT(*) FROM {table}"
    ).fetchone()[0]

    print(f"{table}: {count:,}")

# Inspect reference table schemas
for table in [
    "customers",
    "experiment_assignment",
    "riders"
]:
    print(f"\n--- {table.upper()} SCHEMA ---")

    print(
        con.execute(
            f"DESCRIBE {table}"
        ).df().to_string(index=False)
    )

    print("\nSample records:")

    print(
        con.execute(
            f"SELECT * FROM {table} LIMIT 5"
        ).df().to_string(index=False)
    )

# Validate key table counts
assert con.execute("""
    SELECT COUNT(*) FROM orders_cleaned
""").fetchone()[0] == 316981

assert con.execute("""
    SELECT COUNT(*) FROM orders_economics
""").fetchone()[0] == 173726

assert con.execute("""
    SELECT COUNT(*) FROM store_night_economics
""").fetchone()[0] == 896

con.close()

print("\nDuckDB database created successfully!")