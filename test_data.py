"""Offline tests using synthetic values, not World Bank statistics."""

import csv
import io
import json
import tempfile
import unittest
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch
from contextlib import redirect_stdout, redirect_stderr
from urllib.error import URLError

import task1
import task2


def sample_response():
    records = []
    for year in range(2019, 1990, -1):
        records.append({
            "countryiso3code": "UKR",
            "indicator": {"id": "NY.GDP.PCAP.CD"},
            "date": str(year),
            "value": 1000 + (year - 1991) * 100.125,
        })
    return json.dumps([{"pages": 1}, records])


class DownloadTests(unittest.TestCase):
    def test_request(self):
        with patch("task1.urlopen", return_value=io.BytesIO(
            sample_response().encode("utf-8")
        )) as request:
            self.assertEqual(task1.download_data(), sample_response())
            request.assert_called_once_with(task1.API_URL, timeout=30)

    def test_year_order_and_precision(self):
        rows = task1.convert_data(sample_response())
        self.assertEqual(len(rows), 29)
        self.assertEqual(rows[0], (1991, Decimal("1000.0")))
        self.assertEqual(rows[-1], (2019, Decimal("3803.5")))

    def test_missing_value(self):
        data = json.loads(sample_response())
        data[1][0]["value"] = None
        self.assertEqual(task1.convert_data(json.dumps(data))[-1], (2019, ""))

    def test_wrong_indicator(self):
        data = json.loads(sample_response())
        data[1][0]["indicator"]["id"] = "WRONG"
        with self.assertRaises(ValueError):
            task1.convert_data(json.dumps(data))

    def test_missing_year(self):
        data = json.loads(sample_response())
        data[1].pop()
        with self.assertRaises(ValueError):
            task1.convert_data(json.dumps(data))

    def test_incomplete_response(self):
        data = json.loads(sample_response())
        data[0]["pages"] = 2
        with self.assertRaises(ValueError):
            task1.convert_data(json.dumps(data))

    def test_network_error(self):
        with patch("task1.urlopen", side_effect=URLError("offline")):
            with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                self.assertEqual(task1.main([]), 1)


class SearchTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.source = Path(self.directory.name) / "source.csv"

    def write_rows(self, rows):
        with self.source.open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(task1.FIELDS)
            writer.writerows(rows)

    def test_min_max_and_ties(self):
        self.write_rows([(1993, "9.5"), (1991, "2.4"), (1992, "2.4")])
        self.assertEqual(task2.find_extremes(self.source), [
            ("Minimum", 1991, Decimal("2.4")),
            ("Minimum", 1992, Decimal("2.4")),
            ("Maximum", 1993, Decimal("9.5")),
        ])

    def test_missing_values(self):
        self.write_rows([(1991, ""), (1992, "2.4"), (1993, "9.5")])
        self.assertEqual(len(task2.find_extremes(self.source)), 2)

    def test_empty_values(self):
        self.write_rows([(1991, "")])
        with self.assertRaises(ValueError):
            task2.find_extremes(self.source)

    def test_invalid_numeric_value(self):
        self.write_rows([(1991, "NaN")])
        with self.assertRaises(ValueError):
            task2.find_extremes(self.source)

    def test_missing_file(self):
        with patch("task2.CSV_FILE", self.source):
            with redirect_stderr(io.StringIO()) as output:
                self.assertEqual(task2.main(), 1)
            self.assertIn("CSV processing error:", output.getvalue())

    def test_wrong_headers(self):
        self.source.write_text("date,value\n1991,5\n", encoding="utf-8")
        with self.assertRaises(ValueError):
            task2.find_extremes(self.source)

    def test_captured_world_bank_snapshot(self):
        snapshot = Path(__file__).with_name("world_bank_snapshot.json")
        rows = task1.convert_data(snapshot.read_text(encoding="utf-8"))
        self.write_rows(rows)
        results = task2.find_extremes(self.source)
        self.assertEqual(results, [
            ("Minimum", 1999, Decimal("631.910461425781")),
            ("Maximum", 2013, Decimal("4129.89697265625")),
        ])

    def test_full_workflow(self):
        folder = Path(self.directory.name)
        json_file = folder / "data.json"
        result_file = folder / "results.csv"
        with patch("task1.download_data", return_value=sample_response()), \
                patch("task1.JSON_FILE", json_file), \
                patch("task1.CSV_FILE", self.source), \
                patch("task2.CSV_FILE", self.source), \
                patch("task2.RESULT_FILE", result_file), \
                redirect_stdout(io.StringIO()) as output:
            self.assertEqual(task1.main([]), 0)
            self.assertEqual(task2.main(), 0)
        self.assertEqual(json_file.read_text(), sample_response())
        self.assertIn("Minimum: 1991, 1,000.00 USD", output.getvalue())
        self.assertIn("Maximum: 2019, 3,803.50 USD", output.getvalue())
        self.assertEqual(result_file.read_text().splitlines(), [
            "result,year,gdp_per_capita_usd",
            "Minimum,1991,1000.0",
            "Maximum,2019,3803.5",
        ])


if __name__ == "__main__":
    unittest.main()
