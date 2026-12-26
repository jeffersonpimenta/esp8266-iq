"""Are the failures beacons? Learn the beacon times on channel 3, capture known QAM on channel 6, predict which 25 us blocks are hit.
usage: exp58_beacons.py [show]"""
import json, sys
from exp57_failures import *
from wifilog import frames
def track(m, ch, sec):
    m.cmd("ch", ch); frames(m); L = []; t0 = time.time()
    while time.time() - t0 < sec: time.sleep(.2); L += frames(m)[0]
    return [f for f in L if f[3] == 0x80]
if "show" not in sys.argv:
    m = Mon(); m.reset(); m.baud(1500000); D = []; us = []
    with HackRF(fs=HS, bw=7000000) as h:
        h.tx(2437e6 + 2 * OFF, 38, wave(syms(4, 252))); A = track(m, 3, 4); m.cmd("ch", 6); time.sleep(.2); m.hold_gain()
        for i in range(170): D.append(m.cap(ADC, 4400)[0]); us.append(frames(m)[1]); time.sleep(.003 * (i % 7))
        m.hold_gain(False); A += track(m, 3, 4)
    m.reset(); np.savez_compressed("../captures/exp58.npz", D=np.array(D), us=np.array(us), beacons=np.array(A))
z = np.load("../captures/exp58.npz"); A = z["beacons"]; us = z["us"].astype(float); src = {}
for s in np.unique(A[:, 4]):
    q = A[A[:, 4] == s]
    if len(q) < 30 or q[:, 2].mean() < -60: continue
    e = q[:, 0].astype(float); n = np.round((e - e[0]) / 102400); c = np.polyfit(n, e, 1); r = e - np.polyval(c, n); ok = abs(r - np.median(r)) < 300; c = np.polyfit(n[ok], e[ok], 1); r = e - np.polyval(c, n)
    src[int(s)] = (c, float(np.median(q[:, 1]))); print(f"beacon source {s}: {len(q)} seen, level {q[:,2].mean():.0f} dBm, {np.median(q[:,1]):.0f} us long, period {c[0]:.2f} us, timing error median {np.median(abs(r)):.0f} us, within 300 us {np.mean(abs(r) < 300):.0%}")
rows, G, R, g0, r0, bR, bG = blocks(z["D"]); bad = bR | bG; T = us[:, None] + (np.arange(nb) + .5) * B / FE * 1e6
def predicted(shift=0.):
    p = np.zeros(T.shape, bool)
    for c, air in src.values(): d = (c[1] + shift - T) % c[0]; p |= d < air             # time left until the end of the beacon
    return p
def score(p): return dict(predicted=int(p.sum()), bad=int(bad.sum()), both=int((p & bad).sum()), hit_rate=float((bad & p).sum() / max(1, p.sum())), explained=float((bad & p).sum() / max(1, bad.sum())), captures_bad=int(bad.any(1).sum()), captures_bad_explained=int((bad & p).any(1).sum()))
O = dict(captures=len(bad), blocks=int(bad.size), prediction=score(predicted()), shifted=[score(predicted(x)) for x in (17000., 33000., 51200., 71000., 87000.)]); print("prediction", O["prediction"])
for x in O["shifted"]: print("shifted   ", {k: x[k] for k in ("predicted", "both", "hit_rate", "explained")})
p = predicted()
for i in np.flatnonzero(bad.any(1))[:12]: print(i, "bad ", "".join(".#"[int(v)] for v in bad[i]), "\n    pred", "".join(".#"[int(v)] for v in p[i]))
json.dump(O, open("../captures/exp58.json", "w"))
