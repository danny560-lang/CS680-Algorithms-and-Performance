"""
Iteration 1 - Baseline
Strat Data record lookup: heap storage + depth-first search.

Reads a pipe-delimited file (sequence|data), pushes every record onto a
min-heap, then runs a recursive depth-first search over the heap's
implicit binary tree until the word is found.

Usage: python iteration1_baseline.py <data_file> <word>
"""
import heapq
import sys


def load_heap(path):
    heap = []
    with open(path) as f:
        for line in f:
            seq, word = line.strip().split("|")
            heapq.heappush(heap, (word, seq))      # one push per record
    return heap


def dfs(heap, index, target, counter):
    """Recursive pre-order DFS; node i has children 2i+1 and 2i+2."""
    if index >= len(heap):
        return None
    counter[0] += 1
    word, seq = heap[index]
    if word == target:
        return heap[index]
    left = dfs(heap, 2 * index + 1, target, counter)
    if left:
        return left
    return dfs(heap, 2 * index + 2, target, counter)


def main():
    path, target = sys.argv[1], sys.argv[2]
    heap = load_heap(path)
    counter = [0]
    result = dfs(heap, 0, target, counter)
    if result:
        print(f"Data: {result[0]}")
    else:
        print(f'"{target}" was not located within the data set.')
    print(f"Records searched: {counter[0]}")


if __name__ == "__main__":
    main()
