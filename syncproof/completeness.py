"""Measure field completeness across snapshot rows without treating zero or False as missing."""

from collections.abc import Iterable


def _is_populated(value: object) -> bool:
    """Return True when a cell value is present and non-blank.

    Absent keys (handled by the caller), ``None``, and empty/whitespace-only
    strings are treated as empty. ``False`` and numeric zero are preserved.
    """
    if value is None:
        return False
    if isinstance(value, str):
        return bool(value.strip())
    return True


def measure_completeness(rows: Iterable[dict], fields: str | Iterable[str]) -> dict:
    """Count populated cells for the explicitly selected ``fields``.

    Returns per-field counts under ``"fields"`` and combined totals under
    ``"overall"``. Each entry contains ``populated``, ``total``, and ``rate``
    as a fraction in ``[0.0, 1.0]`` (``populated / total``), or ``None`` when
    ``total`` is zero.
    """
    columns = (fields,) if isinstance(fields, str) else tuple(fields)
    if (
        not columns
        or any(not isinstance(c, str) or not c.strip() for c in columns)
        or len(set(columns)) != len(columns)
    ):
        raise ValueError("Select distinct, nonblank field names")

    populated = {col: 0 for col in columns}
    row_count = 0
    for row in rows:
        row_count += 1
        for col in columns:
            if col in row and _is_populated(row[col]):
                populated[col] += 1

    per_field = {
        col: {
            "populated": populated[col],
            "total": row_count,
            "rate": (populated[col] / row_count) if row_count else None,
        }
        for col in columns
    }
    overall_populated = sum(populated.values())
    overall_total = row_count * len(columns)
    return {
        "fields": per_field,
        "overall": {
            "populated": overall_populated,
            "total": overall_total,
            "rate": (overall_populated / overall_total) if overall_total else None,
        },
    }
