"""Is the long training field inside the captures of exp133? Timing search on 40 captures, with the conjugate signal and a wrong sequence as controls."""
import preamble as P, numpy as np
z = np.load("../captures/exp133_1.npz"); X = z["x"][:30]
for name, cj, cfo in (("normal +30 kHz", 0, 30e3), ("normal -30 kHz", 0, -30e3), ("conjugate +30", 1, 30e3), ("conjugate -30", 1, -30e3)):
    r = np.array([P.find(x, cfo, conj=cj, step=50e-9) for x in X]); print(name, "corr median %.3f, elsewhere %.3f; T1 at us:" % tuple(np.median(r[:, 1:], 0)), np.round(np.sort(r[:, 0] * 1e6), 1)[::3])
rng = np.random.default_rng(0); keep = P.L.copy(); P.L = rng.permutation(keep); r = np.array([P.find(x, 30e3, step=50e-9) for x in X]); print("wrong sequence corr %.3f, elsewhere %.3f" % tuple(np.median(r[:, 1:], 0)))
