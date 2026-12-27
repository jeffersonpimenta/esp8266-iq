"""Analysis of exp113: delay by search (no unwrapping), then ripple and phase error, and the shape against the first run."""
import json, numpy as np
o = json.load(open("../captures/exp113.json")); f = np.array(o["offsets_hz"]); ref = None; D = np.arange(-4e-6, 4e-6, 1e-9)
for r in o["runs"]:
    if r["att"] is None: continue
    H = (np.array(r["re"]) + 1j * np.array(r["im"])).mean(0); u = H / abs(H); q = abs(np.exp(2j * np.pi * np.outer(D, f)) @ u) / len(f); i = q.argmax()
    far = q[abs(D - D[i]) > 1e-7].max(); z = H * np.exp(2j * np.pi * f * D[i]); z = z * np.exp(-1j * np.angle(z.sum())); a = 20 * np.log10(abs(H)); s = z / abs(H).mean(); ref = s if ref is None else ref
    print(f"ch{r['ch']} att {r['att']}: {a.mean():.2f} dB, ripple {np.ptp(a):.2f} dB, delay {D[i]*1e9:.0f} ns (fit {q[i]:.4f}, next best {far:.3f}), phase error {np.ptp(np.degrees(np.angle(z))):.1f} deg pp, difference to first {100*np.sqrt(np.mean(abs(s-ref)**2)):.2f} %")
