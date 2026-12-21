"""Unit tests for syncproof.completeness."""

import unittest

from syncproof.completeness import measure_completeness


class CompletenessTests(unittest.TestCase):
    def test_example_amount_values_preserve_zero(self):
        rows = [
            {"amount": 0},
            {"amount": None},
            {"amount": " "},
            {"amount": "12"},
        ]
        result = measure_completeness(rows, ["amount"])
        self.assertEqual(
            result,
            {
                "fields": {
                    "amount": {"populated": 2, "total": 4, "rate": 0.5},
                },
                "overall": {"populated": 2, "total": 4, "rate": 0.5},
            },
        )

    def test_preserves_false_and_zero_float_and_counts_absent_as_empty(self):
        rows = [
            {"flag": False, "score": 0.0},
            {"flag": "", "score": "\t\n"},
            {"flag": None},
        ]
        result = measure_completeness(rows, ("flag", "score"))
        self.assertEqual(
            result["fields"]["flag"], {"populated": 1, "total": 3, "rate": 1 / 3}
        )
        self.assertEqual(
            result["fields"]["score"], {"populated": 1, "total": 3, "rate": 1 / 3}
        )
        self.assertEqual(result["overall"], {"populated": 2, "total": 6, "rate": 2 / 6})

    def test_empty_snapshot_reports_no_rate(self):
        result = measure_completeness([], ["amount", "note"])
        self.assertEqual(
            result,
            {
                "fields": {
                    "amount": {"populated": 0, "total": 0, "rate": None},
                    "note": {"populated": 0, "total": 0, "rate": None},
                },
                "overall": {"populated": 0, "total": 0, "rate": None},
            },
        )

    def test_invalid_fields_rejected(self):
        for bad in ([], [""], ["  "], ["a", "a"]):
            with self.assertRaises(ValueError):
                measure_completeness([], bad)


if __name__ == "__main__":
    unittest.main()
