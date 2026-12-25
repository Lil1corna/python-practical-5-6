"""Download GDP per capita data for Ukraine and convert it to CSV."""

import argparse
import csv
import json
import sys
from pathlib import Path
from urllib.request import urlopen
from decimal import Decimal
from urllib.error import URLError

API_URL = (
    "https://api.worldbank.org/v2/country/UKR/indicator/"
    "NY.GDP.PCAP.CD?date=1991:2019&format=json&per_page=100"
)
JSON_FILE = Path("ukraine_gdp.json")
CSV_FILE = Path("ukraine_gdp.csv")
FIELDS = ("year", "gdp_per_capita_usd")


def download_data():
    with urlopen(API_URL, timeout=30) as response:
        return response.read().decode("utf-8")


def convert_data(text):
    data = json.loads(text, parse_float=Decimal)
    if not isinstance(data, list) or len(data) != 2:
        raise ValueError("Unexpected World Bank response.")
    metadata, records = data
    if int(metadata["pages"]) != 1 or not isinstance(records, list):
        raise ValueError("Incomplete World Bank response.")

    rows = []
    for record in records:
        if (record["countryiso3code"] != "UKR"
                or record["indicator"]["id"] != "NY.GDP.PCAP.CD"):
            raise ValueError("Unexpected country or indicator.")
        year = int(record["date"])
        value = record["value"]
        if value is not None and (
            isinstance(value, bool)
            or not isinstance(value, (int, Decimal))
            or not Decimal(value).is_finite()
        ):
            raise ValueError("Invalid GDP value.")
        rows.append((year, "" if value is None else value))

    rows.sort()
    if [year for year, _ in rows] != list(range(1991, 2020)):
        raise ValueError("Expected one record for each year 1991-2019.")
    return rows


def save_files(text, rows):
    JSON_FILE.write_text(text, encoding="utf-8")
    with CSV_FILE.open("w", encoding="utf-8", newline="") as file:
        writer = csv.writer(file)
        writer.writerow(FIELDS)
        writer.writerows(rows)


def main(argv=None):
    parser = argparse.ArgumentParser()
    parser.add_argument("--from-json", type=Path,
                        help="Reuse a previously downloaded API response.")
    args = parser.parse_args(argv)
    try:
        if args.from_json:
            print("Reading saved World Bank response:", args.from_json)
            text = args.from_json.read_text(encoding="utf-8")
        else:
            print("Requesting World Bank data:", API_URL)
            text = download_data()
        rows = convert_data(text)
        save_files(text, rows)

        print("\nContents of", JSON_FILE)
        print(json.dumps(json.loads(JSON_FILE.read_text(encoding="utf-8")),
                         indent=2, ensure_ascii=False))
        print("\nContents of", CSV_FILE)
        print(CSV_FILE.read_text(encoding="utf-8"), end="")
        print("\nSaved", len(rows), "annual records (1991-2019).")
        return 0
    except (URLError, OSError, ValueError, KeyError, TypeError) as error:
        print("Data retrieval or file error:", error, file=sys.stderr)
        return 1


if __name__ == "__main__":
    sys.exit(main())
