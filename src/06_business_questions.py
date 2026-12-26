import duckdb
from pathlib import Path

con = duckdb.connect("data/zippto.duckdb")

sql_file = Path("sql/business_questions.sql")

sql_text = sql_file.read_text(encoding="utf-8")

# Extract individual SQL statements
statements = con.extract_statements(sql_text)

print("\n--- MANDATORY BUSINESS QUESTIONS ---")

for i, statement in enumerate(statements, start=1):

    print(f"\n{'=' * 65}")
    print(f"QUESTION {i}")
    print("=" * 65)

    result = con.execute(statement.query).df()

    print(result.to_string(index=False))

con.close()

print("\nAll SQL queries executed successfully!")
import duckdb
import pandas as pd
from pathlib import Path

con = duckdb.connect("data/zippto.duckdb")

REPORT_DIR = Path("reports")
REPORT_DIR.mkdir(parents=True, exist_ok=True)

sql_file = Path("sql/business_questions.sql")
sql_text = sql_file.read_text(encoding="utf-8")

statements = con.extract_statements(sql_text)

questions = [
    "Total cleaned delivered orders across 16 weeks",
    "Net GMV by city since launch, ranked",
    "Percentage of night orders since launch",
    "Average order value: Night vs Day",
    "On-time delivery percentage: Night vs Day",
    "Contribution margin per order: Night vs Day",
    "City with lowest contribution per night order",
    "Night customer repeat rate",
    "Refunded GMV percentage: Night vs Day",
    "Duplicate order records removed",
    "Raw timestamps stored in UTC",
    "Night orders per assigned user and experiment lift"
]

assert len(statements) == len(questions) == 12

answer_rows = []

print("\n--- MANDATORY BUSINESS QUESTIONS ---")

for i, statement in enumerate(statements, start=1):

    query = statement.query
    result = con.execute(query).df()

    print(f"\n{'=' * 65}")
    print(f"QUESTION {i}: {questions[i - 1]}")
    print("=" * 65)
    print(result.to_string(index=False))

    # Export individual question result
    result.to_csv(
        REPORT_DIR / f"Q{i:02d}_result.csv",
        index=False
    )

    # Add question, answer and SQL to combined table
    answer_rows.append({
        "question_id": f"Q{i}",
        "business_question": questions[i - 1],
        "answer": result.to_string(index=False),
        "sql_query": query.strip()
    })

# Create combined answer table
answer_table = pd.DataFrame(answer_rows)

answer_table.to_csv(
    REPORT_DIR / "business_questions_answers.csv",
    index=False
)

# Create readable Markdown report
markdown = [
    "# Zippto Night Owl",
    "## Mandatory Business Questions",
    "",
    "Analysis period: 3 August - 22 November 2026.",
    "Post-launch period: 28 September - 22 November 2026.",
    "All timestamps are interpreted in IST.",
    ""
]

for row in answer_rows:

    markdown.extend([
        f"## {row['question_id']}: "
        f"{row['business_question']}",
        "",
        "### Answer",
        "```text",
        row["answer"],
        "```",
        "",
        "### SQL Query",
        "```sql",
        row["sql_query"],
        "```",
        ""
    ])

(REPORT_DIR / "business_questions_answers.md").write_text(
    "\n".join(markdown),
    encoding="utf-8"
)

con.close()

print("\n--- BUSINESS QUESTION EXPORTS ---")

for path in sorted(REPORT_DIR.glob("Q*_result.csv")):
    print(path)

print(REPORT_DIR / "business_questions_answers.csv")
print(REPORT_DIR / "business_questions_answers.md")

print("\nAll 12 business questions exported successfully!")