# CS 680 – Advanced Algorithms

My coursework from SNHU's graduate **CS 680 Advanced Algorithms** course (Sep–Nov 2026). Each folder holds the files I submitted for one assignment. Every data structure and algorithm is written from scratch in Python.

| Assignment | What's in it |
|---|---|
| [01-3 Short Paper](01-3-short-paper-rabin-karp-and-lloyds) | Lloyd's algorithm and Rabin-Karp string search |
| [02-1 Comparing Algorithms](02-1-comparing-algorithms) | Sorting algorithm comparison report |
| [02-2 Data Structures](02-2-data-structures) | Data structures evaluation report |
| [03-1 Implementing an Algorithm](03-1-heap-sort-app) | **Heap sort app**: a hand-written heap sort over pipe-delimited data sets with binary search lookup, a benchmark, screenshots and a report |
| [04-1 Writing Source Code for an Algorithm](04-1-avl-tree-search) | **AVL tree search**: a self-balancing AVL tree and search that reports matches and nodes visited, with a report |
| [04-2 Expected Outputs](04-2-short-paper-dna-sequence-search) | DNA sequence search: expected outputs and success criteria |
| [05-1 Project One](05-1-project-one-ani-white-paper) | Algorithmic solution white paper for ANI |
| [06-1 Executing a Test Plan](06-1-executing-a-test-plan) | Strat Data test report |
| [06-2 Developing a Test Plan](06-2-developing-a-test-plan) | Strat Data test plan |
| [07-1 Greedy Choice Property](07-1-short-paper-greedy-choice-huffman) | Huffman coding and the greedy choice property |
| [08-1 Iterating on an Algorithm](08-1-iterating-on-an-algorithm) | **Strat Data search**: a heap plus depth-first search, kept as three iterations (baseline, correctness, optimized), with a benchmark and short paper |
| [09-1 Project Two](09-1-project-two-huffman-compression) | **Huffman compression tool**: hand-built min-heap, Huffman tree, encoder and table-driven decoder that compress and restore data sets, verified with SHA-256. Includes unit tests, a benchmark, the technical report and the test plan |
| [10-1 Journal](10-1-journal-algorithms-and-ai) | Algorithms and AI |

Also included: [`python-sorting-performance/`](python-sorting-performance), a pure-Python quick, merge and heap sort performance evaluation with a reusable benchmark harness and an optional Cython comparison.

**Tech:** Python, unittest, tracemalloc, Cython

## Running the code
```
cd 09-1-project-two-huffman-compression
python -m unittest -v
python huff_app.py run data/data_set_1.csv

cd ../03-1-heap-sort-app && python heap_sort_app.py
cd ../04-1-avl-tree-search && python avl_search.py
cd ../08-1-iterating-on-an-algorithm && python strat_search.py "<data set>.csv"
```
Only small sample data sets are included. The full course data sets are too large for GitHub.
