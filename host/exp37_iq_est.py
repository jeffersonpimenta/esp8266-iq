"""Hardware I/Q estimator: is it a correlator with the tone generator T1? Receive only: the transmit path stays off."""
import json
from rfmon import *
from hackrf import HackRF
EN, DIS, CTRL, T1 = 0x40006430, 0x40006400, 0x6000057c, 0x600005b8
REG = [0x60000580, 0x60000584, 0x60000588, 0x6000058c, 0x600005dc, 0x600005e0, 0x600005e4]
s32 = lambda v: v - (1 << 32) if v >> 31 else v
def est(m, arg, n, wait=.004):
    m.call(EN, arg, n); time.sleep(wait); c = m.rd(CTRL); r = [s32(m.rd(a)) for a in REG]; m.call(DIS); return c, r
def corr(r): a, b, c, d = r[:4]; return (a + d) ** 2 + (b - c) ** 2, (a - d) ** 2 + (b + c) ** 2
if __name__ == "__main__":
    m = Mon(); m.reset(); m.cmd("ch", 6); O = []; print("ctrl", hex(m.rd(CTRL)), "T1", hex(m.rd(T1)))
    with HackRF() as h:
        h.tx(2438.25e6 - 51.5e3, 35); time.sleep(.2); m.hold_gain()
        for on in (1, 0):
            if not on: h.stop()
            for arg in (0, 1, 2, 3):
                for w in (16, 40, -16, None):
                    m.wr(T1, 0 if w is None else 1 << 18 | w & 0x3ff)
                    for n in (4096,) if arg > 1 else (1024, 4096):
                        q = [est(m, arg, n) for _ in range(3)]; O.append(dict(on=on, arg=arg, word=w, n=n, q=q)); r = np.median([v[1] for v in q], 0); p, i = corr([float(v) for v in r])
                        print(f"carrier {on} arg {arg} T1 {w} len {n}: ctrl {q[0][0]:08x} acc {r.astype(int).tolist()} corr+ {10*np.log10(p+1):.0f} corr- {10*np.log10(i+1):.0f} dB", flush=True)
    m.wr(T1, 0); json.dump(O, open("../captures/exp37.json", "w")); m.reset()
