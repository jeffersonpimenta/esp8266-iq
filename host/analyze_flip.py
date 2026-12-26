"""Rank bit flips by robust distance from all no-change captures."""
import json, os, sys
import numpy as np
P = os.path.join(os.path.dirname(os.path.abspath(__file__)), "../captures/flip.jsonl")
K = ("si", "sq", "mi", "mq")
def vec(r): return [np.log(r["si"] + 1), np.log(r["sq"] + 1), r["mi"] / 40, r["mq"] / 40]
R = [json.loads(l) for l in open(P)]
err = [d for d in R if "err" in d]; ok = [d for d in R if "r" in d]
B = np.array([vec(d["r"]) for d in ok if d["k"].startswith("base")])
med = np.median(B, 0); mad = 1.48 * np.median(abs(B - med), 0) + 1e-6
sb = np.abs((B - med) / mad).max(1)
print(len(ok), "ok", len(err), "errors; baseline score percentiles 50/95/100:", np.percentile(sb, [50, 95, 100]).round(1))
for d in err: print("ERR", d["k"], d["err"][:60])
F = [(np.abs((np.array(vec(d["r"])) - med) / mad).max(), d) for d in ok if not d["k"].startswith("base")]
print("flips above max baseline:", sum(s > sb.max() for s, _ in F), "stuck reads:", sum(d["r"]["rep"] > .05 for _, d in F))
for s, d in sorted(F, key=lambda t: -t[0])[:int(sys.argv[1]) if len(sys.argv) > 1 else 60]:
    r = d["r"]; print(f"{d['k']:>14} old {r['old']:08x} took {(r['rb']^r['old'])!=0:d} score {s:6.1f} std {r['si']:.0f}/{r['sq']:.0f} mean {r['mi']:.0f}/{r['mq']:.0f} rep {r['rep']:.2f} and:or {r['a']:x}:{r['o']:x}")
