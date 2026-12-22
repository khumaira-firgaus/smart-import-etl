"""Validate a monthly-report CSV and generate a PostgreSQL load statement."""
import argparse
import csv
import re
import sys
from datetime import date
from decimal import Decimal
from pathlib import Path

FIELDS = ("property_code", "report_month", "revision", "billing", "collections", "closing_arrears")


def extract(path):
    with path.open(encoding="utf-8-sig", newline="") as source:
        reader = csv.DictReader(source, strict=True)
        if tuple(reader.fieldnames or ()) != FIELDS:
            raise ValueError("Unexpected CSV header")
        rows = list(reader)
    if len(rows) != 1 or None in rows[0] or None in rows[0].values():
        raise ValueError("Expected exactly one complete report row")
    return {k: v.strip() for k, v in rows[0].items()}


def transform(row):
    code = row["property_code"].upper()
    if not re.fullmatch(r"[A-Z0-9][A-Z0-9_-]{0,31}", code):
        raise ValueError("Invalid property code")
    month = row["report_month"]
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}", month):
        raise ValueError("Expected report_month in YYYY-MM format")
    month_start = date.fromisoformat(month + "-01")
    rev = row["revision"]
    if not re.fullmatch(r"[1-9][0-9]{0,9}", rev) or int(rev) > 2147483647:
        raise ValueError("Invalid positive revision")
    amounts = []
    for field in FIELDS[3:]:
        value = row[field]
        if not re.fullmatch(r"[0-9]{1,14}(\.[0-9]{1,2})?", value):
            raise ValueError(f"{field} must be a non-negative amount with at most two decimals")
        amounts.append(Decimal(value))
    return code, month_start, int(rev), amounts


def load_statement(path):
    code, month, revision, amounts = transform(extract(path))
    # Only a whitelisted identifier, a Python date and validated numerics
    # enter this statement. No unrestricted source strings are interpolated.
    values = ", ".join(format(value, ".2f") for value in amounts)
    return f"SELECT monthly_etl.load_report('{code}', DATE '{month}', {revision}, {values});"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("csv", type=Path)
    args = parser.parse_args()
    try:
        print(load_statement(args.csv))
    except (OSError, UnicodeError, ValueError, csv.Error) as exc:
        print(f"Rejected {args.csv.name}: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    sys.exit(main())
