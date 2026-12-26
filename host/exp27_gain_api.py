"""Linearity and noise with directly chosen gains, against the AGC held at its choice."""
import json
from gain import *
from exp23_gain_table import *
m = Mon(); m.reset(); m.cmd("ch", 6); m.wr(MUX, 0x20); dc = calibrate(m); print("dc", dc); R = {"dc": dc}
with HackRF() as h:
    h.tx(2438e6, gain=0)
    for w in (0x7000, 0x7008, 0x7038, 0x7078):
        set_gain(m, w, dc); R[hex(w)] = {}
        for a in range(0, 48, 5): h.gain(a); time.sleep(.05); R[hex(w)][a] = look(m, 5)
        q = R[hex(w)]; ok = [a for a in q if q[a][0] < -4 and q[a][0] > q[a][2] + 15]; sl = np.polyfit(ok, [q[a][0] for a in ok], 1)[0]
        print(hex(w), " ".join(f"{a}:{x[0]:.1f}" for a, x in q.items()), f"floor {min(x[2] for x in q.values())}..{max(x[2] for x in q.values())} slope {sl:.3f} dB/dB spread max {max(q[a][1] for a in ok)}", flush=True)
m.reset(); json.dump(R, open("../captures/exp27.json", "w"))
