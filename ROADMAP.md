# SyncProof roadmap

[v0.2.1 on PyPI](https://pypi.org/project/syncproof/0.2.1/) · [Release notes](https://github.com/Christiansada/SyncProof/releases/tag/v0.2.1) · [User guide](https://christiansada.github.io/SyncProof/guide.html)

SyncProof checks whether the records that arrived match the records you expected. It also supplies small reproducible failures for connector developers.

## Planned releases

A file called `final.csv` can be newer and still be missing orders. We want users to see which records each version preserves and decide what to recover. When the edit order is unknown, the comparison should say so.

These are proposed scopes. [GitHub milestones](https://github.com/Christiansada/SyncProof/milestones) track progress. No release dates are committed.

| Target | Goal | Evidence needed |
| --- | --- | --- |
| [v0.3.0](https://github.com/Christiansada/SyncProof/milestone/1) | Version Intelligence | Compare three exports, explain missing records and show ties or uncertainty. |
| [v0.4.0](https://github.com/Christiansada/SyncProof/milestone/2) | Reconciliation and recovery | Resolve conflicting edits into a new file and verify every original is unchanged. |
| [v0.5.0](https://github.com/Christiansada/SyncProof/milestone/3) | Formats and connectors | Read Excel, Parquet and explicitly selected cloud files with optional dependencies. |
| [v0.6.0](https://github.com/Christiansada/SyncProof/milestone/4) | Developer tools and automation | Validate configurable rules, reporting, field mapping and bounded MCP comparison. |
| [v1.0.0](https://github.com/Christiansada/SyncProof/milestone/5) | Stable release | Document performance, compatibility and independent reproduction. |

## Where to start

[Browse unassigned tasks](https://github.com/Christiansada/SyncProof/issues?q=is%3Aissue%20is%3Aopen%20label%3A%22ready%20for%20contribution%22%20no%3Aassignee) and follow the [contribution guide](CONTRIBUTING.md). For connector work, see the [empty-page recovery fixture](https://github.com/Christiansada/SyncProof/pull/33). Share synthetic data only.

## Merged on main since v0.2.1

Contributors added [duplicate file detection](https://github.com/Christiansada/SyncProof/pull/30), [field completeness checks](https://github.com/Christiansada/SyncProof/pull/31), [a comparison benchmark](https://github.com/Christiansada/SyncProof/pull/32) and [pagination tests](https://github.com/Christiansada/SyncProof/pull/33). Use the source checkout for these additions.

## Already available

| Delivered phase | Scope | Evidence |
| --- | --- | --- |
| 1 · CLI | Local comparison and reproducible REST fixtures | [CLI quickstart](README.md#install-and-run) |
| 2 · Review | Required checks, read-only summaries and optional local OpenHands test suggestions | [Review instructions](CONTRIBUTING.md) |
| 3 · Community | Synthetic reproductions, onboarding and issue templates | [Open work](https://github.com/Christiansada/SyncProof/issues) |
| 4 · Integrations | SQLite and DuckDB snapshots, bounded MCP comparison and simulation | [Integration guide](README.md#connect-an-mcp-client) |
| 5 · Dashboard | Explore synthetic failures and inspect local JSON reports | [Website](https://christiansada.github.io/SyncProof/) |
| 6 · Distribution | Published source and wheel, verified installation and opened community discussion | [Launch discussion](https://github.com/Christiansada/SyncProof/discussions/5) |
