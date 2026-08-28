"""speed_bench.py — measure samples/second for each generator."""
import argparse
import csv
import time

import numpy as np
from numpy.random import Generator, MT19937, PCG64, PCG64DXSM, Philox, SFC64


BG = {"mt19937": MT19937, "pcg64": PCG64, "pcg64dxsm": PCG64DXSM,
      "philox": Philox, "sfc64": SFC64}


def bench(name, n_samples, n_reps=5):
    times = []
    for _ in range(n_reps):
        rng = Generator(BG[name](20260508))
        t0 = time.perf_counter()
        # generate uint32 stream — what test suites consume
        rng.integers(0, 1 << 32, size=n_samples, dtype=np.uint32)
        t1 = time.perf_counter()
        times.append(t1 - t0)
    best = min(times)
    return best, n_samples / best


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--n", type=int, default=int(1e8))
    ap.add_argument("--reps", type=int, default=5)
    ap.add_argument("--out", default="speed.csv")
    args = ap.parse_args()

    rows = []
    print(f"{'generator':12s} {'best_time(s)':>12s} {'M_samples/s':>12s} {'ns/sample':>10s}")
    for name in BG:
        t, sps = bench(name, args.n, args.reps)
        ns = 1e9 / sps
        rows.append({"generator": name, "best_time_s": t,
                     "samples_per_s": sps, "ns_per_sample": ns,
                     "n_samples": args.n})
        print(f"{name:12s} {t:12.3f} {sps/1e6:12.2f} {ns:10.2f}")

    with open(args.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
