import unittest

from benchmarks.compare import SCENARIOS, build_case
from syncproof import compare


class BenchmarkTest(unittest.TestCase):
    def test_exact_synthetic_controls(self):
        clean = {
            "ok": True,
            "expected": 3,
            "destination": 3,
            "missing": [],
            "unexpected": [],
            "duplicates": {},
            "changed": {},
        }
        broken = {
            **clean,
            "ok": False,
            "missing": ["id-0002"],
            "duplicates": {"id-0000": 1},
        }
        self.assertEqual(SCENARIOS, ("matching", "reordered", "duplicate-missing"))
        for scenario in ("matching", "reordered", "duplicate-missing"):
            with self.subTest(scenario=scenario):
                source, destination, oracle = build_case(3, scenario)
                self.assertEqual(
                    [row["id"] for row in source], ["id-0000", "id-0001", "id-0002"]
                )
                self.assertEqual(len(destination), 3)
                expected = broken if scenario == "duplicate-missing" else clean
                self.assertEqual(oracle, expected)
                self.assertEqual(compare(source, destination, "id"), expected)
                if scenario == "reordered":
                    self.assertEqual(destination, list(reversed(source)))
                if scenario == "matching":
                    self.assertEqual(source, destination)
                for actual_row in destination:
                    self.assertTrue(all(actual_row is not row for row in source))

    def test_invalid_size_and_scenario(self):
        with self.assertRaises(ValueError):
            build_case(1, "matching")
        with self.assertRaises(ValueError):
            build_case(3, "unknown")
