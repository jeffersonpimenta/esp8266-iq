"""An ideal chip in software: phase accumulator at 80 MHz, amplitude delayed by HW ns, sampled like the loop. Which word delay is best, and what error is left?"""
import json
from exp98_delay import *
def sim(w, hw):
    f = (w & 0x3ff).astype(int); f = np.where(f > 511, f - 1024, f); a = 10 ** (-(-((w >> 10 & 0xff).astype(int)) & 0xff) * .256 / 20); ph = np.cumsum(np.repeat(f, 20)) / 1024; A = np.roll(np.repeat(a, 20), int(round(hw * .08))) ; return (A * np.exp(2j * np.pi * ph))[10::20]
O = []
for hw in (0, 50):
    for ns in (448, 896):
        for d in (0, .4, .5, .6, .8, 1):
            R = [demod(sim(words_d(wave(s), d), hw), s) for s in (syms(8, ns, q) for q in (5, 21, 22))]; O.append(dict(hw_ns=hw, kbd=FS * ns / P / 1e3, delay_ns=250 * d, evm=[round(r[0], 4) for r in R], err=[r[1] for r in R])); print(O[-1], flush=True)
json.dump(O, open("../captures/exp99_sim.json", "w"))
