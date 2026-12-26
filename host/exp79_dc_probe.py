"""Can the ESP8266 detect the drops without a carrier? The DC offset of the receiver scales with the gain: stream at 0 Hz, HackRF closed."""
import json
from rfmon import *
CYC = 4354; R = 160e6 / CYC
def events(x):
    a = abs(x); a0 = np.median(a); s = 1.48 * np.median(abs(a - a0)); k = np.flatnonzero(abs(a - a0) > max(6 * s, .15 * a0)); return a0, s, (np.split(k, np.flatnonzero(np.diff(k) > 2) + 1) if len(k) else [])
if __name__ == "__main__":
    m = Mon(); O = []
    for i in range(3):
        for hold in (1, 0):
            m.reset(); m.baud(1500000); m.cmd("ch", 11); time.sleep(.1); m.hold_gain(bool(hold)); x, r = m.stream(0, R, 4, 8); a0, s, e = events(x); t = np.array([q[0] for q in e]) / R * 1e3
            O.append(dict(hold=hold, level=float(a0), noise=float(s), short=sum(len(q) < 5 for q in e), ble=sum(11 <= len(q) <= 18 for q in e), other=sum(5 <= len(q) < 11 or len(q) > 18 for q in e), size=[round(float(abs(x[q]).min() / a0), 2) for q in e[:8]], t_ms=t.round(1).tolist())); print({k: (v if k != "t_ms" else v[:14]) for k, v in O[-1].items()}, flush=True)
    m.reset(); json.dump(O, open("../captures/exp79.json", "w"))
