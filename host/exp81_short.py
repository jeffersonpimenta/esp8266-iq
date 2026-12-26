"""What is on the air during the short gain changes? Events that are not part of a BLE advertising event, delay window -3 to +1 ms. usage: exp81_short.py NAME"""
import sys
from exp81_show import *
z = np.load(f"../captures/exp81_{sys.argv[1]}.npz"); O = []
for key in [k[4:] for k in z.files if k.startswith("esp")]:
    f, fs, dt, off = z["meta_" + key]; P = z["hrf_" + key]; x = z["esp_" + key]; a0, s, e = events(x); t = np.array([v[0] for v in e]) / R; n = np.array([len(v) for v in e]); g = (np.arange(NF) - NF / 2) * fs / NF / 1e6 + f
    ble = t[(n >= 11) & (n <= 18)]; far = np.array([not len(ble) or abs(ble - v).min() > 2.5e-3 for v in t]); inside = (t > off + .005) & (t < off + len(P) * dt - .005); st = t[(n < 5) & far & inside]; out = []
    for v in np.arange(np.ceil(g[0]), np.floor(g[-1]) + 1):
        b = P[:, abs(g - v) < .55].mean(1); q = np.median(b)
        for thr in (6, 50, 500):
            h = np.flatnonzero(b > thr * q) * dt + off
            if len(h) < 3 or not len(st): continue
            lag = np.arange(-60e-3, 60e-3, 25.6e-6); hit = np.zeros(len(lag)); hs = np.sort(h)
            for u in st: j = np.searchsorted(hs, u - lag); d = np.minimum(abs(hs[np.clip(j, 0, len(hs) - 1)] - (u - lag)), abs(hs[np.clip(j - 1, 0, len(hs) - 1)] - (u - lag))); hit += d < 4e-5
            w = (lag > -3e-3) & (lag < 1e-3); i = int(np.argmax(np.where(w, hit, -1))); mu = hit[~w].mean(); out.append((round(float((hit[i] - mu) / np.sqrt(mu + .3)), 1), int(v), thr, int(hit[i]), round(float(mu), 1), int(hit[~w].max()), round(float(lag[i] * 1e3), 2)))
    out.sort(reverse=True); O.append((key, len(st), out[:5])); print(key, "events", len(t), "BLE-like", len(ble), "short alone", len(st), "(score, MHz, thr, hits, chance mean, chance max, delay):", out[:3], flush=True)
