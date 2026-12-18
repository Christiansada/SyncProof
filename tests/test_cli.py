import json
import subprocess
import sys
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory


class CLI(unittest.TestCase):
    def call(self, *args, status=0):
        p = subprocess.run(
            [sys.executable, "-m", "syncproof", *args],
            check=False,
            capture_output=True,
            text=True,
            timeout=15,
        )
        self.assertEqual(p.returncode, status, p.stderr)
        return p.stdout

    def test_demo(self):
        self.call("demo", "--policy", "guarded")
        self.assertEqual(
            self.call("demo", "--format", "json", status=1),
            self.call("demo", "--format", "json", status=1),
        )

    def test_csv(self):
        result = self.call(
            "check",
            "examples/orders.csv",
            "examples/import.csv",
            "--key",
            "id",
            "--format",
            "json",
            status=1,
        )
        self.assertEqual(
            json.loads(result),
            [
                {
                    "ok": False,
                    "expected": 4,
                    "destination": 4,
                    "missing": ["C"],
                    "duplicates": {"B": 1},
                    "unexpected": [],
                    "changed": {},
                }
            ],
        )

    def test_csv_quoted_multiline_field_with_reordered_columns(self):
        with TemporaryDirectory() as temp:
            source = Path(temp) / "source.csv"
            destination = Path(temp) / "destination.csv"
            original = "North hall,\nlevel 2"
            edited = "North hall,level 2"
            source.write_text(
                f'id,note,status\nA1,"{original}",ready\n', encoding="utf-8"
            )
            command = ["check", source, destination, "--key", "id", "--format", "json"]

            for value, status, changed in (
                (original, 0, {}),
                (edited, 1, {"A1": ["note"]}),
            ):
                with self.subTest(status=status):
                    destination.write_text(
                        f'status,id,note\nready,A1,"{value}"\n', encoding="utf-8"
                    )
                    report = self.call(*command, status=status)
                    self.assertEqual(
                        json.loads(report),
                        [
                            {
                                "ok": status == 0,
                                "expected": 1,
                                "destination": 1,
                                "missing": [],
                                "duplicates": {},
                                "unexpected": [],
                                "changed": changed,
                            }
                        ],
                    )
                    self.assertNotIn("North hall", report)
                    self.assertNotIn("level 2", report)

    def test_input_and_output(self):
        with TemporaryDirectory() as temp:
            a, b, out = [Path(temp) / n for n in ("source", "destination", "output")]
            command = ["check", a, b, "--key", "id"]
            a.write_text("id,v\n<script>,secret\n")
            b.write_text("v,id\nsecret,<script>\n")
            self.call(*command)
            b.write_text("id,v\n")
            self.call(*command, "--format", "html", "--output", out, status=1)
            report = out.read_text()
            self.assertIn("&lt;script&gt;", report)
            self.assertNotIn("secret", report)
            self.call(*command, "--output", out, status=2)
            self.assertEqual(report, out.read_text())
            for bad in ["", "id,id\n", "id,v\n1\n", "id,other\n", "id,v\n,1\n"]:
                b.write_text(bad)
                self.call(*command, status=2)
