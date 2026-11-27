"""
ANI Huffman Compression Application

Commands
  python huff_app.py compress   <data set.csv> <output.huf>
  python huff_app.py decompress <input.huf>    <output.csv>
  python huff_app.py verify     <original.csv> <restored.csv>
  python huff_app.py run        <data set.csv> [output folder]
        (full test plan: read, compress, write, read back, decompress,
         write, compare - with timings for every step)
"""
import hashlib
import math
import os
import sys
import time

import huffman
from records import DataSet, read_dataset, write_dataset


class Timer:
    def __init__(self):
        self.rows = []

    def step(self, label, fn, *args):
        start = time.perf_counter()
        result = fn(*args)
        self.rows.append((label, (time.perf_counter() - start) * 1000))
        return result

    def report(self):
        width = max(len(r[0]) for r in self.rows)
        for label, ms in self.rows:
            print(f"  {label:<{width}}  {ms:10.1f} ms")
        print(f"  {'Total':<{width}}  {sum(ms for _, ms in self.rows):10.1f} ms")


def read_bytes(path):
    with open(path, "rb") as f:
        return f.read()


def write_bytes(path, blob):
    with open(path, "wb") as f:
        f.write(blob)


def entropy_bits(freq):
    total = sum(freq)
    return -sum(f / total * math.log2(f / total) for f in freq if f) if total else 0.0


def compare_files(original_path, restored_path):
    a, b = read_bytes(original_path), read_bytes(restored_path)
    if a == b:
        return True, len(a), None
    diff = next((i for i in range(min(len(a), len(b))) if a[i] != b[i]), min(len(a), len(b)))
    return False, len(a), diff


def fingerprint(path):
    return hashlib.sha256(read_bytes(path)).hexdigest()[:16]


# ---------------------------------------------------------------- commands
def cmd_compress(src, dst):
    dataset = read_dataset(src)
    blob, stats = huffman.compress_bytes(dataset.to_text().encode("utf-8"))
    write_bytes(dst, blob)
    print(f"Compressed {len(dataset):,} records: {os.path.getsize(src):,} -> {len(blob):,} bytes")


def cmd_decompress(src, dst):
    text = huffman.decompress_bytes(read_bytes(src)).decode("utf-8")
    dataset = DataSet.from_text(text)
    write_dataset(dataset, dst)
    print(f"Decompressed {len(dataset):,} records to {dst}")


def cmd_verify(original, restored):
    same, size, diff = compare_files(original, restored)
    valid, bad = read_dataset(restored).validate()
    print("Files identical" if same else f"Files DIFFER at byte {diff:,}")
    print(f"Restored records passing SHA-256/clen/ws checks: {valid:,} ({len(bad)} failed)")
    return same and not bad


def cmd_run(src, outdir="output"):
    os.makedirs(outdir, exist_ok=True)
    base = os.path.splitext(os.path.basename(src))[0]
    huf_path = os.path.join(outdir, base + ".huf")
    out_path = os.path.join(outdir, base + "_restored.csv")
    t = Timer()

    print(f"Data set: {src}")
    # 1. read the original data set into the data structure
    text = t.step("1 Read original file", lambda: open(src, encoding="utf-8", newline="").read())
    dataset = t.step("  Parse into DataSet (list of Record)", DataSet.from_text, text)
    valid, bad = t.step("  Validate records (SHA-256)", dataset.validate)
    # 2. compress and write
    raw = t.step("2 Serialize records to bytes", lambda: dataset.to_text().encode("utf-8"))
    blob, stats = t.step("  Huffman compress (freq, tree, codes, encode)", huffman.compress_bytes, raw)
    t.step("  Write compressed file", write_bytes, huf_path, blob)
    # 3. read compressed and decompress
    blob2 = t.step("3 Read compressed file", read_bytes, huf_path)
    restored_raw = t.step("  Huffman decompress (decode)", huffman.decompress_bytes, blob2)
    restored = t.step("  Parse into DataSet", DataSet.from_text, restored_raw.decode("utf-8"))
    # 4. write uncompressed and compare
    t.step("4 Write uncompressed file", write_dataset, restored, out_path)
    same, size, diff = t.step("5 Compare restored to original", compare_files, src, out_path)

    orig_size, comp_size = os.path.getsize(src), os.path.getsize(huf_path)
    print(f"Records read: {len(dataset):,}   valid: {valid:,}   invalid: {len(bad)}")
    print(f"Distinct symbols: {stats['symbols']}   code lengths: "
          f"{min(len(c) for c in stats['codes'].values())}-{stats['max_code_len']} bits")
    print(f"Average code length: {stats['avg_code_len']:.3f} bits/char "
          f"(entropy {entropy_bits(stats['freq']):.3f})")
    print(f"Original size:   {orig_size:>12,} bytes")
    print(f"Compressed size: {comp_size:>12,} bytes  (header {stats['header_bytes']} bytes)")
    print(f"Compression ratio: {orig_size / comp_size:.3f}:1   space saved: "
          f"{100 * (1 - comp_size / orig_size):.2f}%")
    print("Timings:")
    t.report()
    print(f"Original SHA-256 (first 16): {fingerprint(src)}")
    print(f"Restored SHA-256 (first 16): {fingerprint(out_path)}")
    print("RESULT: restored file is IDENTICAL to the original" if same
          else f"RESULT: MISMATCH at byte {diff:,}")
    return same


def main(argv):
    if len(argv) < 3:
        print(__doc__)
        return 1
    cmd, args = argv[1], argv[2:]
    if cmd == "compress" and len(args) == 2:
        cmd_compress(*args)
    elif cmd == "decompress" and len(args) == 2:
        cmd_decompress(*args)
    elif cmd == "verify" and len(args) == 2:
        return 0 if cmd_verify(*args) else 2
    elif cmd == "run":
        return 0 if cmd_run(*args) else 2
    else:
        print(__doc__)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
