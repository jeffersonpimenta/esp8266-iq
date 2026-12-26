"""Repeat the best cases of exp33, interleaved: amplitude delay 0, 1, 2 words, and 64-QAM."""
from exp33_fast_qam import *
from hackrf import HackRF
m = Mon(); m.reset(); m.cmd("ch", 6); O = []
with HackRF(fs=FS, bw=7000000) as h:
    for rnd in range(3):
        for kind, ns, dl in (("qam16", 880, 0), ("qam16", 880, 1), ("qam16", 880, 2), ("qam64", 352, 1), ("qam64", 880, 1)):
            s = syms(kind, ns, 10 + rnd); q = demod(shoot(m, h, polar(wave(s), -3., dl)), s); q["r"] = [[round(float(v.real), 4), round(float(v.imag), 4)] for v in q["r"]]; O.append(dict(round=rnd, kind=kind, delay=dl, kbd=FW * ns / NW / 1e3, **q))
            print(f"round {rnd} {kind} {FW*ns/NW/1e3:5.0f} kBd delay {dl}: EVM {100*q['evm']:.1f} % (untracked {100*q['raw']:.1f}), errors {q['err']}/{ns}", flush=True)
json.dump(O, open("../captures/exp34.json", "w"))
