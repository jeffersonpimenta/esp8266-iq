"""One full-duplex burst (constant 40 cycles per word) heard by the chip itself and by the HackRF. 16-QAM, 1 MBd, delay of the amplitude varied. Of four bursts per point the one with the best SNR on the air counts."""
import json, threading
from exp99_air import *
import loopback as LB
NW, ns = CASES[40]; m = Mon(); O = []
def own(x, s, wv):
    k = np.fft.fftfreq(NW, 1 / NW).astype(int); Y = np.fft.fft(x[NW:2 * NW] * np.exp(-2j * np.pi * 2.5e6 * np.arange(NW) / 4e6)) * rrc_fft(NW, 4e6, ns / T); b = 9e9
    for d in np.arange(-4, 6, .125): Z = np.zeros(ns, complex); np.add.at(Z, k % ns, Y * np.exp(2j * np.pi * k * d / NW)); r = np.fft.ifft(Z); r = r / (np.vdot(s, r) / np.vdot(s, s)); b = min(b, float(np.sqrt(np.mean(abs(r - s) ** 2))))
    return b
LB.ready(m, 0x0f, 6)
with HackRF(fs=HF, bw=7000000) as h:
    for seed in (1, 2):
        for d in (0, 100, 150, 200, 250, 300):
            w, s, x, fw = build(40, NW, ns, seed, d, False); z = np.zeros(400, np.uint32); C = []
            for _ in range(4):
                n = m.load(np.r_[z, w, w, w, z]); got = {}
                t = threading.Thread(target=lambda: got.setdefault("x", (time.sleep(.03), LB.fire(m, n))[1])); t.start(); y = h.rx(FC, 1200000, lna=24, vga=40); t.join()
                v = y - y.mean(); e = np.convolve(abs(v) ** 2, np.ones(400) / 400, "same")[::100]; on = np.flatnonzero(e > .2 * np.percentile(e, 99.9)); on = on[abs(on - np.median(on)) < 80 * 1.2]; a = int(on[0]) * 100; L = float(on[-1] - on[0]) * 100 / HF
                q = demod(y[max(a - 5000, 0):][:19000], s, x, T); C.append(dict(seed=seed, delay_ns=d, air=round(q[0], 4), own=round(own(got["x"][400:], s, x), 4), burst_ms=round(L * 1e3, 2), snr_db=round(float(10 * np.log10(e.max() / np.median(e))), 1)))
            O.append(dict(max(C, key=lambda c: c["snr_db"]), all=[(c["snr_db"], c["air"], c["own"]) for c in C])); print({k: v for k, v in O[-1].items() if k != "all"}, flush=True)
m.reset(); json.dump(O, open("../captures/exp100.json", "w"))
