"""
Standalone Huffman coding for ANI (no compression libraries used).

Pieces, all written from scratch:
  MinHeap            - array-backed binary min-heap (priority queue)
  Node               - Huffman tree node
  count_frequencies  - symbol (byte) frequency table
  build_tree         - greedy Huffman construction using the MinHeap
  code_lengths       - depth of every leaf in the tree
  canonical_codes    - canonical Huffman codes from the code lengths, so
                       the file header only needs (symbol, length) pairs
  encode / decode    - bit packing and table-driven decoding
  decode_naive       - bit-by-bit tree walk (kept for comparison)
  write_compressed / read_compressed - the .huf file format

.huf file layout (all integers big-endian):
  4 bytes  magic b"HUF1"
  8 bytes  length of the original data in bytes
  2 bytes  number of distinct symbols N
  N x 2    (symbol byte, code length)
  1 byte   number of padding bits at the end of the payload
  rest     packed Huffman bit stream
"""

MAGIC = b"HUF1"


# --------------------------------------------------------------------------
# Priority queue
# --------------------------------------------------------------------------
class MinHeap:
    """Binary min-heap stored in a Python list. Children of i: 2i+1, 2i+2."""

    def __init__(self):
        self._items = []

    def __len__(self):
        return len(self._items)

    def push(self, item):
        items = self._items
        items.append(item)
        i = len(items) - 1
        while i > 0:                       # sift up
            parent = (i - 1) // 2
            if items[i] < items[parent]:
                items[i], items[parent] = items[parent], items[i]
                i = parent
            else:
                break

    def pop(self):
        items = self._items
        last = items.pop()
        if not items:
            return last
        top, items[0] = items[0], last
        i, n = 0, len(items)
        while True:                        # sift down
            left, right, smallest = 2 * i + 1, 2 * i + 2, i
            if left < n and items[left] < items[smallest]:
                smallest = left
            if right < n and items[right] < items[smallest]:
                smallest = right
            if smallest == i:
                return top
            items[i], items[smallest] = items[smallest], items[i]
            i = smallest


# --------------------------------------------------------------------------
# Huffman tree
# --------------------------------------------------------------------------
class Node:
    __slots__ = ("freq", "symbol", "left", "right")

    def __init__(self, freq, symbol=None, left=None, right=None):
        self.freq, self.symbol, self.left, self.right = freq, symbol, left, right

    def is_leaf(self):
        return self.left is None and self.right is None


def count_frequencies(data):
    """Frequency table: list of 256 counts indexed by byte value."""
    freq = [0] * 256
    for b in data:                         # iterating bytes yields ints
        freq[b] += 1
    return freq


def count_frequencies_by_scan(data):
    """
    Alternative tried during development: one bytes.count() scan per possible
    symbol (256 scans). Measured ~2.5x SLOWER than the single pass above on
    the 100k-record files, so it is kept only for comparison.
    """
    return [data.count(bytes((b,))) for b in range(256)]


def build_tree(freq):
    """Greedy Huffman construction. Returns the root Node (or None if empty)."""
    heap, order = MinHeap(), 0
    for symbol, f in enumerate(freq):
        if f:
            # (frequency, tie-breaker, node): the counter keeps ordering
            # deterministic and avoids comparing Node objects.
            heap.push((f, order, Node(f, symbol)))
            order += 1
    if len(heap) == 0:
        return None
    if len(heap) == 1:                     # one distinct symbol: give it a
        f, _, only = heap.pop()            # parent so its code is 1 bit
        return Node(f, left=only)
    while len(heap) > 1:
        f1, _, a = heap.pop()
        f2, _, b = heap.pop()
        heap.push((f1 + f2, order, Node(f1 + f2, left=a, right=b)))
        order += 1
    return heap.pop()[2]


def code_lengths(root):
    """Map symbol -> depth of its leaf (iterative DFS)."""
    lengths = {}
    if root is None:
        return lengths
    stack = [(root, 0)]
    while stack:
        node, depth = stack.pop()
        if node.is_leaf():
            lengths[node.symbol] = max(depth, 1)
        else:
            if node.right:
                stack.append((node.right, depth + 1))
            if node.left:
                stack.append((node.left, depth + 1))
    return lengths


def canonical_codes(lengths):
    """Assign canonical codes: shorter codes first, ties broken by symbol."""
    codes, code, prev_len = {}, 0, 0
    for symbol, length in sorted(lengths.items(), key=lambda kv: (kv[1], kv[0])):
        code <<= (length - prev_len)
        codes[symbol] = format(code, f"0{length}b")
        code += 1
        prev_len = length
    return codes


