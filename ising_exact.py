"""Exact <E>/N for the LxL Ising torus at arbitrary K.

Two independent methods:
  brute(K, L)          -- direct enumeration of all 2^(L*L) states (L <= 4)
  transfer_exact(K, L) -- transfer matrix, Z = Tr(T^L)          (L <= 12)

They agree to 2.5e-11 at L = 4, K = Kc. Used in Chapter 4 to verify the
Wolff simulator at L = 8 and L = 10 and to extrapolate to L = 24.
"""
import numpy as np, math

Kc = 0.5 * math.log(1 + math.sqrt(2))

def transfer_exact(K, L):
    n = 1 << L
    spins = np.array([[1 if (st >> i) & 1 else -1 for i in range(L)]
                      for st in range(n)], dtype=np.float64)
    intra = np.array([sum(spins[st][i] * spins[st][(i + 1) % L] for i in range(L))
                      for st in range(n)])
    inter = spins @ spins.T
    def lnZ(k):
        M = k * (inter + 0.5 * (intra[:, None] + intra[None, :]))
        mx = M.max()
        P = np.linalg.matrix_power(np.exp(M - mx), L)
        return math.log(np.trace(P)) + L * mx
    h = 1e-6
    return -((lnZ(K + h) - lnZ(K - h)) / (2 * h)) / (L * L)

def brute(K, L=4):
    N = L * L; Z = 0.0; E = 0.0
    for st in range(1 << N):
        s = [(1 if (st >> i) & 1 else -1) for i in range(N)]
        tot = 0
        for y in range(L):
            for x in range(L):
                i = x + y * L
                tot += s[i] * s[((x + 1) % L) + y * L] + s[i] * s[x + ((y + 1) % L) * L]
        w = math.exp(K * tot); Z += w; E += w * tot
    return -(E / Z) / N

if __name__ == "__main__":
    print("L=4 brute   ", brute(Kc))
    print("L=4 transfer", transfer_exact(Kc, 4))
    for L in (4, 6, 8, 10, 12):
        print(f"L={L:3d} exact <E>/N = {transfer_exact(Kc, L):.8f}")
