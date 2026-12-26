"""No carrier, AGC on, mux 0x20: flip every mapped baseband bit and watch the gain index (31:20 of the ADC word)."""
import json, sys
from rfmon import *
MUX = 0x60009a28; P = "../captures/exp14.jsonl"
def look(m):
    d = m.cap(ADC, 256)[0]; g = (d >> 20) & 0x7f; v, c = np.unique(g, return_counts=True); x = iq(d); k = np.argsort(-c)[:3]
    return dict(g=[[int(v[i]), int(c[i])] for i in k], s=round(float(abs(x - x.mean()).std()), 1))
def start():
    m.reset(); m.cmd("ch", 6); m.s.timeout = .7; m.wr(MUX, 0x20)
m = Mon(); start(); t0 = time.time(); n = 0
done = {(d["a"], d["b"]) for d in map(json.loads, open(P))} if os.path.exists(P) else set()
regs = [a for a in range(0x60009800, 0x60009e00, 4) if a not in (MUX, ADC) and m.rd(a) >> 8 != 0xf05a55]; print(len(regs), "mapped registers", flush=True)
with open(P, "a") as f:
    for a in regs:
        for b in range(32):
            if (a, b) in done: continue
            try: o = m.rd(a); q = look(m) if b % 8 == 0 else None; rb = m.wr(a, o ^ 1 << b); r = look(m); m.wr(a, o)
            except RuntimeError as e: r, rb, q = None, 0, None; start()
            f.write(json.dumps(dict(a=a, b=b, o=o, t=rb != o, r=r, q=q)) + "\n"); n += 1
print(n, "flips", round(time.time() - t0), "s")
