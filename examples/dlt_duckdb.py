"""Two real dlt loads against the synthetic REST fixture. Run from a fresh directory."""

import os
from pathlib import Path
from tempfile import TemporaryDirectory

os.environ["RUNTIME__DLTHUB_TELEMETRY"] = "false"
import dlt
import duckdb

from syncproof import compare
from syncproof.adapters import SQLSnapshot
from syncproof.lab import fetch, source


def orders(address, order):
    page = 0
    for _ in range(8):
        batch = fetch(address, page, order)
        for key, version in batch["items"]:
            yield {"id": key, "version": version}
        page = batch["next"]
        if page is None:
            return
    raise RuntimeError("Unexpected pagination loop")


def check_order(order):
    with TemporaryDirectory() as tmp, source("ties") as address:
        path = str(Path(tmp) / "orders.duckdb")
        pipeline = dlt.pipeline(
            pipeline_name="syncproof_demo",
            pipelines_dir=tmp,
            destination=dlt.destinations.duckdb(credentials=path),
            dataset_name="demo",
        )
        pipeline.run(
            orders(address, order), table_name="orders", write_disposition="append"
        )
        with duckdb.connect(path) as db:
            rows = list(SQLSnapshot(db, "SELECT id, version FROM demo.orders").rows())
        expected = [{"id": k, "version": v} for k, v in zip("ABCD", [2, 1, 1, 1])]
        return compare(expected, rows, "id")


if __name__ == "__main__":
    unstable = check_order("time")
    stable = check_order("time,id")
    print("Unstable sort:", unstable)
    print("Stable sort:", stable)
    if (
        unstable["missing"] != ["C"]
        or unstable["duplicates"] != {"B": 1}
        or not stable["ok"]
    ):
        raise SystemExit("Unexpected reconciliation results")
