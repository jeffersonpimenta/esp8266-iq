"""Hidden read-out functions of libphy: chip version, noise floor, and the per-frame EVM and carrier offset at 0x60009800. Channel 3 has a strong
access point, 11 is quiet (control)."""
import json, collections
from rfmon import *
from wifilog import frames
s16 = lambda v: (v & 0xffff) - ((v & 0x8000) << 1)
def num(r): return int(str(r).split()[-1], 16) if not isinstance(r, int) else r
m = Mon(); m.reset(); O = {}
for f in ("get_chip_version", "phy_get_rxnf_param", "read_hw_noisefloor"): r = m.call(f); O[f] = str(r); print(f, r, flush=True)
m.reset()
for ch in (3, 2, 4, 11, 3):
    m.cmd("ch", ch); frames(m); L = []; t = time.time()
    while time.time() - t < 5:
        v = m.rd(0x60009800); k = frames(m)[0]; e = num(m.call("phy_get_bb_evm")) if len(L) % 4 == 0 else None; m.wr(0x600098dc, m.rd(0x600098dc) | 15)
        L.append((v, e, [q[2:] for q in k]))
    val = [v for v, _, _ in L if v & 1]; off = [((v >> 8 & 255) ^ 128) - 128 for v in val]; ev = [v >> 16 & 0x1fff for v in val]
    r = dict(ch=ch, polls=len(L), valid=len(val), frames=sum(len(k) for _, _, k in L), raw=[hex(v) for v, _, _ in L[:6]], offset_khz=[(round(o * 107 / 64, 1), n) for o, n in collections.Counter(off).most_common(8)], evm=np.percentile(ev, (10, 50, 90)).tolist() if ev else None, evm_call=[e for _, e, _ in L if e is not None][:6]); O.setdefault("channels", []).append(r); print(r, flush=True)
m.reset(); m.cmd("ch", 3); n = {}
for step in ("before", "after phy_get_vdd33"):                               # does this call stop reception, as it seemed in the first run?
    if step != "before": O["phy_get_vdd33"] = str(m.call("phy_get_vdd33"))
    frames(m); time.sleep(2); n[step] = frames(m)[3]
O["frames_2s"] = n; print(O["phy_get_vdd33"], n)
m.reset(); json.dump(O, open("../captures/exp82.json", "w"))
