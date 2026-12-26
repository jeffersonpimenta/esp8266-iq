"""Are the dips Bluetooth LE advertising? The HackRF listens on the three advertising channels and on 2462 MHz. Only time, length and level; nothing is demodulated."""
import json, collections
from rfmon import *
from hackrf import HackRF
FS = 4e6; B = 40; O = []                                                    # blocks of 10 us
with HackRF(fs=FS, bw=1750000) as h:
    for f in (2402, 2426, 2480, 2462):
        x = h.rx(f * 1e6 + 5e5, int(FS * 5), lna=24, vga=20); n = len(x) // B * B; x = x[:n] - x.mean(); y = x * np.exp(2j * np.pi * 5e5 / FS * (np.arange(n) % 8)); c = np.cumsum(np.r_[0, y]); y = (c[4:] - c[:-4])[:n - B] / 4; p = (abs(y[:len(y) // B * B]) ** 2).reshape(-1, B).mean(1); q = np.median(p)
        k = np.flatnonzero(p > 8 * q); e = np.split(k, np.flatnonzero(np.diff(k) > 2) + 1) if len(k) else []; e = [v for v in e if len(v) >= 8]
        db = np.array([10 * np.log10(p[v].mean() / q) for v in e]); us = np.array([len(v) * 10 for v in e]); t = np.array([v[0] * .01 for v in e])
        adv = (us >= 350) & (us <= 400); r = dict(mhz=f, bursts=len(e), per_s=len(e) / 5, lengths=collections.Counter((us // 20 * 20).tolist()).most_common(6), n376=int(adv.sum()))
        if adv.sum() > 5:
            top = db[adv].max(); s = adv & (db > top - 6); d = np.diff(t[s]); d1 = d[(d > 95) & (d < 115)]; r.update(strongest_db=float(top), strong=int(s.sum()), interval_min=float(d1.min()) if len(d1) else None, interval_mean=float(d1.mean()) if len(d1) else None, interval_max=float(d1.max()) if len(d1) else None, first_ms=t[s][:8].round(2).tolist())
        O.append(r); print(r, flush=True); del x, y, c, p
json.dump(O, open("../captures/exp69.json", "w"))
iv = []
for i in range(3):
    x = np.load(f"../captures/exp68_{i}.npy"); a = abs(x); a = a / np.median(a); k = np.flatnonzero(a < .7); e = np.split(k, np.flatnonzero(np.diff(k) > 2) + 1); t = np.array([q[0] for q in e if 11 <= len(q) <= 18]) * 4354 / 160e3; d = np.diff(t[np.r_[True, np.diff(t) > 5]]); iv += d[(d > 95) & (d < 115)].tolist()
iv = np.array(iv); s = iv / .625; print("dips: interval min/mean/max ms", iv.min().round(2), iv.mean().round(2), iv.max().round(2), "n", len(iv), "| distance to the 0.625 ms grid, median us", round(float(np.median(abs(s - np.round(s))) * 625)), "(random: 156)")
