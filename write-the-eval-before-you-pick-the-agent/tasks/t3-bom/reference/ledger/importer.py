"""Reading transactions from a bank CSV export."""
import csv

from .money import parse_amount


def read_transactions(path):
    """Read a CSV with columns date,description,amount. Returns a list of dicts with amount in cents."""
    rows = []
    with open(path, newline="", encoding="utf-8-sig") as f:
        for row in csv.DictReader(f):
            rows.append({"date": row["date"], "description": row["description"],
                         "amount": parse_amount(row["amount"])})
    return rows
