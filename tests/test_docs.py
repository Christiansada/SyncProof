"""Keep dashboard evidence and navigation aligned with the package."""

import json
import unittest
from html.parser import HTMLParser
from pathlib import Path
from urllib.parse import urlsplit

from syncproof.lab import CASES, POLICIES, run

DOCS = Path(__file__).resolve().parents[1] / "docs"


class Page(HTMLParser):
    def __init__(self, path):
        super().__init__()
        self.ids = set()
        self.links = []
        self.feed(path.read_text(encoding="utf-8"))

    def handle_starttag(self, tag, attrs):
        for name, value in attrs:
            if name == "id":
                self.ids.add(value)
            elif name in {"href", "src"}:
                self.links.append(urlsplit(value))


class Documentation(unittest.TestCase):
    def test_local_links(self):
        pages = {path.name: Page(path) for path in DOCS.glob("*.html")}
        for name, page in pages.items():
            for link in page.links:
                if link.scheme or link.netloc:
                    continue
                path = "index.html" if link.path == "./" else link.path or name
                self.assertTrue((DOCS / path).is_file(), path)
                if link.fragment:
                    self.assertIn(link.fragment, pages[path].ids)

    def test_recorded_runs(self):
        recorded = json.loads((DOCS / "cases.json").read_text(encoding="utf-8"))
        self.assertEqual(recorded, [run(c, p) for c in CASES for p in POLICIES])
