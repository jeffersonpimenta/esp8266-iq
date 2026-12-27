"""Cross-check of the channel estimate: half of the frames makes the estimate, the other half is predicted; estimates from separate captures and channels compared."""
import json, sys, numpy as np
from csi8266 import *
E = {}
for l in sys.argv[1:]:
    S = segments(np.load(f"../captures/exp135_{l}.npz")["x"]); a, b = S[::2], S[1::2]; Ha, pa = estimate(a); Hb, pb = estimate(b); H, p = estimate(S); E[l] = H; one = np.ones(52, complex)
    print(l, "frames", len(S), "| held-out fit: flat %.3f, estimate %.3f" % (np.median(np.r_[fit(one, a), fit(one, b)]), np.median(np.r_[fit(Hb, a), fit(Ha, b)])), "| halves match %.4f" % match(Ha, Hb), "| offset kHz %.1f +/- %.1f" % (np.median([q[1] for q in p]) / 1e3, np.std([q[1] for q in p]) / 1e3)); print("   level dB", (20 * np.log10(abs(H)))[::3].round(1), flush=True)
k = list(E); print("match between captures", {f"{a}-{b}": round(float(match(E[a], E[b])), 4) for i, a in enumerate(k) for b in k[i + 1:]}); json.dump({l: [H.real.tolist(), H.imag.tolist()] for l, H in E.items()}, open("../captures/exp136.json", "w"))
