"""
prngs.py
========

Reference implementations of pseudorandom number generators benchmarked in
this thesis. Each generator class exposes:

    .next_u32()  -> int in [0, 2**32)
    .next_u64()  -> int in [0, 2**64)
    .seed(s)     -> reseed
    .state_bits  -> int

Implementations are pure-Python (slow but transparent). For speed, use NumPy's
`numpy.random.Generator` with the corresponding `BitGenerator` for the actual
benchmarking runs; these classes are for pedagogy and for the headroom
experiments where we shrink state size below what NumPy supports.

WARNING. None of these generators (except where noted) is suitable for
cryptographic use.
"""

from __future__ import annotations
import struct


MASK32 = 0xFFFF_FFFF
MASK64 = 0xFFFF_FFFF_FFFF_FFFF


# ---------------------------------------------------------------------------
# Helper
# ---------------------------------------------------------------------------
def rotr(x: int, k: int, bits: int = 64) -> int:
    """Right rotation of x by k bits, treating x as a `bits`-wide integer."""
    mask = (1 << bits) - 1
    x &= mask
    return ((x >> k) | (x << (bits - k))) & mask


# ---------------------------------------------------------------------------
# 1. Linear Congruential Generator (parametric width — for headroom analysis)
# ---------------------------------------------------------------------------
class LCG:
    """
    x_{n+1} = (a * x_n + c) mod m,   m = 2**bits.

    Parameters from Numerical Recipes (LCG32) and L'Ecuyer (LCG64).
    For the headroom experiment we deliberately allow arbitrary `bits`.
    """

    # Some known-good (a, c) pairs by modulus width.
    PARAMS = {
        16: (0x6C8F, 0x3037),                              # toy
        32: (1664525, 1013904223),                         # Numerical Recipes
        48: (0x5DEECE66D, 0xB),                            # drand48
        64: (6364136223846793005, 1442695040888963407),    # Knuth MMIX
        96: (0x27BB2EE687B0B0FD_2535_9E3779B9, 1),         # placeholder; replace
        128: (0xDA942042E4DD58B5_2545F4914F6CDD1D, 1),     # placeholder; replace
    }

    def __init__(self, bits: int = 64, seed: int = 0xDEADBEEF):
        if bits not in self.PARAMS:
            raise ValueError(f"No tabulated parameters for {bits} bits.")
        self.bits = bits
        self.mask = (1 << bits) - 1
        self.a, self.c = self.PARAMS[bits]
        self.a &= self.mask
        self.c &= self.mask
        self.state = seed & self.mask
        self.state_bits = bits

    def seed(self, s: int) -> None:
        self.state = s & self.mask

    def _step(self) -> int:
        self.state = (self.a * self.state + self.c) & self.mask
        return self.state

    def next_u32(self) -> int:
        if self.bits >= 64:
            return self._step() >> (self.bits - 32)  # high bits are best
        return self._step() & MASK32

    def next_u64(self) -> int:
        if self.bits >= 128:
            return self._step() >> (self.bits - 64)
        # combine two outputs if needed
        hi = self._step()
        lo = self._step()
        return ((hi << 32) | (lo & MASK32)) & MASK64


# ---------------------------------------------------------------------------
# 2. RANDU — the famous bad LCG, kept as a positive control
# ---------------------------------------------------------------------------
class RANDU:
    """
    The IBM 1960s LCG: x_{n+1} = 65539 * x_n mod 2**31.
    Notorious for the 15-hyperplane lattice failure in 3D.
    """
    def __init__(self, seed: int = 1):
        if seed % 2 == 0:
            raise ValueError("RANDU seed must be odd.")
        self.state = seed & 0x7FFF_FFFF
        self.state_bits = 31

    def seed(self, s: int) -> None:
        if s % 2 == 0:
            raise ValueError("RANDU seed must be odd.")
        self.state = s & 0x7FFF_FFFF

    def next_u32(self) -> int:
        self.state = (65539 * self.state) & 0x7FFF_FFFF
        return self.state

    def next_u64(self) -> int:
        return (self.next_u32() << 32) | self.next_u32()


# ---------------------------------------------------------------------------
# 3. Mersenne Twister MT19937
# ---------------------------------------------------------------------------
class MT19937:
    """
    Reference Python implementation of MT19937, after Matsumoto & Nishimura
    (1998). Used here for clarity, not speed; for benchmarking call
    numpy.random.MT19937 instead.
    """
    N = 624
    M = 397
    MATRIX_A = 0x9908B0DF
    UPPER_MASK = 0x80000000
    LOWER_MASK = 0x7FFFFFFF

    def __init__(self, seed: int = 5489):
        self.mt = [0] * self.N
        self.index = self.N + 1
        self.state_bits = self.N * 32
        self.seed(seed)

    def seed(self, s: int) -> None:
        self.mt[0] = s & MASK32
        for i in range(1, self.N):
            self.mt[i] = (1812433253 * (self.mt[i - 1] ^ (self.mt[i - 1] >> 30)) + i) & MASK32
        self.index = self.N

    def _generate(self) -> None:
        for i in range(self.N):
            y = (self.mt[i] & self.UPPER_MASK) + (self.mt[(i + 1) % self.N] & self.LOWER_MASK)
            self.mt[i] = self.mt[(i + self.M) % self.N] ^ (y >> 1)
            if y % 2 != 0:
                self.mt[i] ^= self.MATRIX_A
        self.index = 0

    def next_u32(self) -> int:
        if self.index >= self.N:
            self._generate()
        y = self.mt[self.index]
        self.index += 1
        # Tempering
        y ^= y >> 11
        y ^= (y << 7) & 0x9D2C5680
        y ^= (y << 15) & 0xEFC60000
        y ^= y >> 18
        return y & MASK32

    def next_u64(self) -> int:
        return (self.next_u32() << 32) | self.next_u32()


