import json
import sqlite3
import unittest
from contextlib import closing
from pathlib import Path
from tempfile import TemporaryDirectory

from syncproof import compare
from syncproof.lab import run


class Contract(unittest.TestCase):
    def test_compound(self):
        source = [
            {"store": "a,b", "id": "c", "v": 1},
            {"store": "a", "id": "b,c", "v": 2},
        ]
        result = compare(source, [source[0], dict(source[0], v=9)], ["store", "id"])
        self.assertEqual(result["missing"], ['["a","b,c"]'])
        self.assertEqual(result["duplicates"], {'["a,b","c"]': 1})
        self.assertEqual(result["changed"], {'["a,b","c"]': ["v"]})
        self.assertEqual(json.loads(json.dumps(result)), result)
        self.assertEqual(compare(source, [], ["id"]), compare(source, [], "id"))
        for key in [[], ["id", "id"], ["id", " "], ["id", "absent"]]:
            with self.assertRaises(ValueError):
                compare(source, [], key)

    def test_adapter(self):
        from syncproof.adapters import SQLSnapshot, reconcile

        with closing(sqlite3.connect(":memory:")) as db:
            left = SQLSnapshot(db, "SELECT '1' AS id, 2 AS version")
            right = SQLSnapshot(db, "SELECT 1 AS version, '1' AS id")
            self.assertEqual(
                reconcile(left, right, "id")["changed"], {"1": ["version"]}
            )
            with self.assertRaises(ValueError):
                list(SQLSnapshot(db, "SELECT 1 AS id, 2 AS id").rows())

    def test_cli(self):
        from syncproof.__main__ import main

        with TemporaryDirectory() as tmp:
            a, b, out = [Path(tmp) / n for n in ("a", "b", "out")]
            a.write_text("store,id\na,1\nb,1\n")
            b.write_text("id,store\n1,b\n1,b\n")
            self.assertEqual(
                main(
                    [
                        "check",
                        str(a),
                        str(b),
                        "--key",
                        "store",
                        "--key",
                        "id",
                        "--format",
                        "json",
                        "--output",
                        str(out),
                    ]
                ),
                1,
            )
            self.assertEqual(json.loads(out.read_text())[0]["missing"], ['["a","1"]'])

    def test_late(self):
        self.assertEqual(run("late", "naive")["changed"], {"B": ["version"]})
        self.assertEqual(run("late", "guarded")["destination"], 4)

    def test_deletion(self):
        self.assertEqual(run("delete", "naive")["unexpected"], ["B"])
        result = run("delete", "guarded")
        self.assertEqual(result["destination"], 3)
        self.assertEqual(result["requests"], 4)
        self.assertTrue(result["ok"])

    def test_newer_recreation_survives_old_deletion(self):
        from syncproof.lab import apply_batch

        with closing(sqlite3.connect(":memory:")) as db:
            db.executescript("""
                CREATE TABLE orders(id TEXT PRIMARY KEY, version INTEGER);
                CREATE TABLE tombstones(id TEXT PRIMARY KEY, version INTEGER);
            """)
            for item, expected in [
                (["B", 1], [("B", 1)]),
                (["B", 3, "delete"], []),
                (["B", 2, "delete"], []),
                (["B", 3], []),
                (["B", 4], [("B", 4)]),
                (["B", 3, "delete"], [("B", 4)]),
                (["B", 1], [("B", 4)]),
            ]:
                with db:
                    apply_batch(db, "delete", True, {"items": [item]})
                self.assertEqual(
                    db.execute("SELECT * FROM orders").fetchall(), expected
                )
