"""experiments.py - supporting measurements for the written analysis."""
import random, sys, time, tracemalloc, gc
from benchmark import benchmark, report, is_sorted_copy_of
from sorts import quick_sort, merge_sort, heap_sort

def naive_merge_sort(a):
    """Textbook recursive merge sort that slices and builds new lists."""
    if len(a) <= 1: return list(a)
    m = len(a) // 2
    L, R = naive_merge_sort(a[:m]), naive_merge_sort(a[m:])
    out = []; i = j = 0
    while i < len(L) and j < len(R):
        if R[j] < L[i]: out.append(R[j]); j += 1
        else: out.append(L[i]); i += 1
    out.extend(L[i:]); out.extend(R[j:])
    return out

rng = random.Random(42)
n = 100_000
inputs = {
    "random": [rng.randint(0, 1_000_000) for _ in range(n)],
    "sorted": list(range(n)),
    "reversed": list(range(n, 0, -1)),
    "few unique (0-9)": [rng.randint(0, 9) for _ in range(n)],
}
print("== 1. Input patterns, n = 100,000 (3 iterations)")
res = []
for label, data in inputs.items():
    for f in (quick_sort, merge_sort, heap_sort):
        res.append(benchmark(f, data, iterations=3, name=f"{f.__name__} [{label}]", check=is_sorted_copy_of))
report(res, max_ms=400, max_mb=50)

print("\n== 2. Scaling (random input, 3 iterations)")
res = []
for size in (10_000, 100_000, 1_000_000):
    data = [rng.randint(0, 10**9) for _ in range(size)]
    for f in (quick_sort, merge_sort, heap_sort):
        res.append(benchmark(f, data, iterations=3, name=f"{f.__name__}", check=None))
report(res)

print("\n== 3. Textbook recursive merge sort vs. buffered merge sort (n = 100,000)")
data = inputs["random"]
report([benchmark(naive_merge_sort, data, iterations=3, check=is_sorted_copy_of),
        benchmark(merge_sort, data, iterations=3, check=is_sorted_copy_of)], max_ms=400, max_mb=50)

print("\n== 4. Python object sizes")
print(f"sys.getsizeof(int 123456)       = {sys.getsizeof(123456)} bytes  (C int64 = 8 bytes)")
print(f"list of 100,000 ints (pointers)  = {sys.getsizeof(data)/1e6:.2f} MB")
print(f"100,000 int objects              = {sum(sys.getsizeof(x) for x in data)/1e6:.2f} MB")
import numpy as np
print(f"numpy int64 array of 100,000     = {np.array(data).nbytes/1e6:.2f} MB")

print("\n== 5. tracemalloc overhead on timing (quick_sort, n = 100,000)")
def t(traced):
    a = list(data); gc.collect()
    if traced: tracemalloc.start()
    s = time.perf_counter(); quick_sort(a); e = time.perf_counter()
    if traced: tracemalloc.stop()
    return (e - s) * 1000
plain = min(t(False) for _ in range(3)); traced = min(t(True) for _ in range(3))
print(f"untraced {plain:.1f} ms | traced {traced:.1f} ms | overhead x{traced/plain:.2f}")
