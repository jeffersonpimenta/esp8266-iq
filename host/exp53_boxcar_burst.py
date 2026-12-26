"""Bursts from the live accumulator a (0x60000580, tone generator at 0 Hz): differences are averages over the time between two reads.
Compared with raw samples of 0x60009830 for a carrier inside and outside the Nyquist range. One component only, so spectra are two-sided."""
import json
from exp52_live_acc import CTRL, shot
from rfmon import *
from hackrf import HackRF
m = Mon(); m.reset(); m.cmd("ch", 6); O = []; m.wr(0x600005b8, 1 << 18); N = 3600; W = np.blackman(N)
def pk(x, f, fs):
    S = 20 * np.log10(abs(np.fft.rfft((x - x.mean()) * W)) / W.sum() * 2 + 1e-9); g = np.fft.rfftfreq(N, 1 / fs); a = abs((f + fs / 2) % fs - fs / 2); return float(S[abs(g - a) < 1.5e4].max()), float(np.median(S)), a
with HackRF() as h:
    h.tx(2438e6, 34); time.sleep(.2); m.hold_gain()
    for f in (.3e6, 1e6, 2e6, 2.7e6, 3.3e6, 4.7e6, 5.4e6, 6.3e6, 6.8e6, 7.6e6, 8.5e6):
        h.freq(2437e6 + f - 50e3); time.sleep(.03); r = []
        for _ in range(5): x = shot(m, 0x60000580, 32767 << 2 | 3, N + 1); fs = shot.fs; d, f2 = m.cap(ADC, N); r.append(pk(np.diff(x.astype(np.int64)).astype(float), f, fs) + pk(iq(d).real, f, f2))
        a, na, aa, b, nb, ab = np.median(r, 0); O.append(dict(f=f, fs=fs, acc=a, acc_floor=na, raw=b, raw_floor=nb, theory=float(20 * np.log10(abs(np.sinc(f / fs))))))
        r0 = O[0]; print(f"{f/1e6:.1f} MHz fs {fs/1e6:.3f}: acc {a-r0['acc']:6.1f} dB at {aa/1e6:.2f} MHz (theory {O[-1]['theory']:.1f}), peak-floor {a-na:.0f} | raw {b-r0['raw']:6.1f} dB at {ab/1e6:.2f} MHz, peak-floor {b-nb:.0f}", flush=True)
m.wr(CTRL, 0x1000); m.reset(); json.dump(O, open("../captures/exp53.json", "w"))
