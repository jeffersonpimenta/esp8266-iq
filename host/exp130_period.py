"""Is the walk of exp129 periodic? Autocorrelation of the motion measure, against block-shuffled copies (blocks of 6 s keep the short memory)."""
import numpy as np
from exp129_show import S
t, d, w, r = S["walk1"]; g = np.arange(1, t[-1] - 1, .5); x = np.log(np.array([np.median(d[abs(t - a) < 1]) for a in g])); x -= x.mean(); n = len(x); lag = np.arange(8, 140)      # 4 to 70 s
ac = lambda x: np.array([np.corrcoef(x[:-k], x[k:])[0, 1] for k in lag])
A = ac(x); rng = np.random.default_rng(1); B = 12; q = [x[i:i + B] for i in range(0, n - B + 1, B)]; M = np.array([ac(np.concatenate([q[i] for i in rng.permutation(len(q))])).max() for _ in range(500)])
o = [i for i in range(1, len(A) - 1) if A[i] > A[i - 1] and A[i] >= A[i + 1]]; o = sorted(o, key=lambda i: -A[i])[:6]
print("\nperiodicity: best lags s:", [(lag[i] / 2, round(float(A[i]), 2)) for i in o], "| chance: 95 %% of maxima below %.2f, p = %.3f" % (np.percentile(M, 95), np.mean(M >= A.max())))
