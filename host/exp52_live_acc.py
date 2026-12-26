"""Do the accumulators of the estimator change while it integrates? Start a run of 32767 samples (0.82 ms) and poll one register at once."""
import json
from rfmon import *
from hackrf import HackRF
CTRL = 0x6000057c
def shot(m, a, v, n=7168):
    m.wr(CTRL, 32767 << 2); m.s.reset_input_buffer(); m.s.write(f"w {CTRL:#x} {v:#x}\nc {a:#x} {n} 0\n".encode()); m.s.readline(); r = m.s.readline().split(); d = np.frombuffer(m.s.read(4 * n), "<i4"); shot.fs = 160e6 * n / int(r[2]); return d
if __name__ == "__main__":
  m = Mon(); m.reset(); m.cmd("ch", 6); O = {}; m.wr(0x600005b8, 1 << 18 | 16)
  with HackRF() as h:
    h.tx(2438.25e6 - 50e3, 34); time.sleep(.2); m.hold_gain()
    for name, a in (("ctrl", CTRL), ("a", 0x60000580), ("b", 0x60000584), ("dc", 0x600005dc), ("power", 0x600005e4)):
        for v in (32767 << 2 | 3,):
            d = shot(m, a, v); c = np.flatnonzero(np.diff(d)); O[name] = dict(changes=len(c), first=int(c[0]) if len(c) else None, last=int(c[-1]) if len(c) else None, samples=[int(x) for x in d[::512]])
            print(name, "changes", len(c), "at", c[:4], c[-3:], "values", [hex(int(x) & 0xffffffff) if name == "ctrl" else int(x) for x in d[::1024]], flush=True)
  m.wr(CTRL, 0x1000); m.reset(); json.dump(O, open("../captures/exp52.json", "w"))