# ---------------------------------------------------------------------------
# 4. PCG (XSH-RR variant) — pcg32
# ---------------------------------------------------------------------------
class PCG32:
    """
    pcg32, the simplest PCG variant. State: 64 bits. Output: 32 bits.
    Construction (O'Neill 2014):
       state = state * MULT + inc           (LCG step)
       xorshifted = (((state >> 18) ^ state) >> 27) & 0xFFFFFFFF
       rot = state >> 59
       output = rotr32(xorshifted, rot)
    """
    MULT = 6364136223846793005
    DEFAULT_INC = 1442695040888963407  # must be odd

    def __init__(self, seed: int = 0x853C49E6748FEA9B, inc: int = DEFAULT_INC):
        self.inc = inc | 1
        self.state = 0
        self.state_bits = 64
        self.seed(seed)

    def seed(self, s: int) -> None:
        self.state = 0
        self._step()
        self.state = (self.state + s) & MASK64
        self._step()

    def _step(self) -> int:
        old = self.state
        self.state = (self.state * self.MULT + self.inc) & MASK64
        return old

    def next_u32(self) -> int:
        old = self._step()
        xorshifted = (((old >> 18) ^ old) >> 27) & MASK32
        rot = old >> 59
        return rotr(xorshifted, rot, bits=32)

    def next_u64(self) -> int:
        return (self.next_u32() << 32) | self.next_u32()


# ---------------------------------------------------------------------------
# 5. xoshiro256** (Blackman & Vigna 2021)
# ---------------------------------------------------------------------------
class Xoshiro256SS:
    """
    xoshiro256** : 256 bits of state, 64-bit output, period 2^256 - 1.
    Reference: Blackman & Vigna, ACM TOMS 2021.
    """

    def __init__(self, seed: int = 0xDEADBEEFCAFEBABE):
        self.s = [0, 0, 0, 0]
        self.state_bits = 256
        self.seed(seed)

    def seed(self, s: int) -> None:
        # SplitMix64 to fill state, as recommended by Vigna
        x = s & MASK64
        for i in range(4):
            x = (x + 0x9E3779B97F4A7C15) & MASK64
            z = x
            z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & MASK64
            z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & MASK64
            z ^= z >> 31
            self.s[i] = z & MASK64
        if all(v == 0 for v in self.s):
            self.s[0] = 1   # state must not be all zero

    def next_u64(self) -> int:
        result = (rotr((self.s[1] * 5) & MASK64, 64 - 7) * 9) & MASK64
        t = (self.s[1] << 17) & MASK64
        self.s[2] ^= self.s[0]
        self.s[3] ^= self.s[1]
        self.s[1] ^= self.s[2]
        self.s[0] ^= self.s[3]
        self.s[2] ^= t
        self.s[3] = rotr(self.s[3], 64 - 45)
        return result

    def next_u32(self) -> int:
        return self.next_u64() >> 32   # use high bits — low bits of `+` variants are weak


# ---------------------------------------------------------------------------
# 6. xoshiro256+ — kept specifically to demonstrate the Lemire-O'Neill 2019
#    bit-reversed-fail result.
# ---------------------------------------------------------------------------
class Xoshiro256P(Xoshiro256SS):
    def next_u64(self) -> int:
        result = (self.s[0] + self.s[3]) & MASK64
        t = (self.s[1] << 17) & MASK64
        self.s[2] ^= self.s[0]
        self.s[3] ^= self.s[1]
        self.s[1] ^= self.s[2]
        self.s[0] ^= self.s[3]
        self.s[2] ^= t
        self.s[3] = rotr(self.s[3], 64 - 45)
        return result


# ---------------------------------------------------------------------------
# Public registry
# ---------------------------------------------------------------------------
GENERATOR_REGISTRY = {
    "lcg32":         lambda seed=1: LCG(bits=32, seed=seed),
    "lcg64":         lambda seed=1: LCG(bits=64, seed=seed),
    "lcg128":        lambda seed=1: LCG(bits=128, seed=seed),
    "randu":         lambda seed=1: RANDU(seed=seed),
    "mt19937":       lambda seed=5489: MT19937(seed=seed),
    "pcg32":         lambda seed=0x853C49E6748FEA9B: PCG32(seed=seed),
    "xoshiro256ss":  lambda seed=0xDEADBEEFCAFEBABE: Xoshiro256SS(seed=seed),
    "xoshiro256p":   lambda seed=0xDEADBEEFCAFEBABE: Xoshiro256P(seed=seed),
}


def make(name: str, seed=None):
    """Construct a generator by name from the registry."""
    if name not in GENERATOR_REGISTRY:
        raise KeyError(f"Unknown generator '{name}'. Known: {list(GENERATOR_REGISTRY)}")
    if seed is None:
        return GENERATOR_REGISTRY[name]()
    return GENERATOR_REGISTRY[name](seed)


if __name__ == "__main__":
    # Quick smoke test
    for name in GENERATOR_REGISTRY:
        g = make(name)
        sample = [g.next_u32() for _ in range(5)]
        print(f"{name:16s}  state={g.state_bits:5d} bits   first 5 u32 = {sample}")
