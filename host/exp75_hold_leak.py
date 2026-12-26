"""Which bit lets strong bursts change the held gain? Hold on, one bit of the AGC block flipped at a time; count the long drops caused by the BLE advertiser.
usage: exp75_hold_leak.py REG [REG ...]"""
import json, os, sys
from exp70_irq import *
def drops(m, sec):
    x, r = m.stream(1.25e6, R, sec, 9); a = abs(x); a0 = np.median(a); q = np.flatnonzero(a < .7 * a0); e = np.split(q, np.flatnonzero(np.diff(q) > 2) + 1) if len(q) else []; return sum(8 <= len(v) <= 40 for v in e), round(float(a0))
def fresh(m): m.reset(); m.baud(1500000); m.cmd("ch", 11); time.sleep(.1); m.hold_gain()
if __name__ == "__main__":
    F = "../captures/exp75.jsonl"; done = {json.loads(l)["reg"] for l in open(F)} if os.path.exists(F) else set(); m = Mon(); t0 = time.time()
    regs = [int(v, 16) for v in sys.argv[1:]] or list(range(0x60009a00, 0x60009b00, 4))
    with HackRF(fs=FS, bw=1750000) as h:
        h.tx(2462e6 + 1.25e6 - 51e3, 20)
        for reg in regs:
            if hex(reg) in done or os.path.exists("../captures/STOP"): continue
            fresh(m); L = []; ref = drops(m, .7)
            for bit in range(32):
                if reg == 0x60009a2c and bit == 21: continue
                try:
                    o = m.rd(reg); m.wr(reg, o ^ 1 << bit); rb = m.rd(reg); n, lev = drops(m, .3) if rb != o else (None, None); m.wr(reg, o)
                    if n is not None and n <= 1: m.wr(reg, o ^ 1 << bit); n2, lev = drops(m, .7); m.wr(reg, o)       # candidates are measured again
                    else: n2 = None
                    L.append(dict(reg=hex(reg), bit=bit, old=o >> bit & 1, drops=n, again=n2, level=lev, ref=ref))
                except Exception as e:
                    L.append(dict(reg=hex(reg), bit=bit, err=str(e)[:80])); m.s.close(); time.sleep(.3); m = Mon(); fresh(m)
                if L[-1].get("again") is not None and L[-1]["again"] <= 3 or "err" in L[-1]: print(L[-1], flush=True)
            with open(F, "a") as f: f.writelines(json.dumps(x) + "\n" for x in L)
            print(hex(reg), "reference", ref, "after", drops(m, .7), round(time.time() - t0), "s", flush=True)
    m.reset()
