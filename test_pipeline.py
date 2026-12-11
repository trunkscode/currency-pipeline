import os
import sqlite3
import tempfile
import unittest
from unittest.mock import patch

import pipeline


class TransformTests(unittest.TestCase):
    def test_flattens_nested_data_into_rows(self):
        data = {
            "base": "USD",
            "rates": {
                "2026-12-09": {"EUR": 0.9, "INR": 92.0},
                "2026-12-10": {"EUR": 0.91, "INR": 93.0},
            },
        }
        rows = pipeline.transform(data)
        self.assertEqual(len(rows), 4)
        self.assertIn(("2026-12-09", "USD", "EUR", 0.9), rows)

    def test_drops_missing_and_invalid_rates(self):
        data = {
            "base": "USD",
            "rates": {"2026-12-10": {"EUR": None, "GBP": 0, "INR": -1, "JPY": 150.0}},
        }
        rows = pipeline.transform(data)
        self.assertEqual(rows, [("2026-12-10", "USD", "JPY", 150.0)])

    def test_rounds_to_four_decimals(self):
        data = {"base": "USD", "rates": {"2026-12-10": {"EUR": 0.921234567}}}
        rows = pipeline.transform(data)
        self.assertEqual(rows[0][3], 0.9212)

    def test_empty_data_gives_no_rows(self):
        self.assertEqual(pipeline.transform({"base": "USD", "rates": {}}), [])


class LoadTests(unittest.TestCase):
    def test_loading_twice_does_not_create_duplicates(self):
        rows = [("2026-12-10", "USD", "EUR", 0.9212)]
        with tempfile.TemporaryDirectory() as folder:
            db_path = os.path.join(folder, "test.db")
            with patch.object(pipeline, "DB_FILE", db_path):
                pipeline.load(rows)
                pipeline.load(rows)
            conn = sqlite3.connect(db_path)
            count = conn.execute("SELECT COUNT(*) FROM rates").fetchone()[0]
            conn.close()
        self.assertEqual(count, 1)


if __name__ == "__main__":
    unittest.main()