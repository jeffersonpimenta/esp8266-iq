"""The reverse of exp33: the HackRF sends QAM, the ESP8266 receives raw IQ bursts, demodulated here. No equaliser, no phase tracking."""
import json
from rfmon import *
from hackrf import HackRF
from exp11_qam import rrc_fft
T = 252e-6; HS, NH = 8e6, 2016; FE, P = 160e6 / 28, 1440; OFF = 302 / T     # one period; HackRF and ESP8266 samples in it; digital offset
def syms(M, ns, seed=5): r = np.random.default_rng(seed); L = np.arange(1 - M, M, 2); s = r.choice(L, ns) + 1j * r.choice(L, ns); return s / np.sqrt(np.mean(abs(s) ** 2))
def spectrum(s, n, fs): k = np.fft.fftfreq(n, 1 / n).astype(int); S = np.fft.fft(s); return S[k % len(s)] * rrc_fft(n, fs, len(s) / T), k
def wave(s):
    X, _ = spectrum(s, NH, HS); w = np.fft.ifft(X) * np.exp(-2j * np.pi * OFF * np.arange(NH) / HS); return .9 * w / max(abs(w.real).max(), abs(w.imag).max())
def fix(x): x = x - x.mean(); return x - np.mean(x ** 2) / (2 * np.mean(abs(x) ** 2)) * np.conj(x)          # blind I/Q correction
def demod(x, s, f0):
    """all whole periods in x; frequency, delay and gain fitted per period"""
    ns = len(s); R, k = spectrum(s, P, FE); H = rrc_fft(P, FE, ns / T); t = np.arange(P) / FE; A = np.unique(np.round(s, 6)); e2 = []; err = 0; pts = []
    for a in range(0, len(x) - P + 1, P):
        g = x[a:a + P]; c = max(((abs(C).max(), df, abs(C).argmax()) for df in np.arange(20e3, 80e3, 500.) for C in [np.fft.ifft(np.fft.fft(g * np.exp(-2j * np.pi * (f0 + df) * t)) * np.conj(R))]))
        def rec(df, d): Z = np.zeros(ns, complex); np.add.at(Z, k % ns, np.fft.fft(g * np.exp(-2j * np.pi * (f0 + df) * t)) * H * np.exp(2j * np.pi * k * d / P)); r = np.fft.ifft(Z); return r / (np.vdot(s, r) / np.vdot(s, s))
        _, df, d = min((np.mean(abs(rec(c[1] + u, c[2] + v) - s) ** 2), c[1] + u, c[2] + v) for u in np.arange(-600, 601, 100.) for v in np.arange(-.75, .76, .125))
        r = rec(df, d); e2.append(np.mean(abs(r - s) ** 2)); err += int(np.sum(A[abs(r[:, None] - A).argmin(1)] != np.round(s, 6))); pts += list(r)
    return float(np.sqrt(np.mean(e2))), err, len(pts), df, pts
if __name__ == "__main__":
    m = Mon(); m.reset(); m.cmd("ch", 6); O = []
    with HackRF(fs=HS, bw=7000000) as h:
        for M, ns, v in ((2, 252, 40), (4, 252, 40), (4, 504, 40), (8, 252, 40), (8, 504, 40), (4, 252, 25), (4, 252, 10)):
            s = syms(M, ns); h.tx(2437e6 + 2 * OFF, v, wave(s)); time.sleep(.15); m.hold_gain(); d, _ = m.cap(ADC, 7168); x = iq(d); b, _ = m.burst(); m.hold_gain(False); h.stop()
            for tag, y in (("10 bit", x), ("10 bit + IQ fix", fix(x)), ("7 bit + IQ fix", fix(b))):
                e, n, N, df, p = demod(y, s, OFF); w = demod(y[:P], syms(M, ns, 77), OFF)[0]; O.append(dict(M=M * M, kbd=ns / T / 1e3, vga=v, tag=tag, evm=e, err=n, n=N, wrong=w, r=[[round(float(q.real), 3), round(float(q.imag), 3)] for q in p] if tag == "10 bit + IQ fix" else None))
                print(f"{M*M:2}-QAM {ns/T/1e3:.0f} kBd VGA {v} {tag:16} EVM {100*e:.1f} %, errors {n}/{N}, wrong sequence {100*w:.0f} %, df {df:.0f}, rms {abs(y).std() if 0 else np.sqrt(np.mean(abs(y)**2)):.0f}", flush=True)
    json.dump(O, open("../captures/exp35.json", "w"))
