"""Phase and amplitude noise of a plain carrier at the HackRF, over windows of one pass (528 us): untouched tone, and the same tone rewritten by the fast player.
The noise with the ESP8266 silent is subtracted. Also at a lower power, to see whether the error follows the level."""
import json, threading
from tx import *
from hackrf import HackRF
FS, FC = 8e6, 2438.2e6; P = 4224; t = np.arange(P) / FS; m = Mon(); m.reset(); m.cmd("ch", 6); O = []; g_ = np.fft.fftfreq(P, 1 / FS); HB = 1.0e6
def an(y, off, f0=1.25e6):
    y = y[8000:] - y[8000:].mean(); F = np.fft.fft(y); fr = np.fft.fftfreq(len(y), 1 / FS); f = fr[np.where(abs(fr - f0) < 9e4, abs(F), 0).argmax()]; A = []; B = []; spec = 0
    fl = lambda v: np.fft.ifft(np.fft.fft(v) * (abs(g_) < HB))
    for i in range(0, len(y) - P, P):
        z = fl(y[i:i + P] * np.exp(-2j * np.pi * f * t))[60:-60]; p = np.unwrap(np.angle(z)); q = p - np.polyval(np.polyfit(np.arange(len(p)), p, 1), np.arange(len(p))); A.append(np.mean(q ** 2)); r = abs(z) / abs(z).mean() - 1; B.append(np.mean(r ** 2)); spec = spec + abs(np.fft.fft(q * np.hanning(len(q)))) ** 2
    lv = np.sqrt(np.mean(abs(y) ** 2)); n = np.mean([np.mean(abs(fl((off[i:i + P] - off.mean()) * np.exp(-2j * np.pi * f * t))) ** 2) for i in range(8000, len(off) - P, P)]) / lv ** 2 / 2
    s = spec[:len(spec) // 2]; k = np.fft.fftfreq(len(spec), 1 / FS)[:len(s)]; sh = lambda a, b: round(float(100 * s[(k >= a) & (k < b)].sum() / s.sum()))
    return dict(phase_pct=round(100 * float(np.sqrt(max(np.median(A) - n, 0))), 1), ampl_pct=round(100 * float(np.sqrt(max(np.median(B) - n, 0))), 1), receiver_noise_pct=round(100 * float(np.sqrt(n)), 1), level=round(float(lv), 3), phase_share_pct={"<10k": sh(0, 1e4), "10-50k": sh(1e4, 5e4), "50-200k": sh(5e4, 2e5), "200k-1M": sh(2e5, 1e6)})
with HackRF(fs=FS, bw=7000000) as h:
    for g in ((16, 40), (32, 30)):
        off = h.rx(FC, 60000, lna=g[0], vga=g[1])
        for tag, att in (("tone", 0), ("rewritten", 0), ("tone", 60)):
            with Tone(m, 32, 0, 0):
                w = 1 << 18 | (-att & 0xff) << 10 | 32; m.wr(T1, w)
                if tag == "tone": time.sleep(.05); y = h.rx(FC, 60000, lna=g[0], vga=g[1])
                else:
                    m.s.timeout = 6; go = threading.Event(); th = threading.Thread(target=lambda: (m.load(np.full(7040, w, np.uint32)), go.set(), m.cmd("u", hex(T1), 7040, 600))); th.start(); go.wait(5); time.sleep(.05); y = h.rx(FC, 60000, lna=g[0], vga=g[1]); th.join()
            O.append(dict(gain=g, case=tag, att=att, **an(y, off))); print(O[-1], flush=True)
m.reset(); json.dump(O, open("../captures/exp105.json", "w"))
