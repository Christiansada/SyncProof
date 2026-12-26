"""Unit tests for empty-page continuation token handling (#3)."""

import unittest

from syncproof import compare
from syncproof.pagination import THREE_PAGE_EMPTY_MIDDLE, fetch_pages


class PaginationTests(unittest.TestCase):
    def test_naive_client_stops_on_empty_page_and_misses_ord_2(self):
        result = fetch_pages(THREE_PAGE_EMPTY_MIDDLE.__getitem__, stop_on_empty=True)
        self.assertEqual(result["requests"], 2)
        self.assertEqual(result["tokens"], [None, "p2"])
        self.assertEqual([row["id"] for row in result["items"]], ["ord-1"])

        diff = compare([{"id": "ord-1"}, {"id": "ord-2"}], result["items"], key="id")
        self.assertFalse(diff["ok"])
        self.assertEqual(diff["missing"], ["ord-2"])
        self.assertEqual(diff["unexpected"], [])

    def test_guarded_client_follows_token_and_gets_both_orders(self):
        result = fetch_pages(THREE_PAGE_EMPTY_MIDDLE.__getitem__, stop_on_empty=False)
        self.assertEqual(result["requests"], 3)
        self.assertEqual(result["tokens"], [None, "p2", "p3"])
        self.assertEqual([row["id"] for row in result["items"]], ["ord-1", "ord-2"])

        diff = compare([{"id": "ord-1"}, {"id": "ord-2"}], result["items"], key="id")
        self.assertTrue(diff["ok"])

    def test_repeated_token_raises_value_error(self):
        pages = {
            None: {"items": [{"id": "ord-1"}], "next_token": "loop"},
            "loop": {"items": [], "next_token": "loop"},
        }
        with self.assertRaisesRegex(ValueError, "Repeated continuation token"):
            fetch_pages(pages.__getitem__, max_pages=5)

    def test_max_pages_bound_raises_value_error(self):
        def endless(token):
            next_num = 1 if token is None else int(token[1:]) + 1
            return {"items": [], "next_token": f"p{next_num}"}

        with self.assertRaisesRegex(ValueError, "Page limit of 3 exceeded"):
            fetch_pages(endless, max_pages=3)

    def test_invalid_max_pages_rejected(self):
        with self.assertRaisesRegex(ValueError, "max_pages must be at least 1"):
            fetch_pages(THREE_PAGE_EMPTY_MIDDLE.__getitem__, max_pages=0)


if __name__ == "__main__":
    unittest.main()
