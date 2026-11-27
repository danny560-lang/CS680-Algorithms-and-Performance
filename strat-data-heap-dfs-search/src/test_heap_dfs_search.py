"""
Automated checks for heap_dfs_search.py.

Output accuracy is verified by comparing every heap/DFS result against a
simple brute-force scan of the same file, for 500 words that exist and
500 that do not, on each of the five data sets.

Run from the project folder:  python -m unittest src/test_heap_dfs_search.py -v
(set DATA_DIR if the data sets are somewhere other than ./data)
"""
import glob
import os
import random
import string
import sys
import unittest

sys.path.insert(0, os.path.dirname(__file__))
import heap_dfs_search as app  # noqa: E402

DATA_DIR = os.environ.get("DATA_DIR", os.path.join(os.path.dirname(__file__), "..", "data"))
DATA_SETS = sorted(glob.glob(os.path.join(DATA_DIR, "Module 8 Data Set-*.csv")))
BOUNDARY = os.path.join(DATA_DIR, "boundary_test.csv")


_LINES = {}


def brute_force(path, word):
    """Reference answer: a plain linear scan of every valid line."""
    if path not in _LINES:
        with open(path, encoding="utf-8-sig") as f:
            _LINES[path] = [line.strip().split("|") for line in f][1:]   # skip header
    return [p[1].strip() for p in _LINES[path]
            if len(p) == 2 and p[1].strip() and p[1].strip().lower() == word.lower()]


def is_heap(heap):
    return all(heap[(i - 1) // 2][0] <= heap[i][0] for i in range(1, len(heap)))


class TestLoading(unittest.TestCase):
    def test_five_data_sets_present(self):
        self.assertEqual(len(DATA_SETS), 5)

    def test_each_data_set_loads_as_valid_heap(self):
        expected = {"1": 1000, "2": 99999, "3": 100000, "4": 100000, "5": 100000}
        for path in DATA_SETS:
            ds = app.load_dataset(path)
            set_no = path.rsplit("-", 1)[1][0]
            self.assertEqual(len(ds.heap), expected[set_no], path)
            self.assertTrue(is_heap(ds.heap), path)

    def test_header_is_not_a_record(self):
        ds = app.load_dataset(DATA_SETS[0])
        self.assertEqual(app.search(ds, "sequence").matches, [])

    def test_empty_field_in_set_2_is_reported(self):
        ds = app.load_dataset(DATA_SETS[1])
        self.assertTrue(any("record 61809 has an empty data field" in p for p in ds.problems))

    def test_boundary_file(self):
        ds = app.load_dataset(BOUNDARY)
        self.assertEqual(len(ds.heap), 4)            # apple, Banana, Apple, zebra
        self.assertEqual(len(ds.problems), 4)


class TestSearchAccuracy(unittest.TestCase):
    def test_matches_brute_force_on_every_data_set(self):
        rng = random.Random(680)
        for path in DATA_SETS:
            ds = app.load_dataset(path)
            words = [w for _, _, w in ds.heap]
            present = rng.sample(words, min(500, len(words)))
            absent = ["".join(rng.choices(string.ascii_lowercase, k=9)) + "q" for _ in range(500)]
            for word in present + absent:
                result = app.search(ds, word)
                got = sorted(w for _, _, w in result.matches)
                self.assertEqual(got, sorted(brute_force(path, word)), (path, word))
                self.assertLessEqual(result.searched, len(ds.heap))

    def test_case_insensitive_and_duplicates(self):
        ds = app.load_dataset(DATA_SETS[1])
        self.assertEqual([w for _, _, w in app.search(ds, "ino").matches], ["Ino"])
        self.assertEqual(len(app.search(ds, "pianola").matches), 6)

    def test_first_and_last_records(self):
        ds = app.load_dataset(DATA_SETS[0])
        self.assertEqual(len(app.search(ds, "pavonian").matches), 1)
        self.assertEqual(len(app.search(ds, "endoscope").matches), 1)

    def test_input_validation(self):
        self.assertIsNotNone(app.validate_input(""))
        self.assertIsNotNone(app.validate_input("   "))
        self.assertIsNotNone(app.validate_input("two words"))
        self.assertIsNone(app.validate_input("  diehard "))

    def test_empty_heap(self):
        self.assertEqual(app.heap_dfs([], "x"), ([], 0))


if __name__ == "__main__":
    unittest.main(verbosity=2)
