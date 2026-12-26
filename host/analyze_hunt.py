"""Flips that move the carrier at the LO, compared with the captures around them; ambient Wi-Fi is ignored."""
import json, sys, numpy as np
R = [json.loads(l) for l in open(sys.argv[1])]
def lo(pk): return next((b for a, b in pk if abs(a + .05) < .06), None)
L = [lo(d["pk"]) for d in R]; ok = np.array([x if x is not None else np.nan for x in L])
print(len(R), "flips; carrier visible in", int(np.isfinite(ok).sum()))
for i, d in enumerate(R):
    ref = np.nanmedian(ok[max(0, i - 40):i + 41]); top = [p for p in d["pk"] if p[1] > -36]
    if (np.isfinite(ok[i]) and abs(ok[i] - ref) > 4) or (L[i] is None and d["med"] < -72) or top:
        print(f"{d['a']:#x}.{d['b']:<2} old {d['old']:08x} took {d['rb']!=d['old']:d} LO {ok[i]:.1f} ref {ref:.1f} med {d['med']:.0f} pk {d['pk']}")
