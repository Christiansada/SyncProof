# SyncProof

[![Tests](https://github.com/Christiansada/SyncProof/actions/workflows/tests.yml/badge.svg)](https://github.com/Christiansada/SyncProof/actions/workflows/tests.yml)
[![Apache 2.0](https://img.shields.io/badge/license-Apache%202.0-blue)](LICENSE)

**Four orders left the API. Four rows landed in the database. Where is order C?**

| | First page | Second page | Count |
|---|---|---|---|
| Expected | A · B | C · D | 4 |
| Imported | A · B | **B** · D | 4 |

When sort keys tie, records can change positions between requests. A row count passes. SyncProof identifies the missing key and the extra copy. Use it to check two exports or reproduce sync failures locally before changing a connector.

**Early alpha** · Python 3.11+ · No runtime dependencies for the core CLI · No API keys

## Run the demo

From a fresh virtual environment:

```sh
git clone https://github.com/Christiansada/SyncProof.git
cd SyncProof
python -m pip install .
syncproof demo --policy guarded
syncproof demo --case ties --format html --output ties.html
```

Open `ties.html` locally and expand **Inspect evidence**. The last command intentionally returns **1** because it includes the broken control. Use a new output filename for each report. The CLI never overwrites an existing file.

| Scenario | Failure injected | What the guarded client does |
|---|---|---|
| ties | Equal sort keys reorder across pages | Requests a unique secondary sort key |
| retry | First committed batch is replayed | Upserts by ID |
| crash | Interrupt after saving progress and before writing rows | Commits the checkpoint and data in one SQLite transaction |
| late | B reaches version 2 after A already reached 2 | Checks versions per order instead of using a global cutoff |
| delete | An old B arrives after a deletion | Remembers the deletion version and ignores stale replays |
| stale | A late event carries an older version | Updates only for a higher version |

Each run starts an ephemeral loopback HTTP server and a new temporary SQLite file. The JSON trace records page numbers, delivered [ID, version] pairs (deletions append a third value, `delete`) and transaction outcomes. In the retry case six rows are delivered and four should remain. In the crash case a controlled exception simulates interruption and the client reconnects. These are deterministic simulations. Stable ordering alone cannot guarantee completeness during concurrent updates.

## Check your own data

Export equivalent source and destination snapshots at the same cutoff. Pick one unique business key. For the included example:

```sh
syncproof check examples/orders.csv examples/import.csv --key id --format json
```

The result includes `"missing": ["C"]` and `"duplicates": {"B": 1}`. The duplicate count means extra copies. Changed keys list differing field names. Unexpected keys exist only in the destination.

- **0** — all comparisons match. **1** — a mismatch was found. **2** — invalid arguments, malformed input or a file error.
- UTF-8 CSV with matching, unique headers. Row and column order may differ. Values are exact strings, so 01 and 1 differ. Empty keys and repeated source keys are rejected.
- Snapshots must fit in memory. Reports contain keys and column names. Treat them as potentially sensitive and keep them out of public CI logs.
- Comparing snapshots cannot identify the cause of a discrepancy or prove what happened between snapshots.

## Use the Python API

```python
from syncproof import compare

expected = [{"id": "A", "version": 2}]
stored = [{"id": "A", "version": 1}]
result = compare(expected, stored, key="id")
assert result["changed"] == {"A": ["version"]}
```

Use dictionaries with nonblank string IDs and consistent field types. The Python API uses Python equality. Both the JSON and HTML CLI reports include one result per comparison.

## Multiple stores and SQL adapters

When order numbers repeat across stores, use both columns in the same order on each side.

```sh
syncproof check examples/stores.csv examples/replica.csv --key store --key id --format json
```

This example exits 1. Store north is missing order 01 and south has an extra copy.
In Python pass `key=["store", "id"]`. Composite identities are compact JSON array strings
such as `["north","01"]`, so punctuation inside a key remains unambiguous.
Single-column keys keep their original format.

```python
import sqlite3
from contextlib import closing
from syncproof.adapters import SQLSnapshot, reconcile

with closing(sqlite3.connect(":memory:")) as db:
    source = SQLSnapshot(db, "SELECT 'north' AS store, '01' AS id, 2 AS revision")
    target = SQLSnapshot(db, "SELECT 'north' AS store, '01' AS id, 1 AS revision")
    result = reconcile(source, target, ["store", "id"])
    assert result["changed"] == {'["north","01"]': ["revision"]}
```

Supply trusted SQL on your own read-only SQLite or DuckDB connections. The adapter executes
the query directly. You control isolation, cutoffs, aliases, types and connection lifetime.
A custom adapter implements `rows()` yielding dictionaries. Reading in batches still requires
memory for the comparison index. The deletion demo assumes ordered versions per ID and
retains deletion markers for the whole run. It does not model marker expiry.

## Try an actual dlt load

With Python 3.12, run these commands from the repository root:

```sh
python -m pip install '.[demo]'
python examples/dlt_duckdb.py
```

The example loads two synthetic REST pages through a dlt pipeline into temporary DuckDB databases, then reads the stored rows with SQL. The unstable request drops C and repeats B. The stable request preserves all four orders. The fault is in the simulated source ordering. This example makes no claim of a defect in dlt.

## Help shape the next release

Start with the [contribution guide](CONTRIBUTING.md). Useful next steps include deletion marker expiry, cross-page updates and new snapshot adapters. Each needs a small example with a known answer. We welcome feedback from people who maintain real connectors. Please share only synthetic records.

Maintained by [Christian Sada](https://github.com/Christiansada). Licensed under [Apache-2.0](LICENSE).

## Connect an MCP client

Install the optional server from the checkout in your virtual environment.

```sh
python -m pip install '.[mcp]'
syncproof-mcp
```

The server waits for a stdio client. Configure your client to launch the absolute path to the installed executable. For clients using the mcpServers convention, replace the path below.

```json
{"mcpServers":{"syncproof":{"command":"/absolute/path/to/.venv/bin/syncproof-mcp"}}}
```

- Call `compare_snapshots` with `{"expected":[{"id":"A"},{"id":"B"}],"actual":[{"id":"B"},{"id":"B"}],"keys":["id"]}`. Expect missing A and one extra B. Use string values, up to 500 rows per side, 64 fields per row and eight key columns.
- Call `replay_failure` with `{"case":"delete","policy":"naive"}`. The unexpected record is B. Repeat with `guarded` to see it stay deleted.

The server accepts inline records and built-in scenarios. SQL and file paths remain outside the MCP interface. Clients can retain tool inputs and outputs. Use synthetic data.

## Inspect a report

Run `syncproof demo --format json > report.json`. The broken controls intentionally produce exit 1. Open the [dashboard](https://christiansada.github.io/SyncProof/#lab) and choose **Open JSON**. Files are read locally in the browser. See the [roadmap](ROADMAP.md) for current work.
