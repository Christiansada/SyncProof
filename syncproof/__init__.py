"""Reconcile snapshots using a single unique business key."""

from collections import Counter


def compare(expected, actual, key: str) -> dict:
    """Compare iterables of dictionaries. Report keys and field names only."""

    def identity(row):
        value = row.get(key)
        if not isinstance(value, str) or not value.strip():
            raise ValueError("Every row needs a nonblank string key")
        return value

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
