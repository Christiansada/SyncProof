"""SyncProof command-line interface."""

import argparse
import csv
import json
import sys
from html import escape
from pathlib import Path

from . import compare
from .lab import CASES, POLICIES, run


def read_csv(path, key):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        header = next(reader, [])
        if (
            not set(key).issubset(header)
            or len(set(header)) != len(header)
            or any(not h.strip() for h in header)
        ):
            raise ValueError(
                "CSV needs unique nonblank headers including the selected key"
            )
        rows = []
        for line in reader:
            if len(line) != len(header):
                raise ValueError(f"Invalid column count near line {reader.line_num}")
            rows.append(dict(zip(header, line)))
        return set(header), rows


def html(results):
    cards = []
    for r in results:
        label = "Pass" if r["ok"] else "Mismatch"
        name = escape(r.get("case", "Snapshot") + " / " + r.get("policy", "CSV"))
        details = escape(json.dumps(r, indent=2, ensure_ascii=False))
        cards.append(f"""<article><small class="{label}">{label}</small>
        <h2>{name}</h2><p>{r["destination"]} rows stored · {r["expected"]} expected</p>
        <p>{len(r["missing"])} missing · {sum(r["duplicates"].values())} extra copies ·
        {len(r["changed"])} changed · {len(r["unexpected"])} unexpected keys</p>
        <details><summary>Inspect evidence</summary><pre>{details}</pre></details></article>""")
    return (
        """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>SyncProof | Reconciliation</title>
<style>
body{background:#101b2c;color:#f0f4ff;font:16px/1.5 system-ui;margin:5vw auto;width:min(92%,1080px)}
main{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,390px),1fr));gap:16px}
article{min-width:0;padding:22px;background:#192942;border-radius:12px}
h2{margin:8px 0}small{font-weight:bold;text-transform:uppercase;letter-spacing:.1em}
.Pass,summary{color:#6de8ce}.Mismatch{color:#ffaf83}summary{cursor:pointer}pre{overflow:auto}
</style><h1>SyncProof</h1><p>Snapshot comparison · A pass covers only the supplied records and fields.</p>
<main>"""
        + "".join(cards)
        + "</main></html>"
    )


def main(argv=None):
    parser = argparse.ArgumentParser(
        prog="syncproof", description="Check keyed data snapshots."
    )
    sub = parser.add_subparsers(required=True, dest="command")
    demo = sub.add_parser("demo", help="Replay synthetic REST to SQLite failures")
    demo.add_argument("--case", choices=CASES)
    demo.add_argument("--policy", choices=POLICIES)
    check = sub.add_parser("check", help="Compare two UTF-8 CSV snapshots")
    check.add_argument("source", type=Path)
    check.add_argument("destination", type=Path)
    check.add_argument(
        "--key",
        required=True,
        action="append",
        help="Repeat for each column of a composite identity",
    )
    for cmd in [demo, check]:
        cmd.add_argument("--format", choices=["text", "json", "html"], default="text")
        cmd.add_argument("--output", type=Path, help="Create a new report file")
    args = parser.parse_args(argv)
    try:
        if args.command == "demo":
            results = [
                run(c, p)
                for c in CASES
                for p in POLICIES
                if (not args.case or args.case == c)
                and (not args.policy or args.policy == p)
            ]
        else:
            headers, left = read_csv(args.source, args.key)
            other, right = read_csv(args.destination, args.key)
            if headers != other:
                raise ValueError("CSV header sets differ")
            results = [compare(left, right, args.key)]
        if args.format == "json":
            body = json.dumps(results, indent=2, sort_keys=True)
        elif args.format == "html":
            body = html(results)
        else:
            body = "\n".join(
                f"{'PASS' if r['ok'] else 'FAIL'} {r.get('case', 'snapshot'):8} {r.get('policy', ''):7} "
                f"stored={r['destination']} expected={r['expected']} missing={len(r['missing'])} "
                f"extra_copies={sum(r['duplicates'].values())} changed={len(r['changed'])} "
                f"unexpected={len(r['unexpected'])}"
                for r in results
            )
        if args.output:
            with args.output.open("x", encoding="utf-8") as out:
                print(body, file=out)
        else:
            print(body)
        return 0 if all(r["ok"] for r in results) else 1
    except (OSError, ValueError, csv.Error, RuntimeError) as error:
        parser.error(str(error))


if __name__ == "__main__":
    sys.exit(main())
