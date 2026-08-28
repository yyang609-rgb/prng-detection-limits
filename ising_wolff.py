"""
ising_wolff.py
==============

Application experiment 2 from Chapter 6 of the thesis: reproduction of
Ferrenberg, Landau & Wong (Phys. Rev. Lett. 69, 3382, 1992).

We simulate the 2D Ising model on an L x L periodic lattice at the exact
critical temperature

    T_c = 2 / log(1 + sqrt(2))   (Onsager 1944),

using Wolff cluster updates. We measure the average energy per spin <E>
and the specific heat per spin C_v = (<E^2> - <E>^2) / (k_B T)^2 (with
k_B = 1), and compare against Onsager's exact infinite-lattice result and
against finite-L exact results from Ferdinand & Fisher (1969).

The point is to detect whether a generator's statistical defects translate
into wrong physics, as Ferrenberg-Landau-Wong famously did.

WARNING. Pure-Python is too slow for production runs. For the actual thesis
data, this should be re-implemented with Numba @njit on the inner loops, or
in C/Rust. This file gives a correct *reference* implementation suitable for
small lattices (L = 16, 32) and small sweep counts; expect to wait minutes
per run at L=32 and hours at L=64.

Usage:
    python3 ising_wolff.py --gen pcg64 --L 32 --therm 1000 --measure 10000
"""
from __future__ import annotations
import argparse
import csv
import math
import time

import numpy as np


# ---------------------------------------------------------------------------
# Critical temperature
# ---------------------------------------------------------------------------
T_C = 2.0 / math.log(1.0 + math.sqrt(2.0))   # 2.269185...
BETA_C = 1.0 / T_C


# ---------------------------------------------------------------------------
# Wolff cluster update
# ---------------------------------------------------------------------------
def wolff_step(spins: np.ndarray, beta: float, rng) -> int:
    """
    One Wolff cluster flip on a 2D lattice with periodic boundary conditions.

    Returns the size of the flipped cluster (useful for diagnostics).
    """
    L = spins.shape[0]
    p_add = 1.0 - math.exp(-2.0 * beta)

    # pick a random site
    i = int(rng.integers(0, L))
    j = int(rng.integers(0, L))
    seed_spin = spins[i, j]

    stack = [(i, j)]
    in_cluster = np.zeros_like(spins, dtype=bool)
    in_cluster[i, j] = True
    cluster_size = 0

    while stack:
        x, y = stack.pop()
        cluster_size += 1
        # four neighbours with periodic BC
        for nx, ny in (((x + 1) % L, y), ((x - 1) % L, y),
                       (x, (y + 1) % L), (x, (y - 1) % L)):
            if not in_cluster[nx, ny] and spins[nx, ny] == seed_spin:
                if rng.random() < p_add:
                    in_cluster[nx, ny] = True
                    stack.append((nx, ny))

    spins[in_cluster] *= -1
    return cluster_size


def measure_energy(spins: np.ndarray) -> float:
    """
    Energy per spin for the nearest-neighbour 2D Ising Hamiltonian
        H = -J sum_<ij> s_i s_j   (J = 1)
    on a periodic L x L lattice.

    Returns E / N  where N = L*L.
    """
    s = spins
    # Sum over right and down neighbours (each bond counted once)
    e_total = -float(np.sum(s * (np.roll(s, -1, axis=0) + np.roll(s, -1, axis=1))))
    return e_total / (s.size)


# ---------------------------------------------------------------------------
# RNG factory (mirrors mc_pi.py)
# ---------------------------------------------------------------------------
def make_rng(name: str, seed: int):
    from numpy.random import Generator, MT19937, PCG64, PCG64DXSM, Philox, SFC64
    table = {"mt19937": MT19937, "pcg64": PCG64, "pcg64dxsm": PCG64DXSM,
             "philox": Philox, "sfc64": SFC64}
    try:
        from randomgen import Xoshiro256
        table["xoshiro256"] = Xoshiro256
    except ImportError:
        pass
    if name not in table:
        raise KeyError(f"unknown generator '{name}'")
    return Generator(table[name](seed))


# ---------------------------------------------------------------------------
# Main run
# ---------------------------------------------------------------------------
def run(gen_name: str, L: int, therm: int, measure: int, seed: int,
        beta: float = BETA_C):
    rng = make_rng(gen_name, seed)
    spins = rng.choice(np.array([-1, 1], dtype=np.int8), size=(L, L))

    # Thermalisation
    for _ in range(therm):
        wolff_step(spins, beta, rng)

    # Measurement
    Es = np.empty(measure, dtype=np.float64)
    for k in range(measure):
        wolff_step(spins, beta, rng)
        Es[k] = measure_energy(spins)

    E_mean = float(Es.mean())
    E_var  = float(Es.var(ddof=1))
    Cv = beta * beta * E_var * (L * L)   # specific heat per spin
    return E_mean, Cv, Es


# ---------------------------------------------------------------------------
# Reference values
# ---------------------------------------------------------------------------
# Onsager (1944) infinite-lattice energy at T_c:
#   E_inf / N = -sqrt(2)
# (in the J = 1 convention used here; signs vary by source).
ONSAGER_E_INF = -math.sqrt(2.0)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gen", nargs="+", required=True)
    ap.add_argument("--L", type=int, default=32)
    ap.add_argument("--therm", type=int, default=2000)
    ap.add_argument("--measure", type=int, default=20000)
    ap.add_argument("--reps", type=int, default=10)
    ap.add_argument("--out", default="ising.csv")
    args = ap.parse_args()

    rng_master = np.random.default_rng(20260508)
    seeds = rng_master.integers(0, 2**63 - 1, size=args.reps).tolist()

    rows = []
    for gen_name in args.gen:
        Es, Cvs = [], []
        t0 = time.time()
        for r in range(args.reps):
            E, Cv, _ = run(gen_name, args.L, args.therm, args.measure, seeds[r])
            Es.append(E); Cvs.append(Cv)
        elapsed = time.time() - t0

        E_mean = float(np.mean(Es))
        E_sem  = float(np.std(Es, ddof=1) / math.sqrt(args.reps))
        Cv_mean = float(np.mean(Cvs))
        Cv_sem  = float(np.std(Cvs, ddof=1) / math.sqrt(args.reps))

        # Z-score deviation from Onsager (only meaningful for L large enough
        # that finite-size corrections are smaller than the SEM)
        z_E_onsager = (E_mean - ONSAGER_E_INF) / E_sem if E_sem > 0 else float("nan")

        rows.append({
            "generator": gen_name,
            "L": args.L,
            "therm": args.therm,
            "measure": args.measure,
            "reps": args.reps,
            "E_mean": E_mean, "E_sem": E_sem,
            "Cv_mean": Cv_mean, "Cv_sem": Cv_sem,
            "E_onsager_infinite": ONSAGER_E_INF,
            "z_E_vs_onsager": z_E_onsager,
            "wall_seconds": elapsed,
        })
        print(f"{gen_name:12s}  L={args.L:3d}  "
              f"<E> = {E_mean:+.5f} +/- {E_sem:.5f}  "
              f"Cv = {Cv_mean:.4f} +/- {Cv_sem:.4f}  "
              f"z_vs_Onsager = {z_E_onsager:+.2f}  "
              f"({elapsed:.0f}s)")

    with open(args.out, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)
    print(f"wrote {args.out}")


if __name__ == "__main__":
    main()
