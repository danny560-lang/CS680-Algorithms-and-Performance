"""
Iteration 2 - Correctness fixes
Strat Data record lookup: heap storage + depth-first search.

Changes from Iteration 1:
  * Skips the "sequence|data" header row instead of loading it as a record.
  * Validates each line (exactly two fields, integer sequence) and reports
    malformed lines instead of crashing.
  * Case-insensitive matching ("ino" finds "Ino"), surrounding whitespace ignored.
  * Returns every matching record, because words repeat in the data sets.
  * Iterative DFS with an explicit stack (no recursion).
  * Rejects empty or multi-word search input.

Usage: python iteration2_correctness.py <data_file> <word>
"""
import heapq
import sys


def load_heap(path):
    heap, skipped = [], 0
    with open(path, encoding="utf-8") as f:
        for line_no, line in enumerate(f, start=1):
            line = line.strip()
            if not line:
                continue
            parts = line.split("|")
            if len(parts) != 2 or not parts[0].strip().isdigit():
                if line_no > 1:                 # line 1 is the header row
                    skipped += 1
                continue
            seq, word = int(parts[0]), parts[1].strip()
            heapq.heappush(heap, (word.lower(), seq, word))
    return heap, skipped


def dfs_all(heap, target):
    """Iterative DFS that visits every node and collects all matches."""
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


def main():
    path, raw = sys.argv[1], " ".join(sys.argv[2:]).strip()
    if not raw or " " in raw:
        print("Please enter a single word to search for.")
        return
    heap, skipped = load_heap(path)
    matches, searched = dfs_all(heap, raw.lower())
    if matches:
        for _, _, word in sorted(matches, key=lambda m: m[1]):
            print(f"Data: {word}")
    else:
        print(f'"{raw}" was not located within the data set.')
    print(f"Records searched: {searched:,} of {len(heap):,}")
    if skipped:
        print(f"Malformed lines skipped: {skipped}")


if __name__ == "__main__":
    main()