def tree_from_codes(codes):
    """Rebuild a decoding tree from symbol -> bit-string codes."""
    root = Node(0)
    for symbol, bits in codes.items():
        node = root
        for bit in bits:
            if bit == "0":
                node.left = node.left or Node(0)
                node = node.left
            else:
                node.right = node.right or Node(0)
                node = node.right
        node.symbol = symbol
    return root


# --------------------------------------------------------------------------
# Encoding / decoding
# --------------------------------------------------------------------------
def encode(data, codes):
    """Return (packed_bytes, padding_bits) for the input bytes."""
    if not data:
        return b"", 0
    # Translate every byte to its code string, then pack 8 bits per byte.
    table = {sym: code for sym, code in codes.items()}
    bits = data.decode("latin-1").translate(table)
    padding = (-len(bits)) % 8
    bits += "0" * padding
    return int(bits, 2).to_bytes(len(bits) // 8, "big"), padding


def build_decode_table(root):
    """
    Table-driven decoder. Every internal node is a state; for each
    (state, input byte) we precompute the symbols emitted while walking
    those 8 bits and the state we end in. Decoding then costs one table
    lookup per compressed BYTE instead of one tree step per BIT.
    """
    states, index = [], {}
    stack = [root]
    while stack:                                   # number internal nodes
        node = stack.pop()
        if node.is_leaf():
            continue
        index[id(node)] = len(states)
        states.append(node)
        for child in (node.right, node.left):
            if child is not None:
                stack.append(child)

    table = [None] * (len(states) * 256)
    for s, start in enumerate(states):
        for byte in range(256):
            node, out = start, bytearray()
            for shift in range(7, -1, -1):
                node = node.right if (byte >> shift) & 1 else node.left
                if node is None:                   # unused path (padding)
                    node = root
                    break
                if node.is_leaf():
                    out.append(node.symbol)
                    node = root
            table[(s << 8) | byte] = (bytes(out), index[id(node)])
    return table


def decode(payload, root, original_length):
    if original_length == 0:
        return b""
    table, state, out = build_decode_table(root), 0, []
    append = out.append
    for byte in payload:
        chunk, state = table[(state << 8) | byte]
        append(chunk)
    return b"".join(out)[:original_length]         # drop symbols from padding


def decode_naive(payload, root, original_length):
    """Reference decoder: walk the tree one bit at a time."""
    out, node = bytearray(), root
    for byte in payload:
        for shift in range(7, -1, -1):
            node = node.right if (byte >> shift) & 1 else node.left
            if node.is_leaf():
                out.append(node.symbol)
                if len(out) == original_length:
                    return bytes(out)
                node = root
    return bytes(out)


# --------------------------------------------------------------------------
# File format
# --------------------------------------------------------------------------
def compress_bytes(data):
    """Full pipeline in memory. Returns (file_bytes, stats)."""
    freq = count_frequencies(data)
    root = build_tree(freq)
    lengths = code_lengths(root)
    codes = canonical_codes(lengths)
    payload, padding = encode(data, codes)
    header = bytearray(MAGIC)
    header += len(data).to_bytes(8, "big")
    header += len(lengths).to_bytes(2, "big")
    for symbol, length in sorted(lengths.items()):
        header += bytes((symbol, length))
    header.append(padding)
    stats = {"symbols": len(lengths), "max_code_len": max(lengths.values(), default=0),
             "avg_code_len": (sum(freq[s] * l for s, l in lengths.items()) / len(data)) if data else 0,
             "header_bytes": len(header), "payload_bytes": len(payload), "codes": codes, "freq": freq}
    return bytes(header) + payload, stats


def parse_compressed(blob):
    if blob[:4] != MAGIC:
        raise ValueError("Not a HUF1 file")
    original_length = int.from_bytes(blob[4:12], "big")
    n = int.from_bytes(blob[12:14], "big")
    pos, lengths = 14, {}
    for _ in range(n):
        lengths[blob[pos]] = blob[pos + 1]
        pos += 2
    padding = blob[pos]
    payload = blob[pos + 1:]
    return original_length, lengths, padding, payload


def decompress_bytes(blob, naive=False):
    original_length, lengths, _, payload = parse_compressed(blob)
    if original_length == 0:
        return b""
    root = tree_from_codes(canonical_codes(lengths))
    return (decode_naive if naive else decode)(payload, root, original_length)
