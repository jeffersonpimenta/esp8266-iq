"""Repeat of the best cases of exp144 with the carrier off between bursts, new symbols; the control plays the same words with bit 18 clear."""
import json
from s3tx import *
p = Peer3(); m = Mon(); setup(p, m); O = []; p.call("phy_txtone_start", 2462, 0, 8); F0 = 1e6 + 30e3 + 4 * STEP3
try:
    for M, ns in ((8, 112), (8, 280), (4, 560)):
        R = []
        for i in range(6): s = syms(M, ns, 7000 + 10 * ns + i); w = words(wave(s, NW), delay=62e-9 if ns < 560 else 125e-9); x, l = send_and_hear(p, m, w); R.append(demod(x, s, F0))
        y, _ = send_and_hear(p, m, w & np.uint32(0xfffbffff)); off = demod(y, s, F0); O.append(dict(M=M * M, kbd=round(ns / .49, 1), evm=[round(r[0], 4) for r in R], err=sum(r[1] for r in R), n=6 * ns, off_evm=round(off[0], 2), off_err=off[1], after=hex(p.rd(T1S3)))); print(O[-1], flush=True)
finally:
    print("failed transfers", len(FAILS))
    try: p.call("phy_txtone_stop")
    except Exception: p.reset()
    print("at the end", hex(p.rd(T1S3))); m.reset()
json.dump(O, open("../captures/exp146.json", "w"))
