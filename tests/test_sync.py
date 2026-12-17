import unittest

from syncproof import compare
from syncproof.lab import CASES, run


class SyncTest(unittest.TestCase):
    def test_equal_counts_can_hide_loss(self):
        r = compare([{"id": "A"}, {"id": "B"}], [{"id": "B"}, {"id": "B"}], "id")
        self.assertEqual(r["missing"], ["A"])
        self.assertEqual(r["duplicates"], {"B": 1})
        self.assertFalse(r["ok"])

    def test_invalid_keys(self):
        for rows in [[{"id": ""}], [{"id": "A"}] * 2, [{"other": "A"}]]:
            with self.assertRaises(ValueError):
                compare(rows, [], "id")

    def test_changed_and_extra(self):
        r = compare(
            [{"id": "1", "v": "a"}],
            [{"id": "1", "v": "b"}, {"id": "2", "v": "c"}],
            "id",
        )
        self.assertEqual(r["changed"], {"1": ["v"]})
        self.assertEqual(r["unexpected"], ["2"])

    def test_controls(self):
        for case in CASES:
            with self.subTest(case=case):
                self.assertTrue(run(case, "guarded")["ok"])
                self.assertFalse(run(case, "naive")["ok"])

    def test_replay(self):
        r = run("retry", "guarded")
        self.assertEqual(r["delivered"], 6)
        self.assertEqual(r["destination"], 4)
        self.assertEqual(r["duplicates"], {})
        self.assertEqual(run("retry", "naive")["duplicates"], {"A": 1, "B": 1})

    def test_checkpoint(self):
        self.assertEqual(run("crash", "naive")["missing"], ["A", "B"])
        self.assertEqual(run("crash", "guarded")["requests"], 3)

    def test_ties(self):
        r = run("ties", "naive")
        self.assertEqual((r["missing"], r["duplicates"]), (["C"], {"B": 1}))

    def test_stale(self):
        self.assertEqual(run("stale", "naive")["changed"], {"A": ["version"]})
