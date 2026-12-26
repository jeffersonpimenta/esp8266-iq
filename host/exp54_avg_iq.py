"""Averaged complex bursts: phase of the stopped tone generator, delay between I and Q, response and image over the band."""
import json
from exp52_live_acc import shot, CTRL
from rfmon import *
from hackrf import HackRF
m = Mon(); m.reset(); m.cmd("ch", 6); T1 = 0x600005b8; O = {"phase": [], "tau": {}, "band": []}
def lv(x, fs, f): S = 20 * np.log10(abs(np.fft.fft((x - x.mean()) * np.blackman(len(x)))) / len(x) / .42 + 1e-9); g = np.fft.fftfreq(len(x), 1 / fs); at = lambda t: float(S[abs((g - t + fs / 2) % fs - fs / 2) < 1.5e4].max()); return at(f), at(-f), float(np.median(S))
with HackRF() as h:
    h.tx(2438e6 - 50e3, 34); time.sleep(.2); m.hold_gain()
    for how in ("stop, start",) * 4 + ("16 -> 0",) * 4:
        m.wr(T1, 1 << 18 | 16); time.sleep(.003)
        if how[0] == "s": m.wr(T1, 0)
        m.wr(T1, 1 << 18); r = [np.diff(shot(m, a, 32767 << 2 | 3, 2000).astype(np.int64)).std() for a in (0x60000580, 0x60000584, 0x60000588, 0x6000058c)]
        O["phase"].append((how, [float(v) for v in r])); print(how, [round(float(v)) for v in r], "phase", round(float(np.degrees(np.arctan2(r[2], r[0])))), flush=True)
    for f in (-1.5e6, -.7e6, .7e6, 1.5e6):
        h.freq(2437e6 + f - 50e3); time.sleep(.03); K = [m.avg_burst(tau=0) for _ in range(3)]; best = []
        for x, fs in K:
            Q = np.fft.rfft(x.imag); g = np.fft.rfftfreq(len(x), 1 / fs); best.append(max((lambda y: (y[0] - y[1], t))(lv(x.real + 1j * np.fft.irfft(Q * np.exp(-2j * np.pi * g * t * 1e-9), len(x)), fs, f)) for t in np.arange(60, 140, 1.)))
        O["tau"][f] = best; print("tau ns at", f / 1e6, "MHz:", [(float(b[1]), round(b[0], 1)) for b in best], flush=True)
    for f in np.r_[np.arange(-1.9, 2, .4), 2.8, -2.8, 3.6, 4.3, 5.2, -5.2, 7.7, 8.5] * 1e6:
        h.freq(2437e6 + f - 50e3); time.sleep(.03); r = np.median([lv(*m.avg_burst(), f) for _ in range(3)], 0); O["band"].append((float(f), *map(float, r), float(20 * np.log10(abs(np.sinc(f / 4e6)))))); print(f"{f/1e6:5.1f} MHz level {r[0]:.1f} image {r[1]-r[0]:.1f} floor {r[2]-r[0]:.1f} sinc {O['band'][-1][4]:.1f}", flush=True)
m.reset(); json.dump(O, open("../captures/exp54.json", "w"))
