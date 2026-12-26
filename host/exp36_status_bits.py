"""Mux bits 2:0 choose what bits 31:20 show. Statistics of each bit without a signal, with a carrier and with wideband QAM, interleaved twice."""
import json
from rfmon import *
from hackrf import HackRF
from exp35_rx_qam import syms, wave, HS
m = Mon(); m.reset(); m.cmd("ch", 6); O = []; W = wave(syms(4, 504)); C = np.ones(4096) * .7
with HackRF(fs=HS, bw=7000000) as h:
    for rnd in range(2):
        for cond, w in (("none", None), ("carrier", C), ("qam", W)):
            if w is not None: h.tx(2438.2e6, 35, w)
            for sel in range(8):
                m.wr(MUX, 0x20 | sel); time.sleep(.01); d = np.concatenate([m.cap(ADC, 4096)[0] for _ in range(12)]); u = d >> 20; b = (u[:, None] >> np.arange(12)) & 1
                v, n = np.unique(u, return_counts=True); o = n.argsort()[::-1][:6]
                O.append(dict(round=rnd, cond=cond, sel=sel, duty=b.mean(0).round(4).tolist(), toggles=(np.diff(b, axis=0) != 0).mean(0).round(4).tolist(), top=[(hex(int(v[i])), round(float(n[i] / len(u)), 3)) for i in o], values=len(v)))
            h.stop()
m.wr(MUX, 0x22); json.dump(O, open("../captures/exp36.json", "w"))
for sel in range(8):
    print("sel", sel)
    for q in O:
        if q["sel"] == sel: print(f"  {q['cond']:8}{q['round']} values {q['values']:4} duty b31..b20", " ".join(f"{100*x:3.0f}" for x in q["duty"][::-1]), "| toggles", " ".join(f"{100*x:3.0f}" for x in q["toggles"][::-1]), "|", q["top"][:3])
