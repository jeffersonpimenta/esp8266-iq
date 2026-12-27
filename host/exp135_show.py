"""Frames in the free captures: position by power, then the search for the long training field around the start."""
import sys, numpy as np, preamble as P
def bursts(x, lo=700, hi=1300):
    """starts (sample) of bursts with 120 to 230 us, from the smoothed power"""
    q = np.convolve(abs(x - np.median(x.real) - 1j * np.median(x.imag)) ** 2, np.ones(16) / 16, "same"); on = q > 6 * np.percentile(q, 20); e = np.flatnonzero(np.diff(np.r_[0, on, 0])); return [(a, b - a) for a, b in zip(e[::2], e[1::2]) if lo <= b - a <= hi]
if __name__ == "__main__":
    X = np.load(f"../captures/exp135_{sys.argv[1]}.npz")["x"]; B = [(i, a, n) for i, x in enumerate(X) for a, n in bursts(x)]; print("captures", len(X), "bursts", len(B), "length us", np.round(np.array([b[2] for b in B][:12]) / P.FS * 1e6))
    q = abs(X[0]) ; print("level, 64 sample means:", q[:7168].reshape(-1, 64).mean(1).round().astype(int))
    keep = P.L.copy()
    for name, L in (("right", keep), ("wrong", np.random.default_rng(0).permutation(keep))):
        P.L = L
        for cj in (0, 1):
            r = np.array([P.find(X[i][max(a - 20, 0):a + 200], 0, conj=cj, t0=0, t1=30e-6, step=50e-9) for i, a, n in B[:20] if a > 20]); print(name, "conj" if cj else "norm", "corr %.3f elsewhere %.3f" % tuple(np.median(r[:, 1:], 0)), "T1 us", np.round(np.sort(r[:, 0] * 1e6), 1))
