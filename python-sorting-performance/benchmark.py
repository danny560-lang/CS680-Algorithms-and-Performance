"""
benchmark.py - A small, reusable benchmarking harness.

Any engineer can time a function and capture its peak memory with:

    from benchmark import benchmark, report
    result = benchmark(my_sort, my_list, iterations=5)
    report([result], csv_path="results.csv")

Design notes
- Timing and memory are measured in SEPARATE passes. tracemalloc hooks every
  allocation and slows Python code down (often 2-3x), so timing a traced run
  would overstate run time.
- Each iteration receives a fresh copy of the input that is made OUTSIDE the
  timed region, so in-place functions cannot sort already-sorted data on the
  next iteration and the copy is not counted against the function.
- Garbage collection is run before each measurement and disabled during the
  timed call, so a collection pause from an earlier iteration does not land
  in a later one.
- An optional `check` callable validates every output, so a fast but wrong
  function is never reported as a success.

Author: Daniel Olaosebikan
"""

import csv
import gc
import json
import os
import platform
import statistics
import sys
import time
import tracemalloc
from dataclasses import dataclass, asdict, field


@dataclass
class BenchmarkResult:
    name: str
    input_size: int
    iterations: int
    mean_ms: float
    median_ms: float
    min_ms: float
    max_ms: float
    stdev_ms: float
    peak_memory_mb: float          # peak memory allocated by the call itself
    correct: bool
    python: str = field(default_factory=lambda: f"{platform.python_implementation()} {platform.python_version()}")

    def meets(self, max_ms=None, max_mb=None):
        """True if the result is correct and within the optional limits."""
        ok = self.correct
        if max_ms is not None:
            ok = ok and self.mean_ms < max_ms
        if max_mb is not None:
            ok = ok and self.peak_memory_mb < max_mb
        return ok


def benchmark(func, data, iterations=5, warmup=1, name=None, check=None, copy=list):
    """Benchmark `func(data)`.

    Parameters
    ----------
    func        : callable taking one argument (the input) and returning a result
    data        : the input; a fresh copy is passed to every call
    iterations  : number of timed runs (configurable, default 5)
    warmup      : untimed runs first, so one-time costs are not measured
    name        : label for reports (defaults to func.__name__)
    check       : optional callable(result, original) -> bool for correctness
    copy        : how to copy the input for each run (default: list)

    Returns a BenchmarkResult with timing statistics in milliseconds and peak
    memory in megabytes.
    """
    if iterations < 1:
        raise ValueError("iterations must be at least 1")
    name = name or getattr(func, "__name__", "function")
    correct = True

    for _ in range(warmup):
        func(copy(data))

    # ---- timing pass (no tracing) ----
    times = []
    gc_was_enabled = gc.isenabled()
    for _ in range(iterations):
        arg = copy(data)
        gc.collect()
        gc.disable()
        start = time.perf_counter()
        result = func(arg)
        elapsed = time.perf_counter() - start
        if gc_was_enabled:
            gc.enable()
        times.append(elapsed * 1000.0)
        if check is not None and not check(result, data):
            correct = False
        del result, arg

    # ---- memory pass (tracemalloc) ----
    arg = copy(data)
    gc.collect()
    tracemalloc.start()
    tracemalloc.reset_peak()
    result = func(arg)
    _, peak = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    if check is not None and not check(result, data):
        correct = False
    del result, arg

    return BenchmarkResult(
        name=name,
        input_size=len(data) if hasattr(data, "__len__") else -1,
        iterations=iterations,
        mean_ms=statistics.mean(times),
        median_ms=statistics.median(times),
        min_ms=min(times),
        max_ms=max(times),
        stdev_ms=statistics.stdev(times) if len(times) > 1 else 0.0,
        peak_memory_mb=peak / (1024 * 1024),
        correct=correct,
    )


def report(results, csv_path=None, json_path=None, max_ms=None, max_mb=None, stream=sys.stdout):
    """Print a table of results and optionally save them as CSV and/or JSON.

    If max_ms / max_mb are given, a PASS/FAIL column shows whether each
    result meets those limits.
    """
    header = f"{'Function':<30}{'n':>9}{'iters':>7}{'mean ms':>10}{'median':>9}{'min':>9}{'max':>9}{'stdev':>8}{'peak MB':>9}{'correct':>9}"
    if max_ms is not None or max_mb is not None:
        header += f"{'target':>8}"
    print(header, file=stream)
    print("-" * len(header), file=stream)
    for r in results:
        line = (f"{r.name:<30}{r.input_size:>9,}{r.iterations:>7}{r.mean_ms:>10.1f}{r.median_ms:>9.1f}"
                f"{r.min_ms:>9.1f}{r.max_ms:>9.1f}{r.stdev_ms:>8.1f}{r.peak_memory_mb:>9.2f}{str(r.correct):>9}")
        if max_ms is not None or max_mb is not None:
            line += f"{'PASS' if r.meets(max_ms, max_mb) else 'FAIL':>8}"
        print(line, file=stream)

    rows = [asdict(r) for r in results]
    if csv_path:
        new = not os.path.exists(csv_path)
        with open(csv_path, "a", newline="") as fh:
            w = csv.DictWriter(fh, fieldnames=list(rows[0].keys()))
            if new:
                w.writeheader()
            w.writerows(rows)
    if json_path:
        with open(json_path, "w") as fh:
            json.dump(rows, fh, indent=2)
    return rows


def is_sorted_copy_of(result, original):
    """Standard correctness check for sort functions."""
    return list(result) == sorted(original)
