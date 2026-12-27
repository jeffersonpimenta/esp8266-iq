"""The I/Q estimator of the ESP32-S3 used as a tuned receiver, register by register as on the ESP8266 (from ram_iq_est_enable and rxiq_get_mis)."""
from peer import *
T1S3, CT, AC = 0x60006040, 0x60006144, 0x60006148
def ready(p): p.wr(0x60006140, p.rd(0x60006140) & 0xf3ffffff | 0x4000000); p.wr(CT, p.rd(CT) & 0xffe7ffff | 0x100000)
def frac(p, q): p.wr(0x60006050, p.rd(0x60006050) & ~3 | q)                      # two more bits of the frequency of generator 1, 39 kHz each
def measure(p, f, n=16384, on=1):
    """one run of n samples with the tone generator at f steps; returns (positive, negative) frequency as complex numbers"""
    p.wr(T1S3, 1 << 29 | on << 18 | f & 0x3ff); c = p.rd(CT) & 0xfffe0000 | n << 2; p.wr(CT, c); p.wr(CT, c | 1); p.wr(CT, c | 3)
    for _ in range(20):
        if p.rd(0x60006174) >> 16 & 1: break
    a, b, c2, d = (np.array(p.rd(AC, 4), dtype=np.uint32).astype(np.int32) / n).tolist(); return complex(a + d, b - c2), complex(a - d, b + c2)
def off(p): p.wr(CT, p.rd(CT) & ~3); p.wr(T1S3, 1 << 29)
