# CS 680 – Algorithms and Performance

Graduate coursework from SNHU on designing, testing and tuning algorithms in Python. Every data structure is written from scratch, with no library shortcuts.

| Folder | What it is |
|---|---|
| `huffman-compression/` | **Project 2.** A standalone Huffman compression tool: a hand-built min-heap, Huffman tree, encoder and table-driven decoder. It compresses and decompresses pipe-delimited data sets and proves the round trip with SHA-256. Includes unit tests and a benchmark. |
| `strat-data-heap-dfs-search/` | A record search application that loads records onto a heap and finds words with a depth-first search. It includes the earlier iterations for comparison, unit tests, boundary-test data and a benchmark. |
| `python-sorting-performance/` | Pure-Python quick, merge and heap sort measured against time and memory targets (400 ms / 50 MB), with a reusable benchmark harness, input-pattern experiments and an optional Cython comparison. |

**Tech:** Python, unittest, tracemalloc, Cython

## Running
```
cd huffman-compression
python -m unittest -v
python huff_app.py run data/data_set_1.csv

cd ../strat-data-heap-dfs-search
python -m unittest src/test_heap_dfs_search.py -v
python src/heap_dfs_search.py "data/<data set>.csv"

cd ../python-sorting-performance
python run_benchmarks.py
```
Only the small sample data set is included. The full course data sets are about 14 MB each.
