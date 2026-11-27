"""cython_compare.py - compare the pure-Python sorts with Cython-compiled versions.

Build first (requires Cython and a C compiler):
    cd cython_demo && cythonize -i -3 sorts_cy.py typed_sort.pyx
"""
import random, sys
sys.path.insert(0, "cython_demo")
from benchmark import benchmark, report, is_sorted_copy_of
import sorts, sorts_cy, typed_sort

rng = random.Random(42)
d = [rng.randint(0, 1_000_000) for _ in range(100_000)]
rs = []
for f in ("quick_sort", "merge_sort", "heap_sort"):
    rs.append(benchmark(getattr(sorts, f), d, 5, name=f"{f} (CPython)", check=is_sorted_copy_of))
    rs.append(benchmark(getattr(sorts_cy, f), d, 5, name=f"{f} (Cython)", check=is_sorted_copy_of))
rs.append(benchmark(typed_sort.heap_sort_typed, d, 5, name="heap_sort (Cython typed)", check=is_sorted_copy_of))
report(rs, max_ms=400, max_mb=50)
