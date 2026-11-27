# cython: boundscheck=False, wraparound=False, language_level=3
# Heap sort with C-typed variables: same algorithm as sorts.heap_sort.
cdef void sift(long[:] a, Py_ssize_t start, Py_ssize_t end) noexcept nogil:
    cdef Py_ssize_t root = start, child = 2 * start + 1
    cdef long item = a[start]
    while child <= end:
        if child + 1 <= end and a[child] < a[child + 1]:
            child += 1
        if item < a[child]:
            a[root] = a[child]; root = child; child = 2 * root + 1
        else:
            break
    a[root] = item

def heap_sort_typed(data):
    import array
    arr = array.array('l', data)
    cdef long[:] a = arr
    cdef Py_ssize_t n = a.shape[0], s, end
    cdef long tmp
    with nogil:
        s = n // 2 - 1
        while s >= 0:
            sift(a, s, n - 1); s -= 1
        end = n - 1
        while end > 0:
            tmp = a[0]; a[0] = a[end]; a[end] = tmp
            sift(a, 0, end - 1); end -= 1
    return arr.tolist()
