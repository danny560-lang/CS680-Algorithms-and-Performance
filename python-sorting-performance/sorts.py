"""
sorts.py - Quick sort, merge sort, and heap sort implemented in pure Python.

Each function takes a list of comparable items and returns a NEW sorted list,
leaving the caller's list unchanged. This keeps every benchmark iteration
independent: the harness can pass the same input list again and again.

Author: Daniel Olaosebikan
"""

INSERTION_CUTOFF = 16   # small partitions are faster with insertion sort


def _insertion_sort(a, lo, hi):
    """Sort a[lo..hi] in place (inclusive bounds)."""
    for i in range(lo + 1, hi + 1):
        key = a[i]
        j = i - 1
        while j >= lo and a[j] > key:
            a[j + 1] = a[j]
            j -= 1
        a[j + 1] = key


# ---------------------------------------------------------------------------
# Quick sort
# ---------------------------------------------------------------------------
def quick_sort(data):
    """In-place quick sort on a copy of `data`.

    - Median-of-three pivot selection avoids O(n^2) behavior on sorted input.
    - Hoare-style partitioning swaps from both ends.
    - An explicit stack replaces recursion, so deep inputs never hit Python's
      recursion limit; the larger partition is pushed first so the stack
      stays O(log n).
    - Partitions of INSERTION_CUTOFF or fewer items use insertion sort.
    Average O(n log n) time, O(log n) extra space.
    """
    a = list(data)
    stack = [(0, len(a) - 1)]
    while stack:
        lo, hi = stack.pop()
        if hi - lo < INSERTION_CUTOFF:
            _insertion_sort(a, lo, hi)
            continue
        mid = (lo + hi) // 2
        # median of three: order a[lo], a[mid], a[hi]
        if a[mid] < a[lo]:
            a[lo], a[mid] = a[mid], a[lo]
        if a[hi] < a[lo]:
            a[lo], a[hi] = a[hi], a[lo]
        if a[hi] < a[mid]:
            a[mid], a[hi] = a[hi], a[mid]
        pivot = a[mid]
        i, j = lo, hi
        while i <= j:
            while a[i] < pivot:
                i += 1
            while a[j] > pivot:
                j -= 1
            if i <= j:
                a[i], a[j] = a[j], a[i]
                i += 1
                j -= 1
        # push larger side first so the smaller side is processed next
        if j - lo > hi - i:
            stack.append((lo, j))
            stack.append((i, hi))
        else:
            stack.append((i, hi))
            stack.append((lo, j))
    return a


# ---------------------------------------------------------------------------
# Merge sort
# ---------------------------------------------------------------------------
def merge_sort(data):
    """Bottom-up (iterative) merge sort.

    Runs of INSERTION_CUTOFF items are first sorted with insertion sort, then
    adjacent runs are merged into a single auxiliary buffer of size n, with
    the source and destination buffers swapping roles on each pass. This uses
    one O(n) buffer instead of allocating new lists at every level.
    Stable, O(n log n) time in every case, O(n) extra space.
    """
    src = list(data)
    n = len(src)
    if n < 2:
        return src
    width = INSERTION_CUTOFF
    for lo in range(0, n, width):
        _insertion_sort(src, lo, min(lo + width, n) - 1)
    dst = [None] * n
    while width < n:
        for lo in range(0, n, 2 * width):
            mid = min(lo + width, n)
            hi = min(lo + 2 * width, n)
            i, j, k = lo, mid, lo
            while i < mid and j < hi:
                if src[j] < src[i]:          # take right only if strictly smaller -> stable
                    dst[k] = src[j]; j += 1
                else:
                    dst[k] = src[i]; i += 1
                k += 1
            # copy whichever run has items left (slice assignment runs in C)
            if i < mid:
                dst[k:hi] = src[i:mid]
            elif j < hi:
                dst[k:hi] = src[j:hi]
        src, dst = dst, src
        width *= 2
    return src


# ---------------------------------------------------------------------------
# Heap sort
# ---------------------------------------------------------------------------
def _sift_down(a, start, end):
    """Restore the max-heap property for the subtree rooted at `start`,
    considering only a[0..end] (inclusive)."""
    root = start
    item = a[root]
    child = 2 * root + 1
    while child <= end:
        if child + 1 <= end and a[child] < a[child + 1]:
            child += 1
        if item < a[child]:
            a[root] = a[child]          # move child up instead of swapping
            root = child
            child = 2 * root + 1
        else:
            break
    a[root] = item


def heap_sort(data):
    """In-place heap sort on a copy of `data`.

    Builds a max-heap bottom-up in O(n), then repeatedly moves the maximum to
    the end of the list and re-heapifies the remainder.
    O(n log n) time in every case, O(1) extra space. Not stable.
    """
    a = list(data)
    n = len(a)
    for start in range(n // 2 - 1, -1, -1):
        _sift_down(a, start, n - 1)
    for end in range(n - 1, 0, -1):
        a[0], a[end] = a[end], a[0]
        _sift_down(a, 0, end - 1)
    return a


ALGORITHMS = {
    "quick_sort": quick_sort,
    "merge_sort": merge_sort,
    "heap_sort": heap_sort,
}
