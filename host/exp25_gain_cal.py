"""Direct gain control: calibrate the DC words for each gain word by bisection, then test level, linearity and noise."""
from exp24_dc import *
def calibrate(m, g):
    v = [256] * 4
    for I, Q in ((0, 2), (1, 3)):                       # coarse pair, then fine pair; I and Q in parallel
        lo, hi = [0, 0], [511, 511]
        while hi[0] - lo[0] > 1 or hi[1] - lo[1] > 1:
            mid = [(lo[k] + hi[k]) // 2 for k in (0, 1)]; v[I], v[Q] = mid; apply(m, g, v); r = dc(m, 1)
            for k in (0, 1):
                if r[k] > 0: hi[k] = mid[k]
                else: lo[k] = mid[k]
        v[I], v[Q] = lo[0], lo[1]
    apply(m, g, v); return v, dc(m).tolist()
GAINS = (0x000, 0x008, 0x038, 0x078, 0x0f8, 0x1f8, 0x3f8)
if __name__ == "__main__":
    m = Mon(); m.reset(); m.cmd("ch", 6); m.wr(MUX, 0x20); R = {}; t = time.time()
    for g in GAINS: v, r = calibrate(m, g); R[hex(g)] = dict(dc=v, left=r); print(f"gain {g:#05x} DC words {v} residual {r}  {time.time()-t:.1f} s", flush=True)
    with HackRF() as h:
        h.tx(2438e6, gain=0)
        for g in GAINS:
            q = R[hex(g)]; apply(m, g, q["dc"]); q["lin"] = {}
            for a in (0, 10, 20, 30, 40): h.gain(a); time.sleep(.06); q["lin"][a] = look(m, 5)
            print(f"gain {g:#05x}", " ".join(f"{a}:{x[0]:.1f}±{x[1]/2:.1f}/f{x[2]:.0f}" for a, x in q["lin"].items()), "DC", q["lin"][0][3:5], flush=True)
    m.reset(); json.dump(R, open("../captures/exp25.json", "w"))
