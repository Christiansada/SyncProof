import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from syncproof.copies import CHUNK_SIZE, group_copies


class Copies(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name)

    def csv(self, name, data):
        path = self.root / name
        path.write_bytes(data)
        return path

    def test_groups_exact_copies_once_in_path_order(self):
        a = self.csv("a.csv", b"id\n1\n")
        b = self.csv("b.csv", b"id\n1\n")
        c = self.csv("c.csv", b"id\n1")
        d = self.csv("d.csv", b"")
        e = self.csv("e.csv", b"")
        paths = [e, c, b, a, d, c]
        self.assertEqual(group_copies(paths), [[a, b], [d, e]])
        self.assertEqual(group_copies(reversed(paths)), [[a, b], [d, e]])
        self.assertEqual(
            [p.read_bytes() for p in (a, b, c)], [b"id\n1\n", b"id\n1\n", b"id\n1"]
        )

    def test_same_digest_does_not_hide_later_pair(self):
        prefix = b"x" * CHUNK_SIZE
        a = self.csv("a.csv", prefix + b"1\n")
        b = self.csv("b.csv", prefix + b"2\n")
        c = self.csv("c.csv", prefix + b"2\n")
        with patch("syncproof.copies._digest", return_value=b"same"):
            self.assertEqual(group_copies([a, b, c]), [[b, c]])

    def test_unreadable_file_is_reported(self):
        path = self.csv("private.csv", b"id\n")
        with (
            patch.object(Path, "open", side_effect=PermissionError),
            self.assertRaises(PermissionError),
        ):
            group_copies([path])

    def test_empty_input(self):
        self.assertEqual(group_copies([]), [])
