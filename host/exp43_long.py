"""Negative tuning, then a 40 s stream at 1.5 Mbaud."""
import json
from rfmon import *
from hackrf import HackRF
m = Mon(); m.reset(); m.cmd("ch", 6); O = {}
with HackRF() as h:
    h.tx(2437e6 - 2.5e6 - 50e3, 35); time.sleep(.2); m.hold_gain(); m.baud(1500000); FS = 160e6 / 4354
    for f in (-2.5e6, 2.5e6): x, r = m.stream(f, FS, .5); O[f"level {f}"] = float(abs(x).mean()); print(f, O[f"level {f}"], r, flush=True)
    t = time.time(); x, r = m.stream(-2.5e6, FS, 40); O["wall_s"] = time.time() - t
    d = np.degrees(abs(np.angle(x[1:] * np.conj(x[:-1]) * np.exp(-1j * np.angle(np.vdot(x[:-1], x[1:])))))); B = len(x) // 40; g = np.fft.fftfreq(B, 1 / FS)
    O.update(n=len(x), late=r[0], unfinished=r[1], jumps=int((d > 20).sum()), freq_per_s=[float(g[abs(np.fft.fft(x[i * B:(i + 1) * B])).argmax()]) for i in range(40)], level_per_s=[float(abs(x[i * B:(i + 1) * B]).mean()) for i in range(40)])
    h.stop(); O["off"] = float(abs(m.stream(-2.5e6, FS, .5)[0]).mean())
m.reset(); json.dump(O, open("../captures/exp43.json", "w")); print({k: v for k, v in O.items() if "per_s" not in k}); print("freq", O["freq_per_s"][::5], "level", [round(v) for v in O["level_per_s"][::5]])
