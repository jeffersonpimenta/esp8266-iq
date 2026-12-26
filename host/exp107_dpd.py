"""Does the predistortion block (analog block 119, register 15; memory through registers 5, 6, 27) act on the tone generator?
Level and phase of the tone against attenuation at full power, for several states of the block. HackRF on channel 11."""
import json
from tx import *
from hackrf import HackRF
RD, WR, DBG = 0x40007268, 0x400072d8, None
m = Mon(); m.reset(); tab = m.rd(m.rd(0x3ffe8b28), 64); RD = tab[36]; WR = tab[38]; print("i2c read", hex(RD), "write", hex(WR))
m.cmd("ch", 11); regs = [m.call(RD, 119, 0, i) & 0xff for i in range(32)]; print("block 119:", " ".join(f"{i}:{v:02x}" for i, v in enumerate(regs)), flush=True)
A = np.r_[np.arange(0, 128, 8), 0]; O = []; FS = 8e6; FC = 2463.2e6
def curve(h):
    L = []
    for a in A: m.wr(T1, 1 << 18 | (-int(a) & 0xff) << 10 | 32); y = h.rx(FC, 24000, lna=24, vga=24)[4000:]; y = y - y.mean(); S = abs(np.fft.fft(y * np.hanning(len(y)))) / len(y) * 2; f = np.fft.fftfreq(len(y), 1 / FS); L.append(round(float(20 * np.log10(S[abs(f - 1.25e6) < 9e4].max())), 2))
    return L
with HackRF(fs=FS, bw=7000000) as h:
    for rnd in range(2):
        for name, wr in (("as found", []), ("reg15 = 0", [(15, 0)]), ("reg15 = 1 (memory on?)", [(15, 1)]), ("bypass bit 1", [(15, 2)]), ("scale reg8 = 0", [(8, 0)]), ("scale reg8 = 0x7f", [(8, 0x7f)])):
            m.cmd("ch", 11)
            with Tone(m, 32, 0, 0):
                for r, v in wr: m.call(WR, 119, 0, r, v)
                L = curve(h); O.append(dict(round=rnd, state=name, level=L, reg15=m.call(RD, 119, 0, 15) & 0xff)); print(name, "reg15", O[-1]["reg15"], L, flush=True)
m.reset(); json.dump(dict(regs=regs, att=[int(a) for a in A], runs=O), open("../captures/exp107.json", "w"))
