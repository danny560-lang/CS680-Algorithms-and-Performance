"""
Performance measurements for the technical report.

  python benchmark.py <folder with the data sets>

Sections
  A. Compression phase breakdown per data set (best of 3 runs)
  B. Decoder comparison: bit-by-bit tree walk vs table-driven decoder
  C. Frequency counting: pure Python loop vs bytes.count
  D. Scaling with the number of records (1k .. 400k)
  E. Peak memory for the 100k-record set
  F. Parallel prototype: chunked frequency count + encoding on all cores
"""
import glob
import multiprocessing as mp
import os
import sys
import time
import tracemalloc

import huffman
from records import DataSet


def best(fn, *args, runs=3):
    times, result = [], None
    for _ in range(runs):
        start = time.perf_counter()
        result = fn(*args)
        times.append((time.perf_counter() - start) * 1000)
    return min(times), result


def phases(raw):
    out = {}
    out["freq"], freq = best(huffman.count_frequencies, raw)
    out["tree"], root = best(huffman.build_tree, freq)
    out["codes"], codes = best(lambda: huffman.canonical_codes(huffman.code_lengths(root)))
    out["encode"], (payload, pad) = best(huffman.encode, raw, codes)
    root = huffman.tree_from_codes(codes)          # decoder uses canonical tree
    out["table"], _ = best(huffman.build_decode_table, root)
    out["decode"], dec = best(huffman.decode, payload, root, len(raw))
    assert dec == raw
    return out, root, payload


# --- parallel prototype ------------------------------------------------------
def _freq_chunk(chunk):
    return huffman.count_frequencies(chunk)


def _encode_chunk(args):
    chunk, codes = args
    return huffman.encode(chunk, codes)


def parallel_compress(raw, workers):
    size = -(-len(raw) // workers)
    chunks = [raw[i:i + size] for i in range(0, len(raw), size)]
    with mp.Pool(workers) as pool:
        partial = pool.map(_freq_chunk, chunks)
        freq = [sum(col) for col in zip(*partial)]
        codes = huffman.canonical_codes(huffman.code_lengths(huffman.build_tree(freq)))
        blocks = pool.map(_encode_chunk, [(c, codes) for c in chunks])
    return blocks          # independently decodable blocks (one per chunk)


def main(folder):
    files = sorted(glob.glob(os.path.join(folder, "*.csv")))
    raws = {os.path.basename(f): open(f, "rb").read() for f in files}

    print("A. Huffman phase timings in ms (best of 3)")
    print(f"{'data set':<12}{'bytes':>12}{'freq':>8}{'tree':>7}{'codes':>7}{'encode':>9}{'table':>8}{'decode':>9}")
    roots = {}
    for name, raw in raws.items():
        t, root, payload = phases(raw)
        roots[name] = (root, payload)
        print(f"{name:<12}{len(raw):>12,}{t['freq']:>8.1f}{t['tree']:>7.2f}{t['codes']:>7.2f}"
              f"{t['encode']:>9.1f}{t['table']:>8.1f}{t['decode']:>9.1f}")

    print("\nB. Decoder comparison (ms)")
    for name in list(raws)[:2]:
        root, payload = roots[name]
        n = len(raws[name])
        tn, _ = best(huffman.decode_naive, payload, root, n, runs=1)
        tt, _ = best(huffman.decode, payload, root, n, runs=1)
        print(f"  {name:<10} bit-by-bit tree walk {tn:>9.1f}   table-driven {tt:>8.1f}   speedup {tn / tt:5.1f}x")

    big = raws[sorted(raws)[1]]
    print("\nC. Frequency counting on a 100k-record set (ms)")
    tl, _ = best(huffman.count_frequencies, big, runs=1)
    tf, _ = best(huffman.count_frequencies_by_scan, big, runs=1)
    print(f"  single pass (used) {tl:8.1f}   256 x bytes.count scans {tf:7.1f}")

    print("\nD. Scaling: full round trip (parse records, compress, decompress)")
    lines = []
    for name in sorted(raws)[1:]:
        lines += raws[name].decode().split("\n")[1:-1]
    lines += lines[:100_000]
    header = "index|value|clen|ws|data|validation"
    print(f"{'records':>9}{'bytes':>13}{'parse ms':>10}{'compress ms':>13}{'decompress ms':>15}{'ms/1k rec':>11}")
    for n in (1_000, 10_000, 50_000, 100_000, 200_000, 400_000):
        text = header + "\n" + "\n".join(lines[:n]) + "\n"
        tp, ds = best(DataSet.from_text, text, runs=1)
        raw = ds.to_text().encode()
        tc, (blob, _) = best(huffman.compress_bytes, raw, runs=1)
        td, back = best(huffman.decompress_bytes, blob, runs=1)
        assert back == raw
        total = tp + tc + td
        print(f"{n:>9,}{len(raw):>13,}{tp:>10.0f}{tc:>13.0f}{td:>15.0f}{total / n * 1000:>11.2f}")

    print("\nE. Peak memory, 100k-record set (tracemalloc)")
    tracemalloc.start()
    ds = DataSet.from_text(big.decode())
    m1 = tracemalloc.get_traced_memory()[1]
    raw = ds.to_text().encode()
    blob, _ = huffman.compress_bytes(raw)
    m2 = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    print(f"  file size {len(big) / 1e6:.1f} MB   DataSet peak {m1 / 1e6:.1f} MB   "
          f"peak through compression {m2 / 1e6:.1f} MB")

    print(f"\nF. Parallel prototype on {os.cpu_count()} cores, 100k-record set (ms)")
    ts, _ = best(huffman.compress_bytes, big, runs=1)
    tpar, blocks = best(parallel_compress, big, os.cpu_count(), runs=1)
    root = huffman.tree_from_codes(huffman.canonical_codes(huffman.code_lengths(
        huffman.build_tree(huffman.count_frequencies(big)))))
    print(f"  single process {ts:8.1f}   {len(blocks)} worker processes {tpar:8.1f}   "
          f"speedup {ts / tpar:4.2f}x")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else ".")
