"""Reconcile snapshots using one or more key columns."""

import json
from collections import Counter


def compare(expected, actual, key: str | list[str] | tuple[str, ...]) -> dict:
    """Compare iterables of dictionaries. Report keys and field names only."""

    columns = (key,) if isinstance(key, str) else tuple(key)
    if (
        not columns
        or any(not isinstance(c, str) or not c.strip() for c in columns)
        or len(set(columns)) != len(columns)
    ):
        raise ValueError("Select distinct, nonblank key columns")

    def identity(row):
        values = [row.get(c) for c in columns]
        if any(not isinstance(value, str) or not value.strip() for value in values):
            raise ValueError("Every row needs a nonblank string key")
        return (
            values[0]
            if len(values) == 1
            else json.dumps(values, separators=(",", ":"), ensure_ascii=False)
        )

    source = {}
    for row in expected:
        k = identity(row)
        if k in source:
            raise ValueError("Expected snapshot has duplicate keys")
        source[k] = row
    counts = Counter()
    changed = {}
    for row in actual:
        k = identity(row)
        counts[k] += 1
        if k in source and row != source[k]:
            old = source[k]
            fields = {
                f
                for f in old.keys() | row.keys()
                if f not in row or f not in old or row[f] != old[f]
            }
            changed.setdefault(k, set()).update(fields)
    missing = sorted(source.keys() - counts.keys())
    unexpected = sorted(counts.keys() - source.keys())
    duplicates = {k: n - 1 for k, n in sorted(counts.items()) if n > 1}
    return {
        "ok": not (missing or unexpected or duplicates or changed),
        "expected": len(source),
        "destination": counts.total(),
        "missing": missing,
        "unexpected": unexpected,
        "duplicates": duplicates,
        "changed": {k: sorted(v) for k, v in sorted(changed.items())},
    }
