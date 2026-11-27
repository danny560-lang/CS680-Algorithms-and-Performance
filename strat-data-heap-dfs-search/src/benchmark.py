"""
Performance measurements for the paper.

Compares the three iterations of the heap + DFS search, plus the
alternative structures discussed in the paper (linear scan, sorted list
with binary search, hash map), on all five data sets.

Usage: python benchmark.py <data_dir>
"""
import bisect
import glob
import heapq
import json
import os
import random
import string
import sys
import time
import tracemalloc
from collections import defaultdict

sys.path.insert(0, os.path.dirname(__file__))
import heap_dfs_search as final  # noqa: E402

sys.setrecursionlimit(10000)


# ---- Iteration 1 style: n heappush calls, recursive DFS, first match only
def load_push(entries):
    heap = []
    for e in entries:
        heapq.heappush(heap, e)
    return heap


def dfs_first(heap, i, target, counter):
    if i >= len(heap):
        return None
    counter[0] += 1
    if heap[i][0] == target:
        return heap[i]
    return dfs_first(heap, 2 * i + 1, target, counter) or dfs_first(heap, 2 * i + 2, target, counter)


# ---- Iteration 2 style: iterative DFS over every node
def dfs_full(heap, target):
    matches, searched, stack = [], 0, [0]
    while stack:
        i = stack.pop()
        if i >= len(heap):
            continue
        searched += 1
        if heap[i][0] == target:
            matches.append(heap[i])
        stack.append(2 * i + 2)
        stack.append(2 * i + 1)
    return matches, searched


def timed(fn, items, repeats=3):
    """Best of `repeats` runs, reported as milliseconds per search."""
    best = float("inf")
    for _ in range(repeats):
        start = time.perf_counter()
        out = [fn(x) for x in items]
        best = min(best, time.perf_counter() - start)
    return best / len(items) * 1000, out


def mem(builder):
    tracemalloc.start()
    obj = builder()
    size = tracemalloc.get_traced_memory()[0]
    tracemalloc.stop()
    return obj, size / 1_048_576


def main(data_dir):
    rng = random.Random(680)
    results = {}
    for path in sorted(glob.glob(os.path.join(data_dir, "Module 8 Data Set-*.csv"))):
        name = os.path.basename(path).replace(".csv", "")
        ds = final.load_dataset(path)
        entries = list(ds.heap)
        rng.shuffle(entries)
        n = len(entries)
        words = [w for _, _, w in entries]
        present = [w.lower() for w in rng.sample(words, 300)]
        absent = ["".join(rng.choices(string.ascii_lowercase, k=9)) + "q" for _ in range(300)]
        r = {"n": n}

        t0 = time.perf_counter(); load_push(entries); r["load_push_ms"] = (time.perf_counter() - t0) * 1000
        t0 = time.perf_counter(); h = list(entries); heapq.heapify(h); r["load_heapify_ms"] = (time.perf_counter() - t0) * 1000
        heap = ds.heap

        def it1(w):
            c = [0]; dfs_first(heap, 0, w, c); return c[0]
        for label, words_ in (("present", present), ("absent", absent)):
            ms, counts = timed(it1, words_)
            r[f"it1_{label}_ms"], r[f"it1_{label}_visits"] = ms, sum(counts) / len(counts)
            ms, out = timed(lambda w: dfs_full(heap, w)[1], words_)
            r[f"it2_{label}_ms"], r[f"it2_{label}_visits"] = ms, sum(out) / len(out)
            ms, out = timed(lambda w: final.heap_dfs(heap, w)[1], words_)
            r[f"it3_{label}_ms"], r[f"it3_{label}_visits"] = ms, sum(out) / len(out)
            r[f"it3_{label}_max"] = max(out)

        # alternatives
        ms, _ = timed(lambda w: [e for e in entries if e[0] == w], present + absent)
        r["linear_ms"] = ms
        _, heap_mb = mem(lambda: [(w.lower(), s, w) for _, s, w in entries])
        t0 = time.perf_counter()
        keys_sorted = sorted(entries); keys = [k for k, _, _ in keys_sorted]
        r["sorted_build_ms"] = (time.perf_counter() - t0) * 1000

        def bs(w):
            i = bisect.bisect_left(keys, w); j = bisect.bisect_right(keys, w); return keys_sorted[i:j]
        r["bisect_ms"], _ = timed(bs, present + absent)

        def build_index():
            idx = defaultdict(list)
            for k, s, w in entries:
                idx[k].append((s, w))
            return idx
        t0 = time.perf_counter(); index = build_index(); r["dict_build_ms"] = (time.perf_counter() - t0) * 1000
        r["dict_ms"], _ = timed(lambda w: index.get(w, []), present + absent)
        _, dict_mb = mem(lambda: (lambda e: build_index())(entries))
        r["heap_mb"], r["dict_extra_mb"] = heap_mb, dict_mb
        results[name] = r
        print(name, json.dumps({k: round(v, 4) for k, v in r.items()}))
    json.dump(results, open(os.path.join(os.path.dirname(__file__), "..", "benchmark_results.json"), "w"), indent=1)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(__file__), "..", "data"))
