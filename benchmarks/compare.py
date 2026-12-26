"""Measure snapshot comparisons using deterministic synthetic controls."""

import argparse
import json
import platform
import time
import tracemalloc

from syncproof import compare

DEFAULT_SIZE = 1000
SCENARIOS = ("matching", "reordered", "duplicate-missing")


def build_case(size, scenario):
    """Return independent snapshots and their expected comparison result."""
    if size < 2:
        raise ValueError("Snapshot size must be at least 2")
    if scenario not in SCENARIOS:
        raise ValueError(f"Unknown scenario: {scenario}")

    expected = [{"id": f"id-{i:04d}", "value": str(i)} for i in range(size)]
    actual = [row.copy() for row in expected]
    missing = []
    duplicates = {}
    if scenario == "reordered":
        actual.reverse()
    elif scenario == "duplicate-missing":
        missing = [expected[-1]["id"]]
        duplicates = {expected[0]["id"]: 1}
        actual[-1] = actual[0].copy()

    result = {
        "ok": not missing,
        "expected": size,
        "destination": size,
        "missing": missing,
        "unexpected": [],
        "duplicates": duplicates,
        "changed": {},
    }
    return expected, actual, result


def verify_result(result, expected, scenario):
    if result != expected:
        raise AssertionError(f"{scenario}: incorrect comparison result: {result}")


def measure(size, scenario):
    """Time one comparison and measure allocations in a separate pass."""
    if tracemalloc.is_tracing():
        raise RuntimeError("Run the benchmark without pre-existing allocation tracing")
    expected, actual, oracle = build_case(size, scenario)
    start = time.perf_counter()
    result = compare(expected, actual, "id")
    elapsed = time.perf_counter() - start
    verify_result(result, oracle, scenario)

    # The second pass uses equivalent fresh inputs, built before tracing.
    expected, actual, oracle = build_case(size, scenario)
    tracemalloc.start()
    try:
        result = compare(expected, actual, "id")
        _, peak = tracemalloc.get_traced_memory()
    finally:
        tracemalloc.stop()
    verify_result(result, oracle, scenario)

    return {
        "python": platform.python_version(),
        "platform": platform.platform(),
        "size": size,
        "scenario": scenario,
        "elapsed_seconds": elapsed,
        "peak_traced_bytes": peak,
    }


def snapshot_size(value):
    size = int(value)
    if size < 2:
        raise argparse.ArgumentTypeError("size must be at least 2")
    return size


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--size",
        type=snapshot_size,
        action="append",
        help=f"number of rows per snapshot (default: {DEFAULT_SIZE}); repeat for multiple sizes",
    )
    args = parser.parse_args()
    for size in args.size or [DEFAULT_SIZE]:
        for scenario in SCENARIOS:
            print(json.dumps(measure(size, scenario)))


if __name__ == "__main__":
    main()
