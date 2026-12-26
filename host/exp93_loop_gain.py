"""PBUS word (7,1) as the gain of the loopback; then a check of the full-duplex loop with a plain tone."""
import json
from loopback import *
m = Mon(); O = []; A = (0, 40, 80, 120)
for v in (0, 1, 2, 4, 8, 0x10, 0x20, 0x40, 0x80, 0x100, 0x0f, 0x1f):
    setup(m, rxgain=0); m.call(FORCE, 7, 1, v); dc = null_dc(m); L = []
    for a in A: level(m, 16, a); L.append(look(m, 1.25e6, 1024))
    O.append(dict(word=hex(v), dc=dc, level=[q[0] for q in L], image=[round(q[0] - q[1]) for q in L], floor=[round(q[0] - q[2]) for q in L])); print(O[-1], flush=True)
setup(m, rxgain=0); m.call(FORCE, 7, 1, 0); null_dc(m); n = 4096
for k in (16, -9):
    m.load(np.full(n, 1 << 18 | (-20 & 0xff) << 10 | k & 0x3ff, np.uint32)); m.s.reset_input_buffer(); m.s.write(f"y {n}\n".encode()); r = m.s.readline().split(); x = iq(np.frombuffer(m.s.read(4 * n), "<u4")); fs = 160e6 / round(int(r[2]) / n); S = abs(np.fft.fft((x - x.mean()) * np.blackman(n))); f = np.fft.fftfreq(n, 1 / fs); print("full duplex: cycles/word", int(r[2]) / n, "tone at kHz", f[S.argmax()] / 1e3, "expected", k * 78.125, "over floor dB", 20 * np.log10(S.max() / np.median(S)))
m.reset(); json.dump(dict(att=A, runs=O), open("../captures/exp93.json", "w"))
