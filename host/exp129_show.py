"""exp129: motion measure over time, threshold from the still recording (its 99th percentile of 3 s medians)."""
import numpy as np
from exp129_motion import features
def load(l):
    z = np.load(f"../captures/exp129_{l}.npz"); return z["t"], np.split(z["h"], np.cumsum(z["n"])[:-1]), z["rssi"]
def smooth(t, d, w=3.0): g = np.arange(0, t[-1], w); return g, np.array([np.median(d[(t >= a) & (t < a + w)]) if ((t >= a) & (t < a + w)).any() else np.nan for a in g])
S = {}
for l in ("still1", "walk1"): t, H, r = load(l); d, w, n = features(t, H); S[l] = (t[len(t) - len(d):], d, w[-len(d):], r[-len(d):])
g, s = smooth(*S["still1"][:2]); th = np.nanpercentile(s, 99); print("still: 3 s medians %.4f to %.4f, threshold %.4f" % (np.nanmin(s), np.nanmax(s), th))
g, s = smooth(*S["walk1"][:2]); _, r = smooth(S["walk1"][0], S["walk1"][3])
for a, x, y in zip(g, s, r): print(f"{a:5.0f} s {x:.4f} {y:6.1f} dBm {'#' * int(x * 200)}{'  <' if x > th else ''}")
print("above threshold: %d of %d" % ((s > th).sum(), len(s)))
