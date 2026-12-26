"""Raw look at the short dips, interrupts off: amplitude and phase of the samples around them, position in the estimator run, spacing."""
import json, collections
from rfmon import *
from hackrf import HackRF
CYC = 4354; R = 160e6 / CYC; K = 128000 // CYC; O = []; m = Mon(); m.reset(); m.baud(1500000)
with HackRF() as h:
    for ch, v in ((11, 34), (11, 20), (13, 34), (11, 34)):
        m.hold_gain(False); h.stop(); m.cmd("ch", ch); h.tx(2407e6 + 5e6 * ch + 1.25e6 - 51e3, v); time.sleep(.1); m.hold_gain(); x, r = m.stream(1.25e6, R, 8, 9); a = abs(x); a0 = np.median(a); w = np.angle(np.vdot(x[:-1], x[1:])); y = x * np.exp(-1j * w * np.arange(len(x))) / a0
        k = np.flatnonzero(abs(a / a0 - 1) > .3); e = np.split(k, np.flatnonzero(np.diff(k) > 2) + 1) if len(k) else []; s = [q for q in e if len(q) < 5]
        print(f"channel {ch} VGA {v}: late {r[0]}, short {len(s)}, long {len(e)-len(s)}, position in the run {collections.Counter(int(q[0] % K) for q in s).most_common(5)}", flush=True)
        for q in s[:7]:
            i = int(q[0]); z = y[i - 2:i + 5] * np.exp(-1j * np.angle(y[max(0, i - 12):i - 1].sum())); print("   t %.2f ms " % (i / R * 1e3), " ".join(f"{abs(c):.2f}/{np.degrees(np.angle(c)):+.0f}" for c in z), "| sum of deviation %.2f" % abs((z - 1).sum()))
        t = np.array([q[0] for q in s]) / R * 1e3; O.append(dict(ch=ch, vga=v, late=r[0], short=len(s), long=len(e) - len(s), t_ms=t.round(2).tolist())); d = np.diff(t); print("   spacing ms", d.round(1)[:22].tolist())
m.reset(); json.dump(O, open("../captures/exp71.json", "w"))
