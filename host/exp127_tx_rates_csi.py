"""Frames of the ESP8266 at every rate, received by the ESP32: loss and level, three shuffled rounds; and how well the channel state information repeats."""
import json
from peer import *
from rfmon import *
p = Peer(); m = Mon(); m.reset(); m.cmd("ch", 11); p.ch(11); O = []
R = {"1M": 0, "2M": 1, "5.5M": 2, "11M": 3, "6M": 11, "9M": 15, "12M": 10, "18M": 14, "24M": 9, "36M": 13, "48M": 8, "54M": 12}
for rnd in range(3):
    for k in np.random.default_rng(rnd).permutation(list(R)):
        m.cmd("j", 3, R[k]); p.clear(); bad = send8266(m, 60, 2500, 200); time.sleep(.02); d, c = p.frames(); ok = d[d[:, 4] == R[k]]
        o = dict(rate=str(k), round=rnd, sent=60 - bad, got=len(ok), crc=c[2], rssi=round(float(ok[:, 2].mean()), 1) if len(ok) else None)
        if R[k] > 3:
            h = np.array([x[4] for x in p.csi()]); o["csi_re"], o["csi_im"] = h.real.tolist(), h.imag.tolist()
        O.append(o)
for k in R:
    q = [o for o in O if o["rate"] == k]; t = ""
    if R[k] > 3 and all(o["csi_re"] for o in q):
        U = [(np.array(o["csi_re"]) + 1j * np.array(o["csi_im"])) for o in q]; U = [u[:, abs(u).mean(0) > 3] for u in U] if len({tuple(abs(u).mean(0) > 3) for u in U}) == 1 else []
        n = lambda u: u / np.linalg.norm(u, axis=1, keepdims=True); t = [round(float(np.median(abs(n(u) @ n(u)[0].conj()))), 4) for u in U]; t = f"csi match in round {t} between rounds " + (f"{abs(n(U[0]).mean(0) @ n(U[2]).mean(0).conj()) if 0 else abs(np.vdot(n(U[0])[0], n(U[2])[0])):.4f} carriers {U[0].shape[1]}" if U else "?")
    print(k, [(o["got"], o["sent"], o["crc"], o["rssi"]) for o in q], t)
m.reset(); json.dump(O, open("../captures/exp127.json", "w"))
