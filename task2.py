"""Find the lowest and highest GDP per capita values in the CSV."""

import csv
import sys
from decimal import Decimal, InvalidOperation
from pathlib import Path
from task1 import CSV_FILE, FIELDS

RESULT_FILE = Path("gdp_extremes.csv")


def find_extremes(filename):
    values = []
    with filename.open(encoding="utf-8", newline="") as file:
        reader = csv.DictReader(file)
        if reader.fieldnames != list(FIELDS):
            raise ValueError("Unexpected CSV headers.")
        for row in reader:
            year = int(row["year"])
            raw_value = row["gdp_per_capita_usd"]
            if raw_value is None:
                raise ValueError("Incomplete CSV row.")
            if not raw_value.strip():
                continue
            value = Decimal(raw_value)
            if not value.is_finite():
                raise ValueError("Invalid GDP value.")
            values.append((year, value))

    if not values:
        raise ValueError("No numeric GDP values found.")

    lowest = min(value for _, value in values)
    highest = max(value for _, value in values)
    results = []
    for label, target in (("Minimum", lowest), ("Maximum", highest)):
        for year, value in sorted(values):
            if value == target:
                results.append((label, year, value))
    return results


def save_results(results):
    with RESULT_FILE.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(("result", *FIELDS))
        writer.writerows(results)


def main():
    try:
        results = find_extremes(CSV_FILE)
        save_results(results)
        print("GDP per capita in Ukraine (1991-2019)")
        for label, year, value in results:
            print(f"{label}: {year}, {value:,.2f} USD")
        print("\nContents of", RESULT_FILE)
        print(RESULT_FILE.read_text(encoding="utf-8"), end="")
        return 0
    except (OSError, ValueError, InvalidOperation, TypeError) as error:
        print("CSV processing error:", error, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
