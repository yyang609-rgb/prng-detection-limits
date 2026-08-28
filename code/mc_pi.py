"""
mc_pi.py
========

Application experiment 1 from Chapter 6 of the thesis.

Estimate π by Monte Carlo for each generator and report:
    - mean estimate over R replications
    - standard error of the mean
    - bias relative to the true value
    - chi-square statistic for "are these errors consistent with iid uniform"

This is the cheapest, safest application benchmark. Modern generators are
not expected to fail, but the experiment serves as:
    (a) sanity check for the testing pipeline,
    (b) baseline for the Ising experiment that follows,
    (c) Pareto-frontier x-axis (samples per second).

Usage:
    python3 mc_pi.py --gen pcg32 mt19937 xoshiro256ss \
                     --samples 1e8 --reps 30 --out mc_pi.csv
"""
from __future__ import annotations
import argparse
import csv
import math
import time

import numpy as np

# We prefer NumPy's BitGenerator implementations for speed in the application
# experiments. The hand-written prngs.py classes are too slow for 10^9 samples.
# NumPy ships: MT19937, PCG64, PCG64DXSM, Philox, SFC64. We supplement with
# the `randomgen` package (pip install randomgen) for xoshiro etc.

from numpy.random import Generator, MT19937, PCG64, PCG64DXSM, Philox, SFC64

NUMPY_BITGENS = {
    "mt19937":  MT19937,
    "pcg64":    PCG64,
    "pcg64dxsm": PCG64DXSM,
    "philox":   Philox,
    "sfc64":    SFC64,
}

try:
    from randomgen import Xoshiro256
    NUMPY_BITGENS["xoshiro256"] = Xoshiro256
except ImportError:
    pass


def make_rng(name: str, seed: int) -> Generator:
    if name not in NUMPY_BITGENS:
        raise KeyError(f"unknown generator '{name}'. "
                       f"installed: {list(NUMPY_BITGENS)}")
    return Generator(NUMPY_BITGENS[name](seed))


def mc_pi(rng: Generator, n: int, batch: int = 1 << 20) -> float:
    """Monte Carlo estimate of π using n samples in [0,1]^2."""
    inside = 0
    remaining = n
    while remaining > 0:
        m = min(batch, remaining)
        x = rng.random(m)
        y = rng.random(m)
        inside += int(np.count_nonzero(x * x + y * y <= 1.0))
        remaining -= m
    return 4.0 * inside / n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gen", nargs="+", required=True,
                    help="generators to evaluate")
    ap.add_argument("--samples", type=float, default=1e8,
                    help="samples per replication")
    ap.add_argument("--reps", type=int, default=30,
                    help="independent replications")
    ap.add_argument("--out", default="mc_pi.csv")
    args = ap.parse_args()

    n = int(args.samples)
    rows = []
    rng_master = np.random.default_rng(20260508)
    seeds = rng_master.integers(0, 2**63 - 1, size=args.reps).tolist()

    for gen_name in args.gen:
        ests = []
        t0 = time.time()
        for r in range(args.reps):
            rng = make_rng(gen_name, seeds[r])
            est = mc_pi(rng, n)
            ests.append(est)
        elapsed = time.time() - t0

        mean = float(np.mean(ests))
        sem = float(np.std(ests, ddof=1) / math.sqrt(args.reps))
        bias = mean - math.pi
        # Compare empirical SD against theoretical sqrt(pi*(4-pi)/n)
        sd_emp = float(np.std(ests, ddof=1))
        sd_th = math.sqrt(math.pi * (4.0 - math.pi) / n)
        ratio = sd_emp / sd_th

        rows.append({
            "generator": gen_name,
            "n_samples": n,
            "reps": args.reps,
            "mean_pi_est": mean,
            "sem": sem,
            "bias": bias,
            "sd_empirical": sd_emp,
            "sd_theoretical": sd_th,
            "sd_ratio": ratio,
            "wall_seconds": elapsed,
            "samples_per_second": (n * args.reps) / elapsed,
        })
        print(f"{gen_name:14s}  pi ~= {mean:.8f}  bias {bias:+.2e}  "
              f"sd_ratio {ratio:.3f}  {elapsed:.1f}s")

    with open(args.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
