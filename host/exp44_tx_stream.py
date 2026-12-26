"""Continuous 4-FSK at 20 kBd: the PC feeds the ESP8266 while it transmits; the HackRF records everything."""
import json, sys, threading
from tx import *
CYC, FS, FC, W, SEC = 8000, 2e6, 2439.0e6, 32, 4; SP = int(CYC / 160e6 * FS); L = np.array([-3, -1, 1, 3])
def demod(x, ref):
    t = np.arange(len(x)); y = x * np.exp(-2j * np.pi * (2437e6 + W * 78125 - 50e3 - FC) / FS * t); y = np.convolve(y, np.hanning(9) / np.hanning(9).sum(), "same")
    p = np.convolve(abs(x) ** 2, np.ones(500) / 500, "same"); on = np.flatnonzero(p > .25 * np.percentile(p, 60)); f = np.r_[0, np.angle(y[1:] * np.conj(y[:-1]))] * FS / 2 / np.pi / 78125
    c = np.r_[0, np.cumsum(f)]; H = 30; av = lambda q: (c[q + H] - c[q - H]) / (2 * H)                                  # mean over the middle of each symbol
    B = 200; best = (-1,)
    for o in range(max(H, on[0] - 3 * SP), on[0] + 40 * SP, 5): best = max(best, (np.corrcoef(av(o + SP * np.arange(B)), ref[:B])[0, 1], o))
    o = best[1]; out = []; pos = []
    for k in range(0, len(ref) - B + 1, B):                                                                                  # follow the clock without using the data
        q = o + SP * np.arange(B); 
        if q[-1] + H + 6 >= len(c): break
        cost = lambda d: np.mean((v := av(q + d)) * 0 + np.min(abs(v[:, None] - np.median(v - L[abs(v[:, None] - L).argmin(1)]) - L), 1) ** 2); d = min(range(-6, 7), key=lambda d: (round(cost(d), 5), abs(d))); o += d
        v = av(q + d); out.append(v); pos.append(int(o)); o += SP * B
    v = np.concatenate(out); return v, L[abs(v[:, None] - np.median(v - L[abs(v[:, None] - L).argmin(1)]) - L).argmin(1)], best, pos
if __name__ == "__main__":
    from hackrf import HackRF
    m = Mon(); print(m.ping()); m.reset(); m.cmd("ch", 6); s = np.random.default_rng(4).choice(L, int(SEC * 160e6 / CYC)); res = []
    def feed():
        time.sleep(.15)
        try: res.append(m.tx_stream(1 << 18 | (-48 & 0xff) << 10 | W, s, CYC))
        except Exception as e: res.append(repr(e))
    with HackRF(fs=FS, bw=1750000) as h:
        with Tone(m, W, 48, 0): m.wr(T1, 0); th = threading.Thread(target=feed); th.start(); x = h.rx(FC, int((SEC + .6) * FS), lna=16, vga=20).astype(np.complex64); th.join()
    print("underruns", res, "samples", len(x), "max", abs(x).max(), flush=True); np.save("../captures/exp44.npy", x[:int(.5 * FS)])
    v, d, b, pos = demod(x, s); n = len(d); e = int((d != s[:n]).sum()); O = dict(underruns=res, sent=len(s), checked=n, errors=e, first_error=int(np.argmax(d != s[:n])) if e else None, start_corr=float(b[0]), wrong=float((d != np.roll(s, 777)[:n]).mean()), spread=float((v - d).std()), slip=[p - pos[0] - i * SP * 200 for i, p in enumerate(pos)][::40]); print(O); json.dump(O, open("../captures/exp44.json", "w"))
