# Contributing to SyncProof

Start a discussion in a GitHub issue before adding a new dependency or changing the comparison contract. Check for existing work first. Small documentation fixes can go straight to a pull request.

## Pick a roadmap issue

1. Choose an [unassigned task](https://github.com/Christiansada/SyncProof/issues?q=is%3Aissue%20is%3Aopen%20label%3A%22ready%20for%20contribution%22%20no%3Aassignee). The `planned` label means a design decision or dependency is still open. Discussion is welcome on those issues.
2. Check for a linked pull request and recent comments. Describe your approach and one test case, then wait for a maintainer to assign the issue before coding.
3. Open a focused pull request linking the issue. Include the commands you ran, results and any limitations. If you need to step away, leave a progress note so another contributor can continue.

Maintainers move a planned issue to `ready for contribution` and add `help wanted` once its prerequisites are met. Assignment reserves the work. Maintainer automation can review and merge narrowly scoped contributions after required checks pass. Other changes need manual review.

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

### Optional private test suggestions

Run from a trusted checkout only. Keep the checkout on reviewed maintainer code and pipe in a patch as data.
The optional OpenHands SDK adapter asks a small local model to choose a regression test from four fixed options.
Only an operation category and a fixed menu reach the model. Source text, credentials, contributor text and paths stay out of the request.
A disagreement or unrecognized answer yields no recommendation. A suggestion may already have test coverage.
No model is needed for Actions or the CLI.

Using a fresh project-specific directory beside this checkout, with uv, curl and Ollama installed:

```sh
mkdir -p ../Delivery/ollama-home ../Delivery/sdk-home
uv venv --python 3.12 ../Delivery/review-env
uv pip install --python ../Delivery/review-env/bin/python openhands-sdk==1.73.0
```

In a separate terminal from this checkout, start the dedicated server:

```sh
HOME="$PWD/../Delivery/ollama-home" OLLAMA_MODELS="$PWD/../Delivery/ollama-home/models" OLLAMA_NO_CLOUD=1 OLLAMA_HOST=127.0.0.1:19347 ollama serve
```

Once that server is listening, download the model with
`OLLAMA_HOST=127.0.0.1:19347 ollama pull qwen2.5-coder:0.5b`.
Stop that server with Ctrl-C. For subsequent reviews the script manages its own process.

```sh
gh pr diff 1 --repo Christiansada/SyncProof | maintenance/review-local.sh
```

Replace 1 with the PR number. Review the results privately. The helper does not comment, execute patches, approve, merge or publish releases.

In the first local smoke check, the model selected the matching category for two of four fixed prompts (upsert and commit). The adapter discarded the other two responses. On PR #1 both upsert locations suggested the same deletion replay test. These are reminders, including for cases already covered. Four menu prompts cannot establish accuracy on real reviews. Keep model feedback private until a maintainer has assessed false alarms on independent PRs.
