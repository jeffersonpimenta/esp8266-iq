"""QPSK and 16-QAM with the unpaced loop (12 cycles per word), 333 kBd to 1.67 MBd. No equaliser."""
import json, threading, sys
import exp10_polar as P10
from exp10_polar import *
from exp11_qam import rrc_fft, track, LUT_A, LUT_DB
P10.N = 6; NW, FW = 7040, 160e6 / 12; P = 4224                       # words and HackRF samples per pass
def syms(kind, ns, seed=3):
    r = np.random.default_rng(seed); L = np.arange(1 - (M := dict(qpsk=2, qam16=4, qam64=8)[kind]), M, 2); s = r.choice(L, ns) + 1j * r.choice(L, ns); return s / np.sqrt(np.mean(abs(s) ** 2))
def wave(s):
    u = np.zeros(NW, complex); u[::NW // len(s)] = s; return np.fft.ifft(np.fft.fft(u) * rrc_fft(NW, FW, FW * len(s) / NW))
def polar(x, top=-3.0, delay=0):
    db = 20 * np.log10(abs(x) / abs(x).max() + 1e-6) + top; att = np.round(np.interp(db, LUT_DB[::-1], LUT_A[::-1])).astype(int)
    return phase_words(np.unwrap(np.angle(x)) / 2 / np.pi, att=np.roll(att, delay))
def demod(x, s):
    ns = len(s); X = np.fft.fft(wave(s)); k = np.fft.fftfreq(P, 1 / P).astype(int); R = X[k % NW] * (abs(k) < ns); t = np.arange(P) / FS; f0 = 2437e6 - FC + 2.5e6
    dfs = np.arange(-70e3, -35e3, 200.); lag = lambda seg: max(((abs(C).max(), df, abs(C).argmax()) for df in dfs for C in [np.fft.ifft(np.fft.fft(seg * np.exp(-2j * np.pi * (f0 + df) * t)) * np.conj(R))]))
    i0 = 8000 + lag(x[8000:8000 + P])[2] ; seg = x[i0:i0 + P]; _, df0, i = lag(seg); i = (i + P // 2) % P - P // 2   # slice aligned with one pass of the buffer
    H = rrc_fft(P, FS, FW * ns / NW)
    def rec(df, d):
        Y = np.fft.fft(seg * np.exp(-2j * np.pi * (f0 + df) * t)) * H * np.exp(2j * np.pi * k * d / P); Z = np.zeros(ns, complex); np.add.at(Z, k % ns, Y); r = np.fft.ifft(Z); return r / (np.vdot(s, r) / np.vdot(s, s))
    ev = lambda r: float(np.sqrt(np.mean(abs(r - s) ** 2)))
    e, df, d = min((ev(rec(df0 + a, i + b)), df0 + a, i + b) for a in np.arange(-300, 301, 50.) for b in np.arange(-2, 2.1, .25))
    r = rec(df, d); q = track(r, s); A = np.unique(np.round(s, 6)); return dict(raw=e, evm=ev(q), err=int(np.sum(A[abs(q[:, None] - A).argmin(1)] != np.round(s, 6))), n=ns, df=df, r=q)
def shoot(m, h, w):
    with Tone(m, 32, 0, 0):
        m.s.timeout = 6; t = threading.Thread(target=lambda: m.play_free(T1, w, 1100)); t.start(); time.sleep(.4); x = h.rx(FC, 40000, lna=16, vga=20); t.join()
    return x
if __name__ == "__main__":
    from hackrf import HackRF
    m = Mon(); m.reset(); m.cmd("ch", 6); O = []
    with HackRF(fs=FS, bw=7000000) as h:
        for kind, ns, top, dl in [(k, n, -3., 0) for n in (176, 352, 704, 880) for k in ("qpsk", "qam16")] + [("qam16", 704, -8., 0)] + [("qam16", 880, -3., d) for d in (-3, -1, 1, 3)]:
            s = syms(kind, ns); x = shoot(m, h, polar(wave(s), top, dl)); q = demod(x, s); w = demod(x, syms(kind, ns, 99)); q["wrong"] = w["evm"]; q["r"] = [[round(float(v.real), 4), round(float(v.imag), 4)] for v in q["r"]]; O.append(dict(kind=kind, top=top, delay=dl, kbd=FW * ns / NW / 1e3, **q))
            print(f"{kind:6} {FW*ns/NW/1e3:6.0f} kBd top {top} delay {dl:2}: EVM {100*q['evm']:.1f} % (untracked {100*q['raw']:.1f}), errors {q['err']}/{ns}, wrong sequence {100*w['evm']:.0f} %, df {q['df']:.0f}", flush=True)
    json.dump(O, open("../captures/exp33.json", "w"))
