"""How fast can the CPU write the polar modulator? Late writes and correlation with the ideal phase signal."""
import json, threading
import exp10_polar as P
from exp10_polar import *
from hackrf import HackRF
m = Mon(); m.reset(); m.cmd("ch", 6); R = {}
def corr(x, phi, cyc):
    ts = np.arange(int(len(phi) * cyc / 160e6 * FS)) / FS; ref = np.exp(2j * np.pi * (np.interp(ts, (np.arange(len(phi)) + 1) * cyc / 160e6, phi) + 2.5e6 * ts)); y = x[8000:8000 + 2 * len(ref)]; L = 1 << 15; Y = np.fft.fft(y, L); b = 0
    e = np.sqrt(np.convolve(abs(y) ** 2, np.ones(len(ref)), "valid"))
    for df in np.arange(-60e3, -44e3, 250.):
        r = ref * np.exp(2j * np.pi * (2437e6 - FC + df) * ts); C = abs(np.fft.ifft(Y * np.conj(np.fft.fft(r, L)))[:len(e)]) / e / np.sqrt(len(r)); b = max(b, C.max())
    return float(b)
with HackRF(fs=FS, bw=7000000) as h:
    for cyc in (40, 32, 28, 26, 24, 22, 20, 16):
        P.N = cyc / 2; n = 4096; fs = 160e6 / cyc
        X = np.fft.fft(np.random.default_rng(1).normal(size=n)); X[abs(np.fft.fftfreq(n, 1 / fs)) > 200e3] = 0; p = np.fft.ifft(X).real; p = (p - p.mean()) / p.std() * .35
        with Tone(m, 32, 0, 0):
            reps = int(1.2 * fs / n); late = []; m.s.timeout = 6; t = threading.Thread(target=lambda: late.append(m.play(T1, phase_words(p), cyc, reps))); t.start(); time.sleep(.45); x = h.rx(FC, 30000, lna=16, vga=16); t.join()
        R[cyc] = dict(late=late[0], total=n * reps, corr=corr(x, p, cyc)); print(f"{cyc} cycles, {fs/1e6:.2f} MSa/s: late {late[0]/(n*reps):.2%}, correlation {R[cyc]['corr']:.3f}", flush=True)
json.dump(R, open("../captures/exp19.json", "w"))
