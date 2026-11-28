"""
Benchmark harness for the Strat Data search application.

For every data set it measures load time and the average records searched /
search time for a sample of words that ARE in the file and words that are
NOT, comparing:
  iter2 - heap keyed on sequence, full DFS (no pruning)
  iter3 - min-heap keyed on word, DFS with pruning (final version)
  iter4 - iter3 with keys in a parallel list (micro-optimization experiment)
  dict  - hash map word -> sequences (proposed alternative, for comparison)

Usage: python benchmark.py <data folder>
"""
import os
import random
import string
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import iteration2_correctness as it2          # noqa: E402
import strat_search as it3                    # noqa: E402

random.seed(680)
SAMPLE = 200


def iter4_search(keys, items, target):
    """Experiment: same pruned DFS but reads keys from a flat list."""
    n, matches, searched, stack = len(keys), [], 0, [0]
    while stack:
        i = stack.pop()
        searched += 1
        k = keys[i]
        if k > target:
            continue
        if k == target:
            matches.append(items[i][1:])
        r = 2 * i + 2
        if r < n:
            stack.append(r)
        if r - 1 < n:
            stack.append(r - 1)
    return matches, searched


def timed(fn, words):
    total_searched, start = 0, time.perf_counter()
    for w in words:
        _, s = fn(w)
        total_searched += s
    ms = (time.perf_counter() - start) * 1000 / len(words)
    return total_searched / len(words), ms


def fake_word(present):
    while True:
        w = "".join(random.choices(string.ascii_lowercase, k=random.randint(5, 12)))
        if w not in present:
            return w


def main(folder):
    files = sorted(f for f in os.listdir(folder) if f.endswith(".csv"))
    print(f"{'data set':<26}{'n':>8}{'load ms':>9} | {'variant':<6}{'hit avg searched':>18}{'hit ms':>9}"
          f"{'miss avg searched':>19}{'miss ms':>9}")
    for name in files:
        path = os.path.join(folder, name)
        t = time.perf_counter()
        heap3, _ = it3.load_data_set(path)
        load3 = (time.perf_counter() - t) * 1000
        heap2, _ = it2.load_records(path)
        keys = [k for k, _, _ in heap3.items]
        index = {}
        for k, seq, data in heap3.items:
            index.setdefault(k, []).append((seq, data))

        present = set(keys)
        hits = random.sample(sorted(present), min(SAMPLE, len(present)))
        misses = [fake_word(present) for _ in range(SAMPLE)]

        variants = {
            "iter2": lambda w: it2.dfs_all(heap2, w),
            "iter3": lambda w: it3.dfs_search(heap3, w),
            "iter4": lambda w: iter4_search(keys, heap3.items, w.casefold()),
            "dict": lambda w: (index.get(w.casefold(), []), 1),
        }
        for v, fn in variants.items():
            hs, hm = timed(fn, hits)
            ms_, mm = timed(fn, misses)
            label = name.replace("Module 8 ", "") if v == "iter2" else ""
            nstr = f"{len(heap3):,}" if v == "iter2" else ""
            lstr = f"{load3:.1f}" if v == "iter2" else ""
            print(f"{label:<26}{nstr:>8}{lstr:>9} | {v:<6}{hs:>18,.0f}{hm:>9.3f}{ms_:>19,.0f}{mm:>9.3f}")
        # effect of alphabetical position on pruning (largest file only)
        if len(heap3) > 50000:
            first = [w for w in hits if w[0] in "abc"]
            last = [w for w in hits if w[0] in "uvwxyz"]
            fa, _ = timed(variants["iter3"], first)
            la, _ = timed(variants["iter3"], last)
            print(f"{'':<43}| pruning by first letter: a-c avg {fa:,.0f}  vs  u-z avg {la:,.0f}")
        print("-" * 115)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
