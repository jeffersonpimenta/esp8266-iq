"""Loopback level against channel, shuffled, two rounds: where is the step seen in exp113? With the analog registers read in each state."""
import json, sys
from exp113_self_vna import *
if __name__ == "__main__":
    m = Mon(); O = []; w = words(40); rnd = int(sys.argv[1]); chs = np.random.default_rng(rnd).permutation(np.arange(1, 14))
    for ch in chs:
        dc = ready(m, 0x40, int(ch)); L = [float(db(measure(m, w)[0]).mean()) for _ in range(2)]; regs = {hex(a): m.rd(a, 32) for a in (0x60000580, 0x60009a00)}
        O.append(dict(round=rnd, ch=int(ch), level=L, dc=str(dc), regs=regs)); print(ch, np.round(L, 2), dc, flush=True)
    m.reset(); json.dump(O, open(f"../captures/exp114_{rnd}.json", "w"))
    O.sort(key=lambda o: o["ch"]); print("by channel", [round(o["level"][0], 1) for o in O])
