"""
run_tests.py
============

Drive the empirical-testing experiments described in Chapter 5 / Chapter 6 of
the thesis. The strategy is:

    1. Use either the pure-Python prngs in `prngs.py` or NumPy's `BitGenerator`
       implementations as the data source.
    2. Stream raw 32-bit (or 64-bit) integers as little-endian binary to
       stdout, where it is captured by TestU01 (via its `unif01_CreateExternGenBits`
       interface in C) or PractRand's `RNG_test stdin` mode.

This script is the orchestration layer. The actual statistical heavy lifting
is done by the C/C++ libraries.

Required external tools (install on host machine, not in this script):
    - TestU01      https://simul.iro.umontreal.ca/testu01/tu01.html
    - PractRand    https://pracrand.sourceforge.net/
    - dieharder    `apt install dieharder` on Debian/Ubuntu
    - NIST STS     https://csrc.nist.gov/projects/random-bit-generation/documentation-and-software

Examples:
    # Stream 1 GB of pcg32 to PractRand:
    python3 run_tests.py --gen pcg32 --bytes 1G --raw | RNG_test stdin

    # Stream to dieharder:
    python3 run_tests.py --gen mt19937 --bytes 100M --raw | \
        dieharder -g 200 -a

    # Run SmallCrush via the C harness:
    python3 run_tests.py --gen pcg32 --bytes 4G --raw > /tmp/pcg32.bin
    ./testu01_runner SmallCrush /tmp/pcg32.bin

The two key flags:
    --raw        : write raw little-endian uint32/uint64 bytes to stdout
                   (what TestU01/PractRand/dieharder consume)
    --hex        : write hex digits (for quick eyeballing)
    --bytes N    : how many bytes to write. Suffixes K, M, G, T accepted.
"""

from __future__ import annotations
import argparse
import os
import struct
import subprocess
import sys
import time
from pathlib import Path

import prngs


SUFFIXES = {"K": 1 << 10, "M": 1 << 20, "G": 1 << 30, "T": 1 << 40}


def parse_bytes(s: str) -> int:
    s = s.strip().upper()
    if s[-1] in SUFFIXES:
        return int(float(s[:-1]) * SUFFIXES[s[-1]])
    return int(s)


# ---------------------------------------------------------------------------
# Output streams
# ---------------------------------------------------------------------------
def stream_raw(gen, n_bytes: int, word_bits: int = 32, reverse_bits: bool = False) -> None:
    """
    Write n_bytes of generator output as raw binary to stdout.

    word_bits in (32, 64). reverse_bits flips bit order within each word.
    Used for the Lemire-O'Neill (2019) bit-reversed testing protocol.
    """
    out = sys.stdout.buffer
    if word_bits == 32:
        pack = struct.Struct("<I").pack
        per_word = 4
        emit = gen.next_u32
        bitfmt = 32
    elif word_bits == 64:
        pack = struct.Struct("<Q").pack
        per_word = 8
        emit = gen.next_u64
        bitfmt = 64
    else:
        raise ValueError("word_bits must be 32 or 64")

    if reverse_bits:
        def reverse(x: int, bits: int = bitfmt) -> int:
            r = 0
            for _ in range(bits):
                r = (r << 1) | (x & 1)
                x >>= 1
            return r

    n_words = n_bytes // per_word
    BUF = 1 << 16
    buf = bytearray()
    for i in range(n_words):
        v = emit()
        if reverse_bits:
            v = reverse(v)
        buf += pack(v)
        if len(buf) >= BUF:
            out.write(buf)
            buf.clear()
    if buf:
        out.write(buf)
    out.flush()


def stream_hex(gen, n_words: int, word_bits: int = 32) -> None:
    fmt = "%08x\n" if word_bits == 32 else "%016x\n"
    emit = gen.next_u32 if word_bits == 32 else gen.next_u64
    for _ in range(n_words):
        sys.stdout.write(fmt % emit())


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def main(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--gen", required=True, choices=list(prngs.GENERATOR_REGISTRY))
    p.add_argument("--seed", type=int, default=None)
    p.add_argument("--bytes", default="1M", help="amount to emit (suffixes K/M/G/T)")
    p.add_argument("--word", type=int, default=32, choices=[32, 64])
    p.add_argument("--reverse-bits", action="store_true",
                   help="apply Lemire-O'Neill bit reversal")
    fmt = p.add_mutually_exclusive_group()
    fmt.add_argument("--raw", action="store_true",
                     help="write raw little-endian uint output (default)")
    fmt.add_argument("--hex", action="store_true", help="write hex digits, one per line")
    args = p.parse_args(argv)

    n_bytes = parse_bytes(args.bytes)
    gen = prngs.make(args.gen, args.seed)

    if args.hex:
        per_word = args.word // 4
        n_words = n_bytes // per_word
        stream_hex(gen, n_words, args.word)
    else:
        stream_raw(gen, n_bytes, args.word, args.reverse_bits)


if __name__ == "__main__":
    main()
