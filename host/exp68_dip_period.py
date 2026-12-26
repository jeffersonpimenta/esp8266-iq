"""Period of the 380 us dips on channel 11, on the clock of the ESP8266: beacon (about 102.399 ms), or a timer in the chip (100 ms, or a round number)?"""
import json
from rfmon import *
from hackrf import HackRF
CYC = 4354; R = 160e6 / CYC; O = []; m = Mon(); m.reset(); m.baud(1500000)
with HackRF() as h:
    for run in range(3):
        m.hold_gain(False); h.stop(); m.cmd("ch", 11); h.tx(2462e6 + 1.25e6 - 51e3, 20); time.sleep(.1); m.hold_gain(); x, r = m.stream(1.25e6, R, 12, 9); a = abs(x); a = a / np.median(a)
        k = np.flatnonzero(a < .7); e = np.split(k, np.flatnonzero(np.diff(k) > 2) + 1); L = [q for q in e if 11 <= len(q) <= 18]; t = np.array([q[0] for q in L]) / R * 1e3; short = np.array([q[0] for q in e if len(q) < 5]) / R * 1e3
        P = np.arange(90, 115, .0005); s = np.array([abs(np.exp(2j * np.pi * t / p).mean()) for p in P]); s2 = np.array([abs(np.exp(2j * np.pi * short / p).mean()) for p in P]); i, j = int(s.argmax()), int(s2.argmax())
        ph = np.sort(t % P[i]); O.append(dict(run=run, dips=len(t), period_ms=float(P[i]), score=float(s[i]), at_100=float(s[abs(P - 100).argmin()]), phases_ms=np.unique(ph.round(1)).tolist()[:14], short=len(short), short_period=float(P[j]), short_score=float(s2[j]), short_chance=float(np.sqrt(np.log(len(P)) / max(1, len(short)))), first_ms=t[:10].round(2).tolist())); print(O[-1], flush=True)
        np.save(f"../captures/exp68_{run}.npy", x.astype(np.complex64))
m.reset(); json.dump(O, open("../captures/exp68.json", "w"))
