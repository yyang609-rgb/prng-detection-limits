"""
nist_false_positive.py
======================

Empirical validation of the Pareschi-Rovatti-Setti (2012) and Zhu et al.
(2023) result: NIST SP 800-22 has higher false-positive rates than its
nominal alpha when sample sizes are large.

Methodology:
    1. Take a generator we treat as ground truth (ChaCha20 from PyCryptodome
       or AES-CTR; or, if unavailable, NumPy's PCG64 — not crypto-quality
       but extremely strong empirically).
    2. Generate K independent streams of N bits each.
    3. For each stream, run the SP 800-22 monobit / runs / DFT / etc tests
       (we implement the simpler ones in pure Python here; for the full
       suite, use the NIST reference C code).
    4. At nominal alpha = 0.01, count fraction of streams that fail. The
       expected rate is 1%. Pareschi et al. predict that for some tests at
       large N, the *empirical* rate is significantly higher.

This is a small experiment but it produces a striking plot and is highly
defensible because it's a direct empirical replication of published theory.
"""
from __future__ import annotations
import argparse
import csv
import math
from typing import Callable

import numpy as np
from scipy import special, stats


# ---------------------------------------------------------------------------
# A handful of SP 800-22 tests (selected for ease of pure-Python implementation)
# ---------------------------------------------------------------------------
def test_monobit(bits: np.ndarray) -> float:
    """SP 800-22 §2.1 — Frequency (monobit) test. Returns p-value."""
    n = bits.size
    s_obs = abs(int(bits.sum()) * 2 - n) / math.sqrt(n)
    return float(special.erfc(s_obs / math.sqrt(2.0)))


def test_block_frequency(bits: np.ndarray, M: int = 128) -> float:
    """SP 800-22 §2.2 — Block frequency test."""
    n = bits.size
    N_blocks = n // M
    if N_blocks == 0:
        return float("nan")
    blocks = bits[: N_blocks * M].reshape(N_blocks, M)
    pi = blocks.sum(axis=1) / M
    chi_sq = 4.0 * M * float(np.sum((pi - 0.5) ** 2))
    p = float(special.gammaincc(N_blocks / 2.0, chi_sq / 2.0))
    return p


def test_runs(bits: np.ndarray) -> float:
    """SP 800-22 §2.3 — Runs test."""
    n = bits.size
    pi = bits.sum() / n
    if abs(pi - 0.5) >= 2.0 / math.sqrt(n):
        return 0.0   # prerequisite fails -> reject
    V = 1 + int(np.sum(bits[1:] != bits[:-1]))
    num = abs(V - 2.0 * n * pi * (1.0 - pi))
    den = 2.0 * math.sqrt(2.0 * n) * pi * (1.0 - pi)
    return float(special.erfc(num / den))


TESTS = {
    "monobit":          test_monobit,
    "block_frequency":  test_block_frequency,
    "runs":             test_runs,
}


# ---------------------------------------------------------------------------
# Main experiment
# ---------------------------------------------------------------------------
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gen", default="pcg64",
                    help="numpy bit generator name (mt19937/pcg64/philox/sfc64)")
    ap.add_argument("--N-bits", type=float, default=1e6,
                    help="bits per stream")
    ap.add_argument("--K-streams", type=int, default=1000,
                    help="number of independent streams")
    ap.add_argument("--alpha", type=float, default=0.01,
                    help="nominal significance level")
    ap.add_argument("--out", default="nist_fp.csv")
    args = ap.parse_args()

    from numpy.random import Generator, MT19937, PCG64, Philox, SFC64
    table = {"mt19937": MT19937, "pcg64": PCG64,
             "philox": Philox, "sfc64": SFC64}
    if args.gen not in table:
        raise SystemExit(f"unknown generator: {args.gen}")
    bg = table[args.gen]

    N = int(args.N_bits)
    rng_master = np.random.default_rng(20260508)
    seeds = rng_master.integers(0, 2**63 - 1, size=args.K_streams).tolist()

    pvals = {tname: [] for tname in TESTS}

    for k in range(args.K_streams):
        rng = Generator(bg(seeds[k]))
        # produce N bits efficiently as a uint8 array of {0,1}
        n_words = (N + 31) // 32
        words = rng.integers(0, 2**32, size=n_words, dtype=np.uint32)
        # unpack to bits; keep first N bits
        bits = np.unpackbits(words.view(np.uint8), bitorder="little")[:N]
        for tname, tfun in TESTS.items():
            pvals[tname].append(tfun(bits))

    # Compute empirical false-positive rates and KS test against U[0,1]
    rows = []
    for tname, ps in pvals.items():
        arr = np.array(ps)
        fp_rate = float((arr < args.alpha).mean())
        ks = stats.kstest(arr, "uniform")
        rows.append({
            "test": tname,
            "n_streams": args.K_streams,
            "n_bits_per_stream": N,
            "alpha_nominal": args.alpha,
            "fp_rate_empirical": fp_rate,
            "fp_rate_excess": fp_rate - args.alpha,
            "ks_statistic": float(ks.statistic),
            "ks_pvalue": float(ks.pvalue),
            "min_pvalue": float(arr.min()),
            "max_pvalue": float(arr.max()),
        })
        print(f"{tname:18s}  empirical FP @ α={args.alpha} : {fp_rate:.4f}   "
              f"KS p-value: {ks.pvalue:.3f}")

    with open(args.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
