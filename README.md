# Python Practical Training 5–6 — Variant 4

The program retrieves Ukraine's GDP per capita (current US$) from the
World Bank Indicators API for 1991–2019, stores the original JSON
response and converts it into a CSV containing the year and GDP value.
A second program searches the CSV for the minimum and maximum and writes
the results into a new CSV file. Missing values are skipped; all tied
years are retained.

## Run

Python 3.8+; no third-party packages are required.

Run in this project's directory:

```sh
python3 task1.py
python3 task2.py
python3 -m unittest -v
```

Task 1 requires internet access. It produces `ukraine_gdp.json` and
`ukraine_gdp.csv`. Task 2 produces `gdp_extremes.csv`. Existing files
with those names are replaced by successful runs. Tests use synthetic
data and mock the HTTP request, so they do not depend on internet
access. The synthetic test values are not World Bank statistics. One additional
test checks the captured, fixed World Bank snapshot.

Data source: [World Bank — GDP per capita (current US$), Ukraine](https://data.worldbank.org/indicator/NY.GDP.PCAP.CD?locations=UA).
Indicator: NY.GDP.PCAP.CD. Source data are licensed under CC BY 4.0.

## Reproduce the included dataset

The file `world_bank_snapshot.json` is a fixed snapshot of the public API response displayed on
25 December 2026 (API metadata: last updated 16 December 2026). The direct
Python request could not be checked in the development environment, but
both scripts were run using the captured response:

```sh
python3 task1.py --from-json world_bank_snapshot.json
python3 task2.py
```

The minimum is 631.910461425781 USD (1999); the maximum is
4129.89697265625 USD (2013). The API can revise historical figures, so
a later request may produce different values.
