import unittest

from maintenance.review import findings, summary, triage


class Review(unittest.TestCase):
    def test_locations(self):
        patch = """+++ b/syncproof/lab.py
@@ -3,1 +7,3 @@
-db.commit()
 unchanged
+db.commit()
+sql = "ON CONFLICT"
"""
        self.assertEqual(
            list(findings(patch)),
            [
                ("syncproof/lab.py", 8, "transaction"),
                ("syncproof/lab.py", 9, "identity"),
            ],
        )
        self.assertEqual(list(findings(patch.replace("lab", "../lab"))), [])
        self.assertEqual(
            list(
                findings(
                    patch.replace("db.commit()", "ok").replace("ON CONFLICT", "SELECT")
                )
            ),
            [],
        )

    def test_untrusted_text(self):
        body = "adapter <img src=private> @someone"
        report = summary("", ["syncproof/lab.py"], body)
        self.assertNotIn("private", report)
        self.assertIn("without a changed test", report)
        self.assertNotIn(
            "without a changed test",
            summary("", ["syncproof/lab.py", "tests/test_lab.py"], body),
        )
        self.assertIn("Fixture", triage("replay"))

    def test_guardian_rejects_false_success_and_missing_controls(self):
        from maintenance.guardian import verify
        from syncproof.lab import CASES, POLICIES, run

        results = [run(c, p) for c in CASES for p in POLICIES]
        verify(results)
        for invalid in [
            results[:-1],
            results + results[:1],
            [dict(results[0], ok=True), *results[1:]],
            [dict(results[0], duplicates={}), *results[1:]],
        ]:
            with self.assertRaises(ValueError):
                verify(invalid)
