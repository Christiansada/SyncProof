"""Exercise the installed CLI independently of its test suite."""

import json
import subprocess

EXPECTED = {
    "ties": {"missing": ["C"], "duplicates": {"B": 1}},
    "retry": {"duplicates": {"A": 1, "B": 1}},
    "crash": {"missing": ["A", "B"]},
    "stale": {"changed": {"A": ["version"]}},
    "late": {"changed": {"B": ["version"]}},
    "delete": {"unexpected": ["B"]},
}


def verify(results):
    seen = set()
    for row in results:
        case, policy = row["case"], row["policy"]
        if (
            (case, policy) in seen
            or case not in EXPECTED
            or policy not in ("naive", "guarded")
        ):
            raise ValueError("Unknown or repeated control")
        seen.add((case, policy))
        expected = {"missing": [], "duplicates": {}, "unexpected": [], "changed": {}}
        if policy == "naive":
            expected.update(EXPECTED[case])
        count = 3 if case == "delete" else 4
        stored = (
            count
            - len(expected["missing"])
            + len(expected["unexpected"])
            + sum(expected["duplicates"].values())
        )
        if (
            any(row[k] != v for k, v in expected.items())
            or row["ok"] is not (policy == "guarded")
            or (row["expected"], row["destination"]) != (count, stored)
        ):
            raise ValueError(f"Incorrect {case} {policy} result")
    if len(seen) != len(EXPECTED) * 2:
        raise ValueError("Missing controls")


if __name__ == "__main__":
    process = subprocess.run(
        ["syncproof", "demo", "--format", "json"],
        check=False,
        capture_output=True,
        timeout=45,
    )
    if process.returncode != 1:
        raise SystemExit("Expected a mismatch exit for the broken controls")
    verify(json.loads(process.stdout))
    print(
        "SyncProof Guardian verified all six broken controls and all six guarded outcomes."
    )
