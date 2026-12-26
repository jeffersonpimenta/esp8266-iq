import json, os, collections
R=[json.loads(l) for l in open(os.path.join(os.path.dirname(os.path.abspath(__file__)),"../captures/exp14.jsonl"))]
base=collections.Counter(d["q"]["g"][0][0] for d in R if d["q"]); n=sum(base.values()); com={k for k,v in base.items() if v>n*.01}
print(len(R),"flips, last",hex(R[-1]["a"]),"hangs",[(hex(d["a"]),d["b"]) for d in R if d["r"] is None],"baseline index:",{hex(k):v for k,v in base.most_common(8)})
for d in R:
    if d["r"] and d["r"]["g"][0][0] not in com and d["r"]["g"][0][1]>150: print(f"{d['a']:#x}.{d['b']:<2} old {d['o']:08x} took {d['t']:d} index {[(hex(a),c) for a,c in d['r']['g']]} std {d['r']['s']}")
