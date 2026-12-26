"""QAM sent and received by the same chip at the same time. No HackRF, no frequency or phase tracking; one gain and one delay are fitted."""
import json
from loopback import *
from exp11_qam import rrc_fft
P = 3584; k = np.fft.fftfreq(P, 1 / P).astype(int); base = 16
def syms(M, ns, seed=5): r = np.random.default_rng(seed); L = np.arange(1 - M, M, 2); s = r.choice(L, ns) + 1j * r.choice(L, ns); return s / np.sqrt(np.mean(abs(s) ** 2))
def wave(s): u = np.zeros(P, complex); u[::P // len(s)] = s; return np.fft.ifft(np.fft.fft(u) * rrc_fft(P, FS, FS * len(s) / P))
def demod(x, s):
    ns = len(s); Y = np.fft.fft(x[P:2 * P] * np.exp(-2j * np.pi * base * 78125 * np.arange(P) / FS)) * rrc_fft(P, FS, FS * ns / P); best = (1e9,)
    for d in np.arange(-4, 6, .125):
        Z = np.zeros(ns, complex); np.add.at(Z, k % ns, Y * np.exp(2j * np.pi * k * d / P)); r = np.fft.ifft(Z); r = r / (np.vdot(s, r) / np.vdot(s, s)); e = float(np.sqrt(np.mean(abs(r - s) ** 2)))
        if e < best[0]: best = (e, float(d), r)
    A = np.unique(np.round(s, 6)); return best[0], int(np.sum(A[abs(best[2][:, None] - A).argmin(1)] != np.round(s, 6))), best[1], best[2]
if __name__ == "__main__":
    m = Mon(); O = []
    for g in (0x20, 0x40):
        dc = ready(m, g)
        for M, ns in ((2, 224), (4, 224), (8, 224), (4, 448), (8, 448), (4, 896)):
            s = syms(M, ns); w = polar_words(wave(s), base, delay=0, seam=False); w = np.r_[w, w]; R = [demod(duplex(m, w), s) for _ in range(4)]; bad = demod(duplex(m, w), syms(M, ns, 77))[0]; off = demod(duplex(m, np.zeros(2 * P, np.uint32)), s)[0]
            O.append(dict(gain=hex(g), M=M * M, kbd=FS * ns / P / 1e3, evm=[round(r[0], 4) for r in R], err=sum(r[1] for r in R), n=4 * ns, delay=[r[2] for r in R], wrong=round(bad, 2), tone_off=round(off, 2), r=[[round(float(v.real), 3), round(float(v.imag), 3)] for v in R[0][3]])); print({a: b for a, b in O[-1].items() if a != "r"}, flush=True)
    m.reset(); json.dump(O, open("../captures/exp94.json", "w"))
