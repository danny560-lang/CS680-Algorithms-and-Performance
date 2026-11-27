"""
run_benchmarks.py - Evaluate Python against the team's three requirements.

    1. Sort 100,000 integers in under 400 ms
    2. Keep peak memory under 50 MB during the sort
    3. Provide a reusable benchmarking harness (benchmark.py)

Usage:  python run_benchmarks.py [--n 100000] [--iterations 5] [--seed 42]

Author: Daniel Olaosebikan
"""

import argparse
import platform
import random
import sys

from benchmark import benchmark, report, is_sorted_copy_of
from sorts import quick_sort, merge_sort, heap_sort

TIME_LIMIT_MS = 400
MEMORY_LIMIT_MB = 50


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--n", type=int, default=100_000)
    p.add_argument("--iterations", type=int, default=5)
    p.add_argument("--seed", type=int, default=42)
    p.add_argument("--csv", default="results.csv")
    p.add_argument("--json", default="results.json")
    args = p.parse_args()

    rng = random.Random(args.seed)   # fixed seed -> identical input every run
    data = [rng.randint(0, 1_000_000) for _ in range(args.n)]

    print(f"{platform.python_implementation()} {platform.python_version()} on {platform.machine()} | "
          f"n = {args.n:,} random integers (seed {args.seed}) | {args.iterations} iterations each")
    print(f"Targets: mean time < {TIME_LIMIT_MS} ms, peak memory < {MEMORY_LIMIT_MB} MB\n")

    candidates = [("quick_sort", quick_sort), ("merge_sort", merge_sort), ("heap_sort", heap_sort),
                  ("built-in sorted()", sorted)]
    try:
        import numpy as np
        arr = np.array(data, dtype=np.int64)
        candidates.append(("numpy.sort", lambda a: np.sort(a)))
    except ImportError:
        arr = None

    results = []
    for name, fn in candidates:
        if name == "numpy.sort":
            r = benchmark(fn, arr, iterations=args.iterations, name=name, copy=lambda a: a.copy(),
                          check=lambda res, orig: bool((res[1:] >= res[:-1]).all()) and len(res) == len(orig))
        else:
            r = benchmark(fn, data, iterations=args.iterations, name=name, check=is_sorted_copy_of)
        results.append(r)

    report(results, csv_path=args.csv, json_path=args.json, max_ms=TIME_LIMIT_MS, max_mb=MEMORY_LIMIT_MB)
    print(f"\nResults appended to {args.csv} and written to {args.json}")


if __name__ == "__main__":
    sys.exit(main())
