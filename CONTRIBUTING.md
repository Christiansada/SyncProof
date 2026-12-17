# Contributing to SyncProof

Start a discussion in a GitHub issue before adding a new dependency or changing the comparison contract. Check for existing work first. Small documentation fixes can go straight to a pull request.

## Run the core tests

From the repository root in a Python 3.11+ virtual environment:

```sh
python -m pip install -e .
python -m unittest discover -s tests -v
```

Use the optional dlt example in the README for integration changes. Check formatting with `ruff format --check syncproof examples tests` and lint with `ruff check syncproof examples tests`.

## Submit a case

Describe the source guarantee, the event sequence and what should arrive. Use a synthetic fixture with no personal data, customer records, tokens or proprietary code. Include a failing control and a passing control. Bound the number of retries and close temporary resources. Assertions should check exact missing or duplicated keys, not only the exit code.

For a first contribution, try adding a test for a destination row that differs in two fields. Other useful examples include reordered columns, quoted multiline CSV values and identifiers with leading zeros.

In the PR, explain why the change matters, how to run it, which tests passed and any limitations. Keep discussion respectful and specific. Contributors are responsible for understanding and reviewing all submitted code. Contributions are under the repository license.

## Review checks

Use Python 3.12 for the same quality checks as CI.

```sh
python -m pip install ruff==0.17.8 detect-secrets==1.5.0
ruff check .
ruff format --check .
detect-secrets scan --no-verify
```

Review the scan locally. CI expects an empty results object. Scanning can miss secrets.
The test matrix exercises Python 3.11 through 3.14. The integration job runs the synthetic dlt load.
Maintainers decide whether to merge. See the [conduct policy](CODE_OF_CONDUCT.md) and [private reporting instructions](SECURITY.md).

### Where to find feedback

Open the pull request's Checks tab, then view the Actions run summary.

- **Guardian** runs the installed executable outside the checkout. It checks the full set of synthetic outcomes including exact IDs, duplicate counts, changed fields and row totals. A missing broken control fails the check.
- **Reviewer** points to up to 20 added lines that touch commits, paging, replay or broad exceptions. These prompts can also appear on correct code. Read the surrounding function before acting.
- **Maintainer** suggests which reproduction to request and flags core changes without changed tests. Issue summaries run once this workflow is on the default branch.

The two advisory roles use fixed rules. They cannot approve, edit or merge a pull request. They do not post issue comments. Every output from a contributor-controlled workflow requires inspection, especially when the PR changes the workflow itself.
