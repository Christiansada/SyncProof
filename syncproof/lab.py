"""Local, deterministic REST source and SQLite connector controls."""

import json
import sqlite3
from contextlib import closing, contextmanager
from http.client import HTTPConnection
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Thread
from urllib.parse import parse_qs, urlsplit

from . import compare

CASES = ("ties", "retry", "crash", "stale", "late", "delete")
POLICIES = ("naive", "guarded")


@contextmanager
def source(case):
    """Serve two pages of synthetic orders, optionally followed by an old event."""
    if case not in CASES:
        raise ValueError("Unknown scenario")

    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def do_GET(self):
            url = urlsplit(self.path)
            query = parse_qs(url.query)
            page = query.get("page", ["0"])[0]
            stable = query.get("order") == ["time,id"]
            pages = [[["A", 2], ["B", 1]], [["C", 1], ["D", 1]]]
            if case == "ties" and not stable:
                # A and B were read first. Tied B and C swap before page two.
                pages[1][0] = ["B", 1]
            if case == "stale":
                pages.append([["A", 1]])
            if case == "late":
                pages.append([["B", 2]])
            if case == "delete":
                pages.extend([[["B", 2, "delete"]], [["B", 1]]])
            if url.path != "/orders" or page not in map(str, range(len(pages))):
                self.send_error(404)
                return
            i = int(page)
            payload = json.dumps(
                {"items": pages[i], "next": i + 1 if i + 1 < len(pages) else None}
            ).encode()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.send_header("Content-Length", str(len(payload)))
            self.end_headers()
            self.wfile.write(payload)

    with HTTPServer(("127.0.0.1", 0), Handler) as server:
        thread = Thread(target=server.serve_forever, args=(0.01,), daemon=True)
        thread.start()
        try:
            yield server.server_address
        finally:
            server.shutdown()
            thread.join()


def fetch(address, page, order):
    with closing(HTTPConnection(*address, timeout=3)) as client:
        client.request("GET", f"/orders?page={page}&order={order}")
        response = client.getresponse()
        if response.status != 200:
            raise RuntimeError(f"Source returned HTTP {response.status}")
        return json.load(response)


class Interrupted(Exception):
    """Simulated process interruption at a transaction boundary."""


def apply_batch(db, case, safe, event):
    sql = "INSERT INTO orders VALUES (?,?)"
    if safe or case in ("stale", "late", "delete"):
        sql += " ON CONFLICT(id) DO UPDATE SET version=excluded.version"
        if safe:
            sql += " WHERE excluded.version > orders.version"
    # Simulate clients that discard updates at or below the previous batch maximum.
    watermark = None
    if case == "late" and not safe and event["page"] >= 2:
        watermark = db.execute("SELECT max(version) FROM orders").fetchone()[0]
    for item in event["items"]:
        key, version = item[:2]
        if item[2:] == ["delete"]:
            db.execute(
                "DELETE FROM orders WHERE id=? AND version<=?",
                (key, version),
            )
            if safe:
                db.execute(
                    "INSERT INTO tombstones VALUES (?,?) ON CONFLICT(id) DO UPDATE SET version=max(version,excluded.version)",
                    (key, version),
                )
            continue
        if watermark is not None and version <= watermark:
            event["outcome"] = "skipped at global watermark"
            continue
        if (
            safe
            and case == "delete"
            and db.execute(
                "SELECT 1 FROM tombstones WHERE id=? AND version>=?",
                (key, version),
            ).fetchone()
        ):
            event["outcome"] = "ignored pre-deletion replay"
            continue
        db.execute(sql, (key, version))


def run(case, policy):
    if policy not in POLICIES:
        raise ValueError("Unknown policy")
    safe = policy == "guarded"
    trace = []
    with TemporaryDirectory() as tmp, source(case) as address:
        path = Path(tmp) / "orders.db"
        with closing(sqlite3.connect(path)) as db:
            db.executescript("""
                CREATE TABLE orders(id TEXT, version INTEGER);
                CREATE TABLE tombstones(id TEXT PRIMARY KEY, version INTEGER);
                CREATE TABLE checkpoint(page INTEGER);
                INSERT INTO checkpoint VALUES (0);
            """)
            if safe or case in ("stale", "late", "delete"):
                db.execute("CREATE UNIQUE INDEX identity ON orders(id)")
        for attempt in range(8):
            with closing(sqlite3.connect(path)) as db:
                page = db.execute("SELECT page FROM checkpoint").fetchone()[0]
                if page is None:
                    rows = [
                        {"id": k, "version": v}
                        for k, v in db.execute("SELECT id, version FROM orders")
                    ]
                    break
                data = fetch(address, page, "time,id" if safe else "time")
                event = {"page": page, "items": data["items"], "outcome": "committed"}
                trace.append(event)
                try:
                    with db:
                        db.execute("UPDATE checkpoint SET page=?", (data["next"],))
                        if case == "crash" and attempt == 0:
                            if not safe:
                                db.commit()
                            raise Interrupted
                        apply_batch(db, case, safe, event)
                        if case == "retry" and attempt == 0:
                            # A committed batch is replayed after an acknowledgement loss.
                            db.execute("UPDATE checkpoint SET page=?", (page,))
                            event["outcome"] = "committed, replay scheduled"
                except Interrupted:
                    event["outcome"] = (
                        "rolled back" if safe else "checkpoint advanced without rows"
                    )
        else:
            raise RuntimeError("Page budget exhausted")
    expected = [
        {"id": k, "version": v} for k, v in [("A", 2), ("B", 1), ("C", 1), ("D", 1)]
    ]
    if case == "late":
        expected[1]["version"] = 2
    if case == "delete":
        expected = [row for row in expected if row["id"] != "B"]
    return dict(
        case=case,
        policy=policy,
        trace=trace,
        requests=len(trace),
        delivered=sum(len(e["items"]) for e in trace),
        **compare(expected, rows, "id"),
    )
