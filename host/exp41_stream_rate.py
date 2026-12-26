"""How fast can the correlator stream go at 921600 baud? Late and unfinished counts, SNR and largest phase step of a carrier."""
import json
from rfmon import *
from hackrf import HackRF
m = Mon(); m.reset(); m.cmd("ch", 6); O = []
with HackRF() as h:
    h.tx(2438.25e6 - 50e3, 35); time.sleep(.2); m.hold_gain()
    for fs in (5000, 10000, 16000, 20000, 22000, 23000, 25000):
        for sh in (10 if fs >= 16000 else 12,):
            x, (late, unf) = m.stream(1.25e6, fs, 3, sh); S = 20 * np.log10(abs(np.fft.fft(x * np.blackman(len(x)))) + 1e-9); d = np.degrees(abs(np.angle(x[1:] * np.conj(x[:-1]) * np.exp(-1j * np.angle(np.vdot(x[:-1], x[1:]))))))
            O.append(dict(fs=fs, n=len(x), late=late, unfinished=unf, level=float(abs(x).mean()), snr_bin=float(S.max() - np.median(S)), jumps=int((d > 20).sum()))); print(O[-1], flush=True)
json.dump(O, open("../captures/exp41.json", "w")); m.reset()
