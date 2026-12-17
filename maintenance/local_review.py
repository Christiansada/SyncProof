"""Optional local test recommendations. Run from a trusted SyncProof checkout."""

import os
import sys
from pathlib import Path

if __package__:
    from .review import findings
else:
    # Python -I omits the script directory. Only import trusted maintainer code.
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    from review import findings

TESTS = {
    "identity": "Replay an older write after a deletion and check that the row stays absent.",
    "transaction": "Interrupt after progress is saved, reconnect and check for missing IDs.",
    "ordering": "Swap two tied keys across a page boundary and compare exact IDs.",
    "exceptions": "Inject an unexpected database exception and assert that it propagates.",
}


def recommendations(diff, choose):
    cache = {}
    for path, number, rule in findings(diff):
        if rule not in cache:
            cache[rule] = choose(rule)
        if cache[rule] == rule:
            yield f"{path}:{number} — {TESTS[rule]}"


def local_model():
    os.environ["LITELLM_LOCAL_MODEL_COST_MAP"] = "True"
    os.environ["OPENHANDS_SUPPRESS_BANNER"] = "1"
    from openhands.sdk import LLM, Message, TextContent
    from pydantic import SecretStr

    model = LLM(
        model="openai/qwen2.5-coder:0.5b",
        base_url="http://127.0.0.1:19347/v1",
        api_key=SecretStr("local"),  # Loopback compatibility value, no credential.
        input_cost_per_token=0.0,
        output_cost_per_token=0.0,
        temperature=0,
        num_retries=0,
        timeout=60,
        max_output_tokens=12,
        stream=False,
    )
    operations = {
        "identity": "SQL ON CONFLICT upsert",
        "transaction": "database commit",
        "ordering": "SQL LIMIT or OFFSET pagination",
        "exceptions": "catch all exceptions",
    }

    def choose(rule):
        prompt = (
            "Which test is relevant? Answer with the option letter only.\n"
            "A. SQL ON CONFLICT upsert: stale replay after deletion\n"
            "B. Database commit: checkpoint crash recovery\n"
            "C. SQL LIMIT or OFFSET pagination: tied page boundaries\n"
            "D. Catch all exceptions: unexpected error propagation\n"
            "E. Unknown operation\n"
            f"Operation: {operations[rule]}\nAnswer:"
        )
        response = model.completion(
            messages=[Message(role="user", content=[TextContent(text=prompt)])]
        )
        answer = response.message.content[0].text.strip().upper()
        return dict(zip("ABCD", operations, strict=True)).get(answer, "abstain")

    return choose


if __name__ == "__main__":
    data = sys.stdin.read(1_000_001)
    if len(data) > 1_000_000:
        raise SystemExit("Diff exceeds local review limit")
    if not list(findings(data)):
        print("No matching changes to review")
        raise SystemExit(0)
    suggestions = list(recommendations(data, local_model()))
    print("\n".join(suggestions) or "Abstained. Inspect manually.")
