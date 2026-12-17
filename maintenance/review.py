"""Read-only PR hints. Only fixed messages and validated locations leave the parser."""

import json
import os
import re
import subprocess
from pathlib import Path

RULES = {
    "transaction": (
        r"\b\w+\.commit\(",
        "Check interruption between the checkpoint and the row write.",
    ),
    "ordering": (
        r"\b(?:LIMIT|OFFSET)\b",
        "Test page boundaries with tied sort values.",
    ),
    "identity": (
        r"\b(?:INSERT OR REPLACE|ON CONFLICT)\b",
        "Check stale replay and deletion handling.",
    ),
    "exceptions": (
        r"except (Exception|BaseException)\b",
        "Check whether a narrower exception preserves failure evidence.",
    ),
}
PATH = re.compile(r"syncproof/[a-zA-Z0-9_/]+\.py")


def findings(diff):
    path = None
    number = 0
    for line in diff.splitlines():
        if line.startswith("diff --git "):
            path = None
            number = 0
        elif line.startswith("+++ b/") and not number:
            path = line[6:]
        elif line.startswith("@@ "):
            match = re.match(r"@@ -[0-9,]+ \+([0-9]+)", line)
            number = int(match[1]) if match else 0
        elif number and line.startswith(("+", " ")):
            if path and PATH.fullmatch(path) and line.startswith("+"):
                for rule, (pattern, _) in RULES.items():
                    if re.search(pattern, line[1:]):
                        yield path, number, rule
            number += 1


def triage(body):
    text = body.lower()
    if "adapter" in text or "duckdb" in text:
        return "Adapter · confirm snapshot boundaries and column types."
    if "replay" in text or "fixture" in text:
        return "Fixture · request a failing and a passing control."
    return "Core · request a minimal synthetic reproduction and expected report."


def summary(diff, paths, body):
    notes = ["## SyncProof Maintainer", triage(body)]
    if any(PATH.fullmatch(p) for p in paths) and not any(
        re.fullmatch(r"tests/test_\w+\.py", p) for p in paths
    ):
        notes.append(
            "Core code changed without a changed test file. Check existing coverage."
        )
    if ".github/workflows/tests.yml" in paths:
        notes.append("Review workflow permissions and runner isolation.")
    notes.append("## SyncProof Reviewer")
    for path, line, rule in list(findings(diff))[:20]:
        notes.append(f"- `{path}:{line}` — {RULES[rule][1]}")
    if notes[-1] == "## SyncProof Reviewer":
        notes.append("No matching review hints. Manual review still required.")
    return "\n".join(notes)


if __name__ == "__main__":
    event = json.loads(Path(os.environ["GITHUB_EVENT_PATH"]).read_text())
    if "issue" in event:
        report = triage(event["issue"].get("body") or "")
    else:

        def diff(*flags):
            return subprocess.check_output(
                [
                    "git",
                    "diff",
                    "--no-ext-diff",
                    "--no-textconv",
                    *flags,
                    "HEAD^1",
                    "HEAD",
                    "--",
                ],
                text=True,
                errors="replace",
            )

        report = summary(
            diff("-U0"),
            diff("--name-only").splitlines(),
            event["pull_request"].get("body") or "",
        )
    with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a") as file:
        print(report, file=file)
