"""Is 0x60009a28 the source select of the word at 0x60009830? Interleaved repeats, then every value of bits 4:0 with 11:8."""
import json
from rfmon import *
from campaign import feat
MUX = 0x60009a28
def fmt(r): return f"std {r['si']:.0f}/{r['sq']:.0f} mean {r['mi']:.0f}/{r['mq']:.0f} rep {r['rep']:.2f} and:or {r['a']:08x}:{r['o']:08x}"
if __name__ == "__main__":
    m = Mon(); m.reset(); m.s.timeout = 0.7; m.fixed_gain(); old = m.rd(MUX); print("mux default", hex(old))
    def at(reg, v):
        o = m.rd(reg); m.wr(reg, v)
        try: return feat(m.cap(ADC, 512)[0])
        finally: m.wr(reg, o)
    for reg, bit in ((MUX, 8), (MUX, 11), (MUX, 4), (MUX, 3), (0x60009b1c, 0), (0x600005c8, 16), (0x60009840, 19)):
        for k in range(3):
            print(f"{reg:#x}.{bit} #{k}: {fmt(at(reg, m.rd(reg) ^ (1 << bit)))}  | base {fmt(feat(m.cap(ADC, 512)[0]))}", flush=True)
    out = {}
    for hi in range(16):
        for lo in range(64):
            v = hi << 8 | lo
            try: out[v] = at(MUX, v)
            except RuntimeError as e: out[v] = None; print("hang", hex(v)); m.reset(); m.s.timeout = 0.7; m.fixed_gain()
    json.dump(out, open("../captures/exp04.json", "w"))
    groups = {}
    for v, r in out.items():
        if r: groups.setdefault((f"{r['o'] & ~r['a']:08x}"), []).append(v)
    for g, v in sorted(groups.items(), key=lambda t: -len(t[1]))[:45]: print("live", g, len(v), " ".join(f"{x:03x}" for x in v[:24]))
