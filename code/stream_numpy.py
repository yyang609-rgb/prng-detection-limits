"""
stream_numpy.py
===============

Fast streamer using NumPy's BitGenerator implementations. Used to feed
dieharder/PractRand/TestU01.

Usage:
    python3 stream_numpy.py --gen mt19937 --bytes 100M > stream.bin
    python3 stream_numpy.py --gen pcg64 --bytes 1G | dieharder -g 200 -a
"""
from __future__ import annotations
import argparse
import sys

import numpy as np
from numpy.random import Generator, MT19937, PCG64, PCG64DXSM, Philox, SFC64

BG = {"mt19937": MT19937, "pcg64": PCG64, "pcg64dxsm": PCG64DXSM,
      "philox": Philox, "sfc64": SFC64}

SUFFIXES = {"K": 1 << 10, "M": 1 << 20, "G": 1 << 30, "T": 1 << 40}


def parse_bytes(s):
    s = s.strip().upper()
    if s[-1] in SUFFIXES:
        return int(float(s[:-1]) * SUFFIXES[s[-1]])
    return int(s)


def reverse_bits_u32(x):
    """Reverse bit order in each uint32 of an array."""
    x = x.astype(np.uint32, copy=True)
    x = ((x & 0x55555555) << 1) | ((x & 0xAAAAAAAA) >> 1)
    x = ((x & 0x33333333) << 2) | ((x & 0xCCCCCCCC) >> 2)
    x = ((x & 0x0F0F0F0F) << 4) | ((x & 0xF0F0F0F0) >> 4)
    x = ((x & 0x00FF00FF) << 8) | ((x & 0xFF00FF00) >> 8)
    x = (x << 16) | (x >> 16)
    return x.astype(np.uint32)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gen", required=True, choices=list(BG))
    ap.add_argument("--seed", type=int, default=20260508)
    ap.add_argument("--bytes", default="100M")
    ap.add_argument("--reverse-bits", action="store_true")
    args = ap.parse_args()

    rng = Generator(BG[args.gen](args.seed))
    n_bytes = parse_bytes(args.bytes)

    out = sys.stdout.buffer
    BUF_BYTES = 4 * (1 << 20)   # 4 MB buffer
    n_words_per_buf = BUF_BYTES // 4
    n_words_total = n_bytes // 4

    written = 0
    while written < n_words_total:
        m = min(n_words_per_buf, n_words_total - written)
        words = rng.integers(0, 1 << 32, size=m, dtype=np.uint32)
        if args.reverse_bits:
            words = reverse_bits_u32(words)
        out.write(words.tobytes())
        written += m
    out.flush()


if __name__ == "__main__":
    main()
