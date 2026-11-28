"""
Strat Data - Record Search Application
Iteration 1 (baseline)

First working draft of the required design:
  * every record from the pipe-delimited file is pushed onto a heap
  * a recursive depth-first search walks the heap (as an implicit binary
    tree) looking for the requested word

Known weaknesses (found during testing, fixed in later iterations):
  * crashes on the header row ("sequence|data")
  * heap is ordered by sequence number, which gives the search no help
  * stops at the first match, so duplicate words are missed
  * search is case-sensitive and does not trim whitespace
"""
import heapq
import sys


def load_records(path):
    heap = []
    with open(path, encoding="utf-8") as f:
        for line in f:
            seq, data = line.strip().split("|")
            heapq.heappush(heap, (int(seq), data))   # fails on header row
    return heap


def dfs(heap, index, target, counter):
    """Recursive pre-order DFS over the implicit tree (children 2i+1, 2i+2)."""
    if index >= len(heap):
        return None
    counter[0] += 1
    if heap[index][1] == target:
        return heap[index]
    found = dfs(heap, 2 * index + 1, target, counter)
    if found:
        return found
    return dfs(heap, 2 * index + 2, target, counter)


def main():
    path = sys.argv[1]
    word = sys.argv[2]
    heap = load_records(path)
    counter = [0]
    result = dfs(heap, 0, word, counter)
    if result:
        print("Data:", result[1])
    else:
        print("Not found")
    print("Records searched:", counter[0])


if __name__ == "__main__":
    main()
