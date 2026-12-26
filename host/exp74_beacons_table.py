"""Do Wi-Fi beacons 15 MHz away still spoil raw captures when the gain comes from a fixed table? Channel 6, known QAM, hold and table interleaved."""
import json
from exp57_failures import *
from gain import calibrate, set_gain
import sys
if "show" in sys.argv: D = dict(np.load("../captures/exp74.npz")); O = []
else:
  m = Mon(); m.reset(); dc = calibrate(m); D = {"hold": [], "table": []}
  with HackRF(fs=HS, bw=7000000) as h:
      h.tx(2437e6 + 2 * OFF, 38, wave(syms(4, 252)))
      for rnd in range(3):
          for k, word in (("hold", None), ("table", 0x7008)):
              m.reset(); m.baud(1500000); m.cmd("ch", 6); time.sleep(.1)
              if word is None: m.hold_gain()
              else: set_gain(m, word, dc, 6); time.sleep(.05)
              D[k] += [m.cap(ADC, 4400)[0] for _ in range(60)]
  m.reset(); np.savez_compressed("../captures/exp74.npz", **{k: np.array(v) for k, v in D.items()}); O = []
for k, v in D.items():
    for rnd in range(3):                                                     # each hold has its own gain: analyse each round alone
        rows, G, R_, g0, r0, bR, bG = blocks(v[60 * rnd:60 * rnd + 60]); bad = bR | bG; q = bad & (R_ > 0)
        O.append(dict(mode=k, round=rnd, bad_captures=int(bad.any(1).sum()), bad_blocks=int(bad.sum()), blocks=int(bad.size), gain=round(float(g0), 1), residual_to_gain=round(float(r0 / g0), 4), signal_in_bad_blocks=round(float(np.median(G[bad]) / g0), 2) if bad.any() else None, residual_in_bad_blocks=round(float(np.median(R_[bad]) / g0), 3) if bad.any() else None)); print(O[-1], flush=True)
json.dump(O, open("../captures/exp74.json", "w"))
