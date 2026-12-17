"""Optional local MCP interface. No caller-selected SQL, paths or network endpoints."""

from typing import Annotated, Literal

from mcp.server.fastmcp import FastMCP
from pydantic import Field

from . import compare
from .lab import run

server = FastMCP("SyncProof")
Rows = Annotated[list[dict[str, str]], Field(max_length=500)]
Keys = Annotated[list[str], Field(min_length=1, max_length=8)]


@server.tool()
def compare_snapshots(expected: Rows, actual: Rows, keys: Keys) -> dict:
    """Compare up to 500 string-valued rows per side by ordered key columns.
    Use synthetic data. Reports expose identifiers and changed column names.
    Destination duplicates count extra copies. Composite IDs are JSON array strings.
    """
    for row in expected + actual:
        if len(row) > 64 or any(len(k) > 128 or len(v) > 1024 for k, v in row.items()):
            raise ValueError(
                "Use at most 64 columns, 128-character names and 1024-character values"
            )
    return compare(expected, actual, keys)


@server.tool()
def replay_failure(
    case: Literal["ties", "retry", "crash", "stale", "late", "delete"],
    policy: Literal["naive", "guarded"],
) -> dict:
    """Replay one synthetic fault against ephemeral loopback HTTP and SQLite.
    The naive control should return ok=false. A guarded match covers this fixture only.
    """
    return run(case, policy)


def main():
    server.run(transport="stdio")


if __name__ == "__main__":
    main()
