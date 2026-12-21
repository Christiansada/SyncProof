# Snapshot comparison benchmark

Measure the runtime and peak traced Python allocations of `syncproof.compare`
using deterministic synthetic data. From the repository root, in a Python
3.11+ virtual environment, first install the package from the checkout:

```sh
python -m pip install -e .
python benchmarks/compare.py
```

This is a checkout script, not an installed command. The default runs three
cases at 1,000 rows per snapshot. Larger sizes are opt-in; repeat `--size` to
compare more than one size (the minimum is 2):

```sh
python benchmarks/compare.py --size 10000 --size 100000
```

All cases use distinct string keys and equal source and destination row counts:

- `matching`: independently constructed destination rows match the source.
- `reordered`: the destination contains the same rows in reverse order.
- `duplicate-missing`: the destination's last row is replaced by another
  copy of the first. For 1,000 rows this must report missing `id-0999`,
  duplicates `{"id-0000": 1}`, no unexpected or changed keys, and equal row
  counts. The comparison is expected to return `ok: false`.

Each JSON output line records the Python version, platform, number of rows in
each snapshot, scenario, elapsed seconds, and peak traced bytes. Every case
checks the exact comparison result in both passes, outside the measurements;
an incorrect result interrupts the benchmark.

Elapsed time is a single wall-clock sample of the comparison call without
allocation tracing. A separate call with equivalent inputs uses
`tracemalloc` to record peak traced Python allocations during comparison,
including the returned result. Fixture construction, correctness checks, and
output are outside both measurements. The allocation figure is not total
process RSS, native memory outside Python's tracing, or the memory already
occupied by inputs. The timing is not end-to-end import or I/O time.

Run on the same interpreter and machine for meaningful comparisons. Results
vary with the environment, and large explicit sizes can consume substantial
memory. The automated correctness tests do not enforce performance thresholds.
To rerun them:

```sh
python -m unittest discover -s tests -p test_benchmark.py -v
python -m unittest discover -s tests -v
```
