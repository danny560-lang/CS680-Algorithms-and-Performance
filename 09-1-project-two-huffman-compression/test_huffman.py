"""Unit tests for the standalone Huffman implementation (python -m unittest -v)."""
import os
import random
import unittest

import huffman
from records import DataSet, Record


class HuffmanTests(unittest.TestCase):
    def roundtrip(self, data):
        blob, _ = huffman.compress_bytes(data)
        self.assertEqual(huffman.decompress_bytes(blob), data)
        self.assertEqual(huffman.decompress_bytes(blob, naive=True), data)
        return blob

    def test_empty_input(self):
        self.roundtrip(b"")

    def test_single_symbol(self):
        blob = self.roundtrip(b"aaaaaaaaaa")
        self.assertLess(len(blob), 30)

    def test_two_symbols(self):
        self.roundtrip(b"abababbbba")

    def test_all_256_byte_values(self):
        self.roundtrip(bytes(range(256)) * 3)

    def test_random_data(self):
        rng = random.Random(680)
        for size in (1, 7, 8, 9, 1000, 50_000):
            self.roundtrip(bytes(rng.choices(b"abcdefgh |0123456789\n", k=size)))

    def test_skewed_frequencies(self):
        # Fibonacci-like counts produce the deepest possible tree.
        data = b"".join(bytes([65 + i]) * f for i, f in enumerate([1, 1, 2, 3, 5, 8, 13, 21, 34, 55]))
        self.roundtrip(data)

    def test_codes_are_prefix_free(self):
        freq = huffman.count_frequencies(b"the quick brown fox jumps over the lazy dog")
        codes = huffman.canonical_codes(huffman.code_lengths(huffman.build_tree(freq)))
        values = list(codes.values())
        for a in values:
            for b in values:
                if a != b:
                    self.assertFalse(b.startswith(a))

    def test_frequency_counters_agree(self):
        data = os.urandom(5000)
        self.assertEqual(huffman.count_frequencies(data), huffman.count_frequencies_by_scan(data))

    def test_heap_orders_items(self):
        heap, values = huffman.MinHeap(), [random.randint(0, 1000) for _ in range(500)]
        for v in values:
            heap.push(v)
        self.assertEqual([heap.pop() for _ in values], sorted(values))

    def test_bad_magic_rejected(self):
        with self.assertRaises(ValueError):
            huffman.decompress_bytes(b"NOPE" + bytes(20))


class RecordTests(unittest.TestCase):
    LINE = ("0|112109|71|6|coachability nepenthe venomy recusancy frontierman repression ballproof|"
            "c3a97fd9bd45c9e99c60dacc3220327d56f232b83626023ed76c8b8be725e06c")

    def test_record_roundtrip_and_validation(self):
        r = Record.from_line(self.LINE)
        self.assertEqual(r.to_line(), self.LINE)
        self.assertEqual(r.problems(), [])
        self.assertEqual(len(r.data), 7)

    def test_tampered_record_detected(self):
        r = Record.from_line(self.LINE.replace("venomy", "venomz"))
        self.assertIn("SHA-256 mismatch", r.problems())

    def test_malformed_line_rejected(self):
        with self.assertRaises(ValueError):
            DataSet.from_text("index|value|clen|ws|data|validation\n1|2|3\n")


if __name__ == "__main__":
    unittest.main(verbosity=2)
