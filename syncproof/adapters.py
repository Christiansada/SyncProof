"""Adapters yield dictionaries. Callers own snapshot isolation and connections."""

from collections.abc import Iterable
from dataclasses import dataclass
from typing import Protocol

from . import compare


class Snapshot(Protocol):
    def rows(self) -> Iterable[dict]: ...


@dataclass
class SQLSnapshot:
    """Run caller-supplied, trusted SQL on a SQLite or DuckDB connection."""

    connection: object
    query: str

    def rows(self):
        cursor = self.connection.execute(self.query)
        names = [column[0] for column in cursor.description]
        if len(set(names)) != len(names) or any(not n.strip() for n in names):
            raise ValueError("Select distinct nonblank column aliases")
        while batch := cursor.fetchmany(512):
            for row in batch:
                yield dict(zip(names, row, strict=True))


def reconcile(source: Snapshot, destination: Snapshot, key):
    return compare(source.rows(), destination.rows(), key)
