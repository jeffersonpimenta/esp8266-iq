"""Narrowband stream with live accumulator reads: phase jumps, late reads, amplitude of the sample after each estimator restart."""
import json
from rfmon import *
from hackrf import HackRF
m = Mon(); O = []
with HackRF() as h:
    for baud, cyc, sec in ((921600, 8000, 6), (1500000, 4354, 20)):
        m.reset(); m.cmd("ch", 6); h.stop(); h.tx(2438.25e6 - 50e3, 34); time.sleep(.2); m.hold_gain()
        if baud != 921600: m.baud(baud)
        fs = 160e6 / cyc; x, r = m.stream(1.25e6, fs, sec, 10 if cyc > 5000 else 9); d = np.degrees(abs(np.angle(x[1:] * np.conj(x[:-1]) * np.exp(-1j * np.angle(np.vdot(x[:-1], x[1:]))))))
        k = 128000 // cyc; a = abs(x); L = len(a) // k * k; q = np.median(a[:L].reshape(-1, k), 0); q = q / np.median(q); S = 20 * np.log10(abs(np.fft.fft(x[:65536] * np.blackman(65536))) + 1e-9)
        j = np.flatnonzero(d > 20); O.append(dict(baud=baud, fs=fs, n=len(x), late=r[0], jumps=len(j), jump_groups=int((np.diff(j) > 50).sum() + 1) if len(j) else 0, level=float(a.mean()), restart_sample=float(q[0]), others=[float(q[1:].min()), float(q[1:].max())], snr_bin=float(S.max() - np.median(S)))); print(O[-1], flush=True)
m.reset(); json.dump(O, open("../captures/exp56.json", "w"))
