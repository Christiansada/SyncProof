# SyncProof roadmap

[v0.2.1 on PyPI](https://pypi.org/project/syncproof/0.2.1/) · [Release notes](https://github.com/Christiansada/SyncProof/releases/tag/v0.2.1) · [User guide](https://christiansada.github.io/SyncProof/guide.html)

SyncProof checks whether the records that arrived match the records you expected. It also supplies small reproducible failures for connector developers.

| Milestone | Scope | Evidence |
| --- | --- | --- |
| 1 · CLI | Local comparison and reproducible REST fixtures | [CLI quickstart](README.md#install-and-run) |
| 2 · Review | Required checks, read-only summaries and optional local OpenHands test suggestions | [Review instructions](CONTRIBUTING.md) |
| 3 · Community | Synthetic reproductions, onboarding and issue templates | [Open work](https://github.com/Christiansada/SyncProof/issues) |
| 4 · Integrations | SQLite and DuckDB snapshots, bounded MCP comparison and simulation | [Integration guide](README.md#connect-an-mcp-client) |
| 5 · Dashboard | Explore synthetic failures and inspect local JSON reports | [Website](https://christiansada.github.io/SyncProof/) |
| 6 · Distribution | Published source and wheel, verified installation and opened community discussion | [Launch discussion](https://github.com/Christiansada/SyncProof/discussions/5) |

## Where to start

- New contributors can [test multiline CSV values](https://github.com/Christiansada/SyncProof/issues/2).
- Connector authors can [design an empty-page recovery fixture](https://github.com/Christiansada/SyncProof/issues/3).
- For a new database, describe a consistent cutoff, how types map to Python values and an exact failing example in an adapter issue.

The next priorities are pagination edge cases and evidence from independent reproductions. Please post only synthetic examples in [Discussions](https://github.com/Christiansada/SyncProof/discussions).
