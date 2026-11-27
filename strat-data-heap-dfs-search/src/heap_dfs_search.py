"""
Strat Data Record Lookup  (final version - Iteration 3)
Author: Daniel Olaosebikan

Validates whether a word is present in a pipe-delimited data set
(sequence|data). As requested, records are held in a heap and searched
with a depth-first search.

Changes from Iteration 2:
  * Builds the heap in O(n) with heapq.heapify() instead of n pushes.
  * Uses the min-heap ordering to prune the DFS: every node in a subtree is
    >= its root, so once a node's key is greater than the search word, the
    whole subtree is skipped. Matches are still all found.
  * Loads the file once and reuses the heap for many searches
    (interactive mode or several words on the command line).
  * Reports empty data fields and malformed lines by sequence/line number.
  * Times each search so performance can be measured.

Usage:
    python heap_dfs_search.py <data_file>                 # interactive
    python heap_dfs_search.py <data_file> word [word ...] # one search per word
"""
import heapq
import os
import sys
import time
from dataclasses import dataclass, field


@dataclass
class DataSet:
    name: str
    heap: list                      # entries: (lowercase key, sequence, word)
    load_seconds: float
    problems: list = field(default_factory=list)


@dataclass
class SearchResult:
    target: str
    matches: list
    searched: int
    seconds: float


# ---------------------------------------------------------------- loading
def parse_line(line):
    """Return (sequence, word) for a valid record, or raise ValueError."""
    parts = line.split("|")
    if len(parts) != 2:
        raise ValueError(f"expected 2 fields, found {len(parts)}")
    seq_text, word = parts[0].strip(), parts[1].strip()
    if not seq_text.isdigit():
        raise ValueError(f"sequence '{seq_text}' is not an integer")
    if not word:
        raise ValueError(f"record {seq_text} has an empty data field")
    if " " in word:
        raise ValueError(f"record {seq_text} has more than one word")
    return int(seq_text), word


def load_dataset(path):
    start = time.perf_counter()
    entries, problems = [], []
    with open(path, encoding="utf-8-sig") as f:
        for line_no, raw in enumerate(f, start=1):
            line = raw.strip()
            if not line:
                continue
            if line_no == 1 and line.lower() == "sequence|data":
                continue                                  # header row
            try:
                seq, word = parse_line(line)
            except ValueError as err:
                problems.append(f"line {line_no}: {err}")
                continue
            entries.append((word.lower(), seq, word))
    heapq.heapify(entries)                                # O(n) build
    return DataSet(os.path.basename(path), entries,
                   time.perf_counter() - start, problems)


# ---------------------------------------------------------------- searching
def heap_dfs(heap, target):
    """Depth-first search of the heap's implicit tree (children 2i+1, 2i+2).

    Min-heap property: a node's key is <= every key below it. When a node's
    key is greater than the target, nothing in its subtree can match, so the
    subtree is pruned. Returns (matches, records_searched).
    """
    matches, searched = [], 0
    stack = [0] if heap else []
    n = len(heap)
    while stack:
        i = stack.pop()
        searched += 1
        key = heap[i][0]
        if key > target:
            continue                                      # prune subtree
        if key == target:
            matches.append(heap[i])
        right, left = 2 * i + 2, 2 * i + 1
        if right < n:
            stack.append(right)
        if left < n:
            stack.append(left)                            # left visited first
    return matches, searched


def search(dataset, word):
    target = word.strip().lower()
    start = time.perf_counter()
    matches, searched = heap_dfs(dataset.heap, target)
    elapsed = time.perf_counter() - start
    matches.sort(key=lambda m: m[1])                      # file order
    return SearchResult(word.strip(), matches, searched, elapsed)


# ---------------------------------------------------------------- display
def validate_input(word):
    word = word.strip()
    if not word:
        return "Please enter a word to search for."
    if " " in word:
        return "Please enter a single word (no spaces)."
    return None


def show_result(result, total):
    print(f'\nSearch word: "{result.target}"')
    if result.matches:
        for _, _, word in result.matches:
            print(f"  Data: {word}")
        print(f"  Records found: {len(result.matches)}")
    else:
        print(f'  "{result.target}" was not located within the data set.')
    print(f"  Records searched: {result.searched:,} of {total:,}")
    print(f"  Search time: {result.seconds * 1000:.3f} ms")


def show_load(dataset):
    print(f"Data set: {dataset.name}")
    print(f"Records loaded into heap: {len(dataset.heap):,} "
          f"({dataset.load_seconds * 1000:.1f} ms)")
    for problem in dataset.problems:
        print(f"  Skipped {problem}")


def run_search(dataset, word):
    error = validate_input(word)
    if error:
        print(f"\n{error}")
        return None
    result = search(dataset, word)
    show_result(result, len(dataset.heap))
    return result


def main(argv):
    if len(argv) < 2:
        print("Usage: python heap_dfs_search.py <data_file> [word ...]")
        return 1
    try:
        dataset = load_dataset(argv[1])
    except (FileNotFoundError, UnicodeDecodeError) as err:
        print(f"Could not read data set: {err}")
        return 1
    show_load(dataset)

    if len(argv) > 2:
        for word in argv[2:]:
            run_search(dataset, word)
        return 0

    while True:                                           # interactive mode
        try:
            word = input("\nEnter a word to search for (or 'q' to quit): ")
        except EOFError:
            break
        if word.strip().lower() == "q":
            break
        run_search(dataset, word)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
