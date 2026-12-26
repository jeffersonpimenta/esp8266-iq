"""Coincidences of ESP8266 gain changes with bursts per MHz, against the remaining delay. usage: exp81_show.py NAME"""
import sys
from exp81_timed import *
def starts(mask): k = np.flatnonzero(mask); return k[np.r_[True, np.diff(k) > 3]] if len(k) else k
if __name__ == "__main__":
    z = np.load(f"../captures/exp81_{sys.argv[1]}.npz"); LAG = np.arange(-60e-3, 60e-3, 12.8e-6)
    for key in [k[4:] for k in z.files if k.startswith("esp")]:
        f, fs, dt, off = z["meta_" + key]; P = z["hrf_" + key]; x = z["esp_" + key]; a0, s, e = events(x); t = np.array([v[0] for v in e]) / R; L = np.array([len(v) for v in e]); g = (np.arange(NF) - NF / 2) * fs / NF / 1e6 + f; out = []
        for v in np.arange(np.ceil(g[0]), np.floor(g[-1]) + 1):
            b = P[:, abs(g - v) < .55].mean(1); q = np.median(b)
            for thr in (6, 50, 500, 5000):
                h = starts(b > thr * q) * dt + off
                if not 4 <= len(h) <= 400: continue
                d = (t[:, None] - h[None]).ravel(); d = d[abs(d) < .0601]; c = np.histogram(d, np.arange(-.06, .06, 51.2e-6))[0]; c = c[1:] + c[:-1]; mu = c.mean(); i = int(c.argmax()); out.append((round(float((c[i] - mu) / np.sqrt(mu + .2)), 1), round(float(-60 + (i + 1) * .0512), 2), int(v), thr, int(c[i]), len(h), round(float(mu), 2)))
        out.sort(reverse=True); print(key, "events", len(t), "(score, delay ms, MHz, threshold, hits, bursts, chance):", out[:4], flush=True)
