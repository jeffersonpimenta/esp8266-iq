"""The chip as a network analyser of itself: one burst steps the tone through 32 offsets, the receiver measures level and phase of each.
Baseband response at a fixed channel, repeatability, control with the transmitter silent, and the RF response from overlapping channels. No HackRF."""
import json, time
from loopback import *
SEG, K, SKIP, TICK = 224, 32, 40, 78125
c = np.arange(-115, 116); c = c[abs((c * TICK + 1e6) % 2e6 - 1e6) > 2e5]          # not near DC, the image or an alias of them
F = c[np.linspace(0, len(c) - 1, K).round().astype(int)]
W = np.repeat(F, SEG)
def words(att): return (1 << 18 | (-att & 0xff) << 10 | (W & 0x3ff)).astype(np.uint32)
PH = np.cumsum(W * TICK / FS)                                                     # cycles; continuous over the burst
def measure(m, w):
    """complex response at each offset, relative to a common unknown phase; and the residual of the fit in dB"""
    x = duplex(m, w); h = np.empty(K, complex); r = np.empty(K)
    for i in range(K):
        s = slice(i * SEG + SKIP, (i + 1) * SEG - 4); y = x[s]; b = np.exp(2j * np.pi * PH[s]); A = np.c_[b, np.ones(len(b))]
        q, *_ = np.linalg.lstsq(A, y, rcond=None); h[i] = q[0]; r[i] = np.mean(abs(y - A @ q) ** 2) ** .5
    return h, r
db = lambda v: 20 * np.log10(abs(v) + 1e-9)
def align(H):
    """remove one phase per burst"""
    ref = H[0]; return np.array([h * np.exp(-1j * np.angle(np.vdot(ref, h))) for h in H])
if __name__ == "__main__":
    m = Mon(); O = dict(offsets_hz=(F * TICK).tolist(), runs=[]); t0 = time.time()
    for ch in (11, 1, 4, 7, 10, 13, 11):
        dc = ready(m, 0x40, ch)
        for att, n in ((40, 8), (60, 3), (None, 3)):
            w = words(att) if att is not None else np.zeros(SEG * K, np.uint32)
            R = [measure(m, w) for _ in range(n)]; H = np.array([r[0] for r in R]); r = np.median([r[1] for r in R], 0); G = align(H); mean = G.mean(0)
            O["runs"].append(dict(ch=ch, att=att, dc=str(dc), re=G.real.round(3).tolist(), im=G.imag.round(3).tolist(), resid=r.round(2).tolist()))
            print(f"{time.time()-t0:5.1f}s ch{ch} att {att} level dB", db(mean)[::3].round(1), "resid", db(np.median(r)).round(1), "repeat: amp %.2f dB phase %.2f deg" % (np.median(db(G).std(0)), np.degrees(np.median(np.angle(G / mean).std(0)))), flush=True)
    m.reset(); json.dump(O, open("../captures/exp113.json", "w"))
