
import csv
import sqlite3
from pathlib import Path
from datetime import datetime 
import math

# Find the project folder
BASE_DIR = Path(__file__).resolve().parent.parent

# Define where our files live
CSV_PATH = BASE_DIR / "data" / "sample" / "transactions.csv"
DB_PATH = BASE_DIR / "data" / "budget.db"
REJECTS_PATH = BASE_DIR / "data" / "rejects.csv"

# Connect to SQLite (creates database if missing)
with sqlite3.connect(DB_PATH) as conn:

    # Create transactions table if it doesn't exist
    conn.execute("""
        CREATE TABLE IF NOT EXISTS transactions (
            transaction_id TEXT PRIMARY KEY,
            date TEXT,
            description TEXT,
            amount REAL,
            category TEXT
        )
    """)

    # Read transactions from CSV
    with open(CSV_PATH, newline="", encoding="utf-8") as file:
        reader = csv.DictReader(file)

        loaded = 0
        skipped = 0 
        rejected = 0 
        rejected_rows = []

        for row in reader:
            required_fields = [
                "transaction_id",
                "date",
                "description",
                "amount",
                "category"
            ]

            if any(not row.get(field) or not row[field].strip()
                for field in required_fields):
                print(f"Skipping row with missing required fields: {row}")
                rejected += 1
                rejected_rows.append({**row, "reason": "Missing required field"})
                continue

            # Validate the transaction amount
            try:
                amount = float(row["amount"])

            except ValueError:
                print(f"Skipping row with invalid amount: {row}")
                rejected += 1 
                rejected_rows.append({**row, "reason": "Invalid amount"})
                continue

            # Validate the amount is finite
            if not math.isfinite(amount):
                print(f"Skipping row with non-finite amount: {row}")
                rejected += 1
                rejected_rows.append({**row, "reason": "Non-finite amount"})
                continue

            # Validate the transaction date
            try:
                datetime.strptime(row["date"], "%Y-%m-%d")

            except ValueError:
                print(f"Skipping row with invalid date: {row}")
                rejected += 1
                rejected_rows.append({**row, "reason": "Invalid date"})
                continue

            
            cursor = conn.execute("""
                INSERT OR IGNORE INTO transactions
                (transaction_id, date, description, amount, category)
                VALUES (?, ?, ?, ?, ?)
            """, (
                row["transaction_id"],
                row["date"],
                row["description"],
                amount,
                row["category"]
            ))

            if cursor.rowcount == 1:
                loaded += 1
            else:
                skipped += 1




    # Save rejected transactions to a CSV file
    with open(REJECTS_PATH, "w", newline="", encoding="utf-8") as file:
        fieldnames = [
            "transaction_id",
            "date",
            "description",
            "amount",
            "category",
            "reason"
        ]

        writer = csv.DictWriter(
            file,
            fieldnames=fieldnames,
            extrasaction="ignore"
        )

        writer.writeheader()
        writer.writerows(rejected_rows)


    # Count transactions currently in database
    count = conn.execute(
        "SELECT COUNT(*) FROM transactions"
    ).fetchone()[0]

    print(f"Total transactions in database: {count}")
    print(f"Loaded: {loaded}")
    print(f"Skipped (duplicates): {skipped}")
    print(f"Rejected: {rejected}")
