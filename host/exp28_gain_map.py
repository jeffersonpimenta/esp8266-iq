"""Map of gain words: carrier level, floor and DC for front end x middle x baseband settings. Two carrier levels per word."""
import json
from gain import *
from exp23_gain_table import *
m = Mon(); m.reset(); m.cmd("ch", 6); m.wr(MUX, 0x20); dc = calibrate(m); R = {"dc": dc, "map": {}}; t = time.time()
with HackRF() as h:
    h.tx(2438e6, gain=20)
    for v in (10, 30):
        h.gain(v); time.sleep(.1)
        for fe in range(8):
            for mid in range(4):
                for bb in (0, 0x008, 0x018, 0x038, 0x078, 0x0f8, 0x1f8):
                    w = fe << 12 | mid << 10 | bb; set_gain(m, w, dc); R["map"].setdefault(hex(w), {})[v] = look(m, 4)
m.reset(); json.dump(R, open("../captures/exp28.json", "w")); print(len(R["map"]), "words", round(time.time() - t), "s")
