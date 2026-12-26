"""Align the two recordings of exp80 and list which MHz is active during the gain changes of the ESP8266. usage: exp80_show.py NAME"""
import sys, json
from exp80_together import *
name = sys.argv[1]; z = np.load(f"../captures/exp80_{name}.npz"); O = []
for key in [k for k in z.files if k.startswith("esp")]:
    f, rnd = key.split("_")[1:]; x = z[key]; P = z["hrf" + key[3:]]; n = len(P); a0, s, e = events(x); tot = int(len(x) / R / DT); g = (np.arange(NF) - NF / 2) * FS / NF / 1e6 + float(f); mhz = np.arange(np.ceil(g[0]), np.floor(g[-1]) + 1)
    B = np.array([P[:, abs(g - v) < .55].mean(1) for v in mhz]).T; hot = B > 5 * np.median(B, 0)                      # time x MHz
    def mask(sel, w=0):
        q = np.zeros(tot, np.float32)
        for v in sel: q[max(0, int(v[0] / R / DT) - w):int((v[-1] + 1) / R / DT) + 1 + w] = 1
        return q
    M = mask(e); L = 2 * tot; FM = np.fft.rfft(M - M.mean(), L); best = (0,)
    for i in range(len(mhz)):
        h = hot[:, i].astype(float)
        if h.sum() < 8: continue
        c = np.fft.irfft(FM * np.conj(np.fft.rfft(h - h.mean(), L)), L)[:tot - n]; q = (c.max() - np.median(c)) / (1.48 * np.median(abs(c - np.median(c))) + 1e-9); best = max(best, (float(q), int(c.argmax()), float(mhz[i])))
    if best[0] < 12: print(key, "no reliable alignment, best z %.1f" % best[0]); O.append(dict(key=key, z=best[0])); continue
    lag = best[1]; ins = [v for v in e if lag + 2 < v[0] / R / DT < lag + n - 4]; r = dict(key=key, z=round(best[0], 1), lag_ms=round(lag * DT * 1e3, 1), by=best[2])
    for nm, sel in (("short", [v for v in ins if len(v) < 5]), ("long", [v for v in ins if len(v) >= 5])):
        H = np.array([hot[max(0, int(v[0] / R / DT) - lag - 2):int((v[-1] + 1) / R / DT) - lag + 3].any(0) for v in sel]) if sel else np.zeros((0, len(mhz))); W = 7
        ch = np.array([np.convolve(hot[:, i], np.ones(W), "same") > 0 for i in range(len(mhz))]).mean(1); p = H.mean(0) if len(H) else np.zeros(len(mhz)); o = np.argsort(-(p - ch))[:4]
        anyh = float(H.any(1).mean()) if len(H) else 0; r[nm] = dict(n=len(sel), active_any=round(anyh, 2), chance_any=round(float((np.convolve(hot.any(1), np.ones(W), "same") > 0).mean()), 2), top=[(int(mhz[i]), round(float(p[i]), 2), round(float(ch[i]), 3)) for i in o])
    O.append(r); print(r, flush=True)
json.dump(O, open(f"../captures/exp80_{name}.json", "w"))
