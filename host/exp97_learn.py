"""The transmitter corrects itself through the loopback: send, receive, compare with the wanted waveform, change what is sent. First the delay of the
amplitude against the phase, then a short linear filter (which works for any data), then iterative learning (for this one waveform only)."""
import json
from exp94_loop_qam import *
from loopback import *
m = Mon(); O = []; ready(m, 0x40); n = np.arange(P); car = np.exp(-2j * np.pi * base * 78125 * n / FS)
def words(x, dly=0):
    w = polar_words(x, base, delay=0, seam=False); at = (w >> 10) & 0xff; w = (w & ~np.uint32(0xff << 10)) | (np.roll(at, dly) << 10); return np.r_[w, w].astype(np.uint32)
def rx(w, k_=2): return np.mean([(y := duplex(m, w))[P:2 * P] - 0 for _ in range(k_)], 0) * car
def align(y, x, band):
    """delay and gain of y against x; returns y aligned, only inside the band"""
    Y = np.fft.fft(y) * band; X = np.fft.fft(x) * band; b = max(((abs(np.vdot(X, Y * np.exp(2j * np.pi * k * d / P))), d) for d in np.arange(1, 4, .0625))); Y = Y * np.exp(2j * np.pi * k * b[1] / P); return Y / (np.vdot(X, Y) / np.vdot(X, X)), X
def test(tag, M, ns, w, s): R = [demod(duplex(m, w), s) for _ in range(3)]; r = dict(step=tag, M=M * M, kbd=FS * ns / P / 1e3, evm=[round(q[0], 4) for q in R], err=sum(q[1] for q in R), n=3 * ns); O.append(r); print(r, flush=True)
for M, ns in ((8, 448), (8, 896)):
    band = abs(k) <= ns * .75; s = syms(M, ns); x = wave(s); s2 = syms(M, ns, 11); x2 = wave(s2); best = None
    for d in (-1, 0, 1): test(f"amplitude delay {d}", M, ns, words(x, d), s); e = np.median(O[-1]["evm"]); best = min(best or (9, 0), (e, d))
    d = best[1]; Y, X = align(rx(words(x, d), 4), x, band); Q = 9; kk = np.arange(-(Q // 2), Q // 2 + 1); A = np.array([X * np.exp(-2j * np.pi * k * t / P) for t in kk]).T; c = np.linalg.lstsq(A[band], Y[band], rcond=None)[0]; H = np.exp(-2j * np.pi * np.outer(k, kk) / P) @ c
    f = lambda v: np.fft.ifft(np.where(band, np.fft.fft(v) / H, 0))
    test("linear filter, same data", M, ns, words(f(x), d), s); test("linear filter, new data", M, ns, words(f(x2), d), s2); u = f(x)
    for it in range(8):
        Y, X = align(rx(words(u, d), 3), x, band); u = u + .6 * np.fft.ifft((X - Y) / H * band)
        if it in (1, 3, 7): test(f"learning, pass {it + 1}", M, ns, words(u, d), s)
m.reset(); json.dump(O, open("../captures/exp97.json", "w"))
