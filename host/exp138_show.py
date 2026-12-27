"""Analysis of exp138: agreement of the two boards."""
import json, time
from csi8266 import *
z = np.load("../captures/exp138.npz"); E = {}; D = {(int(c), int(r)): (z[f"{c}_{r}_esp32"], z[f"{c}_{r}_x"]) for r in "01" for c in ("1", "6", "11")}; t0 = time.time()
for k, (a, X) in D.items():
    S, _ = rows(X); Ha, _ = estimate(S[::2]); Hb, q = estimate(S[1::2]); E[k] = (a, Ha); print(k, "frames", len(S), "halves match %.4f" % match(Ha, Hb), "held-out %.3f" % np.median(fit(Ha, S[1::2])), "offset %.1f kHz" % (np.median([v[1] for v in q]) / 1e3), flush=True)
K = list(E)
for name, f in (("ESP8266 with itself", lambda i, j: match(E[i][1], E[j][1])), ("ESP32 with itself", lambda i, j: match(E[i][0], E[j][0])), ("ESP8266 with ESP32", lambda i, j: match(E[i][1], E[j][0])), ("ESP8266 with conjugate ESP32", lambda i, j: match(E[i][1], E[j][0].conj()))):
    print(name, K); print(np.array([[f(i, j) for j in K] for i in K]).round(3))
print("%.1f s" % (time.time() - t0))
json.dump({f"{c}_{r}": [[v.real.tolist(), v.imag.tolist()] for v in q] for (c, r), q in E.items()}, open("../captures/exp138.json", "w"))
