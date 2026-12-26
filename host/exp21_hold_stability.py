"""Held gain over time: carrier level and noise floor, idle / mux rewritten / hold rewritten / AGC. The floor tells gain from path."""
import json
from rfmon import *
from hackrf import HackRF
m = Mon(); m.reset(); m.cmd("ch", 6); R = {}
def one():
    d, fs = m.cap(ADC, 1024); f, S = spec(iq(d), fs); return float(S[abs(f - 1.05e6) < 4e4].max()), float(np.median(S))
with HackRF() as h:
    h.tx(2438e6, gain=30); time.sleep(.2); m.hold_gain()
    for tag, act in (("idle", lambda: None), ("mux write", lambda: (m.wr(MUX, 0x30), m.wr(MUX, 0x22))), ("hold rewrite", m.hold_gain), ("idle 2", lambda: None), ("release+hold", lambda: (m.hold_gain(False), time.sleep(.01), m.hold_gain()))):
        s = []; t0 = time.time()
        while time.time() - t0 < 6: act(); s.append((time.time() - t0, *one()))
        a = np.array(s); R[tag] = s; print(f"{tag:13} n {len(a)} level med {np.median(a[:,1]):.1f} p5..p95 {np.percentile(a[:,1],5):.1f}..{np.percentile(a[:,1],95):.1f}  largest step {abs(np.diff(a[:,1])).max():.1f} dB | floor p5..p95 {np.percentile(a[:,2],5):.1f}..{np.percentile(a[:,2],95):.1f}", flush=True)
json.dump(R, open("../captures/exp21.json", "w"))
