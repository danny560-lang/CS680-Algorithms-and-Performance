"""
Strat Data - Record Search Application
Iteration 2 (correctness)

Changes from iteration 1:
  * header row and malformed lines are skipped (and counted) instead of
    crashing the program
  * whitespace is trimmed and comparisons are case-insensitive (casefold)
  * the DFS collects ALL matching records, so duplicate words are reported
  * input validation: empty input or more than one word is rejected
  * clear "not located" message and a labeled Data field
  * DFS is iterative (explicit stack) instead of recursive

The heap is still ordered by sequence number, so every search must visit
every record (records searched == total records).
"""
import heapq
import sys
import time


def load_records(path):
    heap, skipped = [], 0
    with open(path, encoding="utf-8-sig") as f:
        for line in f:
            parts = line.strip().split("|")
            if len(parts) != 2 or not parts[0].strip().isdigit():
                skipped += 1                      # header / malformed line
                continue
            heapq.heappush(heap, (int(parts[0]), parts[1].strip()))
    return heap, skipped


def dfs_all(heap, target):
    """Iterative pre-order DFS; returns (matches, records_searched)."""
    target = target.casefold()
    matches, searched = [], 0
    stack = [0] if heap else []
    while stack:
        i = stack.pop()
        searched += 1
        seq, data = heap[i]
        if data.casefold() == target:
            matches.append((seq, data))
        right, left = 2 * i + 2, 2 * i + 1
        if right < len(heap):
            stack.append(right)
        if left < len(heap):
            stack.append(left)
    return matches, searched


def main():
    if len(sys.argv) < 3:
        print("Usage: python iteration2_correctness.py <data file> <word>")
        return
    path, word = sys.argv[1], " ".join(sys.argv[2:]).strip()
    if not word or " " in word:
        print("Please enter a single word to search for.")
        return
    heap, skipped = load_records(path)
    start = time.perf_counter()
    matches, searched = dfs_all(heap, word)
    elapsed = (time.perf_counter() - start) * 1000
    for _, data in sorted(matches):
        print(f"Data: {data}")
    if not matches:
        print(f"'{word}' was not located within the data set.")
    print(f"Records searched: {searched:,} of {len(heap):,}")
    print(f"Search time: {elapsed:.2f} ms")


if __name__ == "__main__":
    main()
