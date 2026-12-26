"""Unpaced transmit loop: period, and correlation of a phase modulated signal with the ideal, for several bandwidths."""
import json, threading
import exp10_polar as P
from exp10_polar import *
from hackrf import HackRF
m = Mon(); print(m.ping()); m.reset(); m.cmd("ch", 6); R = {}
def corr(x, phi, cyc):
    ts = np.arange(int(len(phi) * cyc / 160e6 * FS)) / FS; ref = np.exp(2j * np.pi * (np.interp(ts, (np.arange(len(phi)) + 1) * cyc / 160e6, phi) + 2.5e6 * ts)); y = x[8000:8000 + 2 * len(ref) + 200]; L = 1 << 15; Y = np.fft.fft(y, L); b = 0
    e = np.sqrt(np.convolve(abs(y) ** 2, np.ones(len(ref)), "valid"))
    for df in np.arange(-60e3, -40e3, 250.):
        r = ref * np.exp(2j * np.pi * (2437e6 - FC + df) * ts); b = max(b, (abs(np.fft.ifft(Y * np.conj(np.fft.fft(r, L)))[:len(e)]) / e / np.sqrt(len(r))).max())
    return float(b)
def sig(n, fs, bw):
    X = np.fft.fft(np.random.default_rng(1).normal(size=n)); X[abs(np.fft.fftfreq(n, 1 / fs)) > bw] = 0; p = np.fft.ifft(X).real; return (p - p.mean()) / p.std() * .25
with HackRF(fs=FS, bw=7000000) as h:
    with Tone(m, 32, 0, 0): cyc = m.play_free(T1, word(np.full(4096, 32)), 2); print("cycles per word", cyc, f"= {160/cyc:.2f} MSa/s", flush=True)
    for name, c in (("paced 32", 32), ("free", cyc), ("wrong seq", cyc)):
        for bw in (200e3, 500e3, 1e6):
            P.N = c / 2; n = 7168; fs = 160e6 / c; p = sig(n, fs, bw)
            with Tone(m, 32, 0, 0):
                m.s.timeout = 6; late = []; w = phase_words(p)
                go = (lambda: late.append(m.play(T1, w, 32, 900))) if name == "paced 32" else (lambda: late.append(m.play_free(T1, w, 1300)))
                t = threading.Thread(target=go); t.start(); time.sleep(.45); x = h.rx(FC, 40000, lna=16, vga=16); t.join()
            q = corr(x, p[::-1] if name == "wrong seq" else p, c); R[f"{name} {bw:.0f}"] = (late[0], q); print(f"{name:10} bandwidth {bw/1e3:.0f} kHz: returned {late[0]}, correlation {q:.3f}", flush=True)
json.dump(R, open("../captures/exp32.json", "w"))
