"""QAM made by the ESP32-S3 with its tone generator, received by the raw I/Q of the ESP8266. Controls: wrong symbols, generator off."""
import json
from s3tx import *
p = Peer3(); m = Mon(); setup(p, m); O = []; p.call("phy_txtone_start", 2462, 0, 8); F0 = 1e6 + 30e3 + 4 * STEP3
try:
    for cyc in (18, 24, 30): p.load(words(np.ones(1000), cyc=cyc)); p.start(T1S3, 1000, 20, cyc); print("cycles", cyc, "late writes of 20000:", p.late())
    for M, ns, dl in ((4, 112, 0), (8, 112, 62e-9), (4, 280, 0), (4, 280, 62e-9), (4, 280, 125e-9), (4, 280, 190e-9), (8, 280, 62e-9), (8, 280, 125e-9), (4, 560, 125e-9), (8, 560, 125e-9)):
        R = []; late = 0
        for i in range(3): s = syms(M, ns, 10 * ns + i); x, l = send_and_hear(p, m, words(wave(s, NW), delay=dl)); late += l; R.append(demod(x, s, F0))
        bad = demod(x, syms(M, ns, 999), F0); O.append(dict(M=M * M, kbd=round(ns / .49, 1), delay=dl, evm=[round(r[0], 4) for r in R], err=sum(r[1] for r in R), n=3 * ns, late=late, wrong=round(bad[0], 2), wrong_err=bad[1], cfo=round(R[0][2] - F0), points=[[round(float(v.real), 3), round(float(v.imag), 3)] for v in R[-1][3]])); print({k: v for k, v in O[-1].items() if k != "points"}, "max", int(abs(x).max()), flush=True)
finally:
    print("failed transfers", FAILS)
    try: p.call("phy_txtone_stop")
    except Exception: p.reset()
    print("tone register at the end", hex(p.rd(T1S3))); m.reset()
json.dump(O, open("../captures/exp144.json", "w"))
