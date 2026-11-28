"""
Strat Data - Record Search Application
Iteration 3 (final, optimized)

Validates whether a word is present in a pipe-delimited data set
(sequence|data) using a heap to hold the records and a depth-first search
to look for the requested word.

Changes from iteration 2:
  * the heap is now a min-heap keyed on the (case-folded) data word, not on
    the sequence number. Because every child in a min-heap is >= its
    parent, the DFS can prune: when a node's word sorts after the target,
    nothing below it can match, so that whole subtree is skipped.
  * the heap is built bottom-up in O(n) (heapify) instead of n pushes
    (O(n log n)).
  * the data set is loaded once and the user can run many searches
    against it in an interactive loop.
  * load and search times are reported as performance metrics.

Usage:
    python strat_search.py "Module 8 Data Set-1.csv"            (interactive)
    python strat_search.py "Module 8 Data Set-1.csv" befame     (one search)
"""
import sys
import time


class MinHeap:
    """Array-backed binary min-heap. Node i has children 2i+1 and 2i+2."""

    def __init__(self, items=None):
        self.items = list(items) if items else []
        self._heapify()

    def __len__(self):
        return len(self.items)

    def _heapify(self):
        # Bottom-up construction: sift down every internal node, last first.
        for i in range(len(self.items) // 2 - 1, -1, -1):
            self._sift_down(i)

    def _sift_down(self, i):
        items, n = self.items, len(self.items)
        while True:
            left, right, smallest = 2 * i + 1, 2 * i + 2, i
            if left < n and items[left] < items[smallest]:
                smallest = left
            if right < n and items[right] < items[smallest]:
                smallest = right
            if smallest == i:
                return
            items[i], items[smallest] = items[smallest], items[i]
            i = smallest

    def push(self, item):
        items = self.items
        items.append(item)
        i = len(items) - 1
        while i > 0:
            parent = (i - 1) // 2
            if items[i] < items[parent]:
                items[i], items[parent] = items[parent], items[i]
                i = parent
            else:
                break


def parse_line(line):
    """Return (sequence, data) for a valid record line, else None."""
    parts = line.strip().split("|")
    if len(parts) != 2:
        return None
    seq, data = parts[0].strip(), parts[1].strip()
    if not seq.isdigit() or not data or " " in data:
        return None
    return int(seq), data


def load_data_set(path):
    """Read the file into a MinHeap of (search_key, sequence, data)."""
    records, skipped = [], 0
    with open(path, encoding="utf-8-sig") as f:
        for line in f:
            record = parse_line(line)
            if record is None:
                skipped += 1            # header row, blank or malformed line
                continue
            seq, data = record
            records.append((data.casefold(), seq, data))
    return MinHeap(records), skipped


def dfs_search(heap, word):
    """
    Depth-first search of the heap for every record whose data matches word.
    Returns (matches, records_searched).

    Pruning rule: if a node's key is greater than the target, every
    descendant is also greater (min-heap property), so the subtree is
    skipped. Equal keys are still expanded because duplicates of the
    target may sit below a match.
    """
    target = word.casefold()
    items, n = heap.items, len(heap.items)
    matches, searched = [], 0
    stack = [0] if n else []
    while stack:
        i = stack.pop()
        key, seq, data = items[i]
        searched += 1
        if key > target:
            continue                    # prune this whole subtree
        if key == target:
            matches.append((seq, data))
        right = 2 * i + 2
        if right < n:
            stack.append(right)
        if right - 1 < n:
            stack.append(right - 1)
    matches.sort()
    return matches, searched


def validate_word(raw):
    word = raw.strip()
    if not word:
        return None, "Please enter a word to search for."
    if " " in word or "|" in word:
        return None, "Please enter a single word (no spaces or '|')."
    return word, None


def run_search(heap, raw_word):
    word, error = validate_word(raw_word)
    if error:
        print(error)
        return
    start = time.perf_counter()
    matches, searched = dfs_search(heap, word)
    elapsed_ms = (time.perf_counter() - start) * 1000

    if matches:
        for _, data in matches:
            print(f"Data: {data}")
        print(f"Matching records: {len(matches)}")
    else:
        print(f"'{word}' was not located within the data set.")
    print(f"Records searched: {searched:,} of {len(heap):,}")
    print(f"Search time: {elapsed_ms:.3f} ms")


def main(argv):
    if len(argv) < 2:
        print('Usage: python strat_search.py "<data file>" [word]')
        return 1
    path = argv[1]
    try:
        start = time.perf_counter()
        heap, skipped = load_data_set(path)
        load_ms = (time.perf_counter() - start) * 1000
    except FileNotFoundError:
        print(f"Data file not found: {path}")
        return 1

    print(f"Data set: {path}")
    print(f"Records loaded: {len(heap):,}  (lines skipped: {skipped})")
    print(f"Load time: {load_ms:.1f} ms")
    print("-" * 44)

    if len(argv) > 2:                         # single search from the command line
        run_search(heap, " ".join(argv[2:]))
        return 0

    while True:                               # interactive mode
        try:
            raw = input("\nEnter a word to search for (or 'q' to quit): ")
        except EOFError:
            break
        if raw.strip().lower() in ("q", "quit", "exit"):
            break
        run_search(heap, raw)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
