"""Loopback inside the ESP32-S3 with the receiver centred: PBUS debug mode, rom_loopback_mode_en, offset words found by bisection."""
from exp157_s3_loopback import *
FORCE3 = 0x40005de4
db = lambda v: 20 * np.log10(abs(v) + 1e-9)
def mean(p, n=8192):
    """mean I, mean Q and power of the receiver with the tone off, per sample"""
    p.wr(T1S3, 1 << 29); c = p.rd(CT) & 0xfffe0000 | n << 2; p.wr(CT, c); p.wr(CT, c | 1); p.wr(CT, c | 3)
    for _ in range(20):
        if p.rd(0x60006174) >> 16 & 1: break
    a = np.array(p.rd(0x6000615c, 3), dtype=np.uint32).astype(np.int32) / n; return float(a[0]) / 64, float(a[1]) / 64, float(a[2])
def start(p, ch, words=(0x7f, 0x184, 0x3f)):
    p.ch(1 if ch != 1 else 6); p.ch(ch); ready(p); p.call(DEBUG); p.call(LOOPEN, 1); p.call(LOOPGAIN, *words); p.call("start_tx_tone_step", 1, 16, 60, 0, 0, 0, 0, 0)
def null(p, regs=((2, 1), (3, 1), (2, 2), (3, 2))):
    """bisection of the coarse and then the fine offset words; returns the words and what is left"""
    w = {r: 0x100 for r in regs}
    for r in regs: p.call(FORCE3, *r, 0x100)
    for r in regs:
        i = r[0] - 2; p.call(FORCE3, *r, 0x80); lo = mean(p)[i]; p.call(FORCE3, *r, 0x180); up = mean(p)[i] > lo; v = 0
        for b in range(8, -1, -1):
            p.call(FORCE3, *r, v | 1 << b); x = mean(p)[i]
            if (x < 0) == up: v |= 1 << b
        w[r] = v; p.call(FORCE3, *r, v)
    return w, mean(p)
WORDS = {(0, 1): 0x184, (1, 1): 0x1f9, (1, 2): 0, (5, 1): 0, (4, 1): 0x7f}
def clean(p, ch, loop=1):
    """the setting of exp161 that is not saturated; returns the offset words and what is left"""
    p.ch(1 if ch != 1 else 6); p.ch(ch); ready(p); p.call(DEBUG); p.call("start_tx_tone_step", 1, 16, 60, 0, 0, 0, 0, 0); p.call(LOOPEN, loop)
    for r, v in WORDS.items(): p.call(FORCE3, *r, v)
    return null(p)
