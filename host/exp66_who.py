"""Independent witness: the HackRF only listens (20 MHz around channel 11). Bursts: time, length, centre frequency, width, level. Nothing is demodulated."""
import json, collections
from rfmon import *
from hackrf import HackRF
FS = 20e6; B = 256; O = []; m = Mon(); m.reset(); m.cmd("ch", 11)           # ESP8266 idle in receive, as in the experiments
with HackRF(fs=FS, bw=15000000) as h:
    for seg in range(8):
        x = h.rx(2462e6, int(FS * .5), lna=24, vga=20); x = x - x.mean(); n = len(x) // B * B; S = abs(np.fft.fftshift(np.fft.fft(x[:n].reshape(-1, B) * np.hanning(B), axis=1), 1)).astype(np.float32) ** 2
        S[:, B // 2 - 1:B // 2 + 2] = 0; f = (np.arange(B) - B / 2) * FS / B; use = abs(f) < 8e6; S = S[:, use]; g = f[use]; nf = np.median(S, 0); p = (S / np.maximum(nf, 1e-9)).max(1); hot = p > 60
        k = np.flatnonzero(hot); ev = np.split(k, np.flatnonzero(np.diff(k) > 3) + 1) if len(k) else []
        for e in ev:
            d = (e[-1] - e[0] + 1) * B / FS * 1e6
            if d < 60: continue
            q = S[e[0]:e[-1] + 1].mean(0) - nf; q = np.maximum(q, 0); w = q > q.max() / 100; O.append(dict(seg=seg, t_ms=round(e[0] * B / FS * 1e3, 2), us=round(d), mhz=round(2462 + float((g * q).sum() / q.sum()) / 1e6, 2), width_mhz=round(float(w.sum()) * FS / B / 1e6, 2), db=round(float(10 * np.log10(q.max() / np.median(nf))), 1)))
        del x, S
m.reset(); json.dump(O, open("../captures/exp66.json", "w")); print(len(O), "bursts in 4 s")
nb = [o for o in O if o["width_mhz"] < 4]; print("narrow", len(nb), "wide", len(O) - len(nb)); print("lengths us (narrow, rounded to 20):", collections.Counter(round(o["us"] / 20) * 20 for o in nb).most_common(12)); print("frequencies MHz (narrow):", sorted(collections.Counter(round(o["mhz"]) for o in nb).items()))
for o in sorted(O, key=lambda o: -o["db"])[:14]: print(o)
print("in time:"); [print(o) for o in O[:16]]
