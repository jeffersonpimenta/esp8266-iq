"""Predistortion block: single bits of register 15, then bypass off (0x28) with the memory filled with constants. Level and phase of the tone at full power, HackRF on channel 11."""
import json
from tx import *
from hackrf import HackRF
RD, WR = 0x40007268, 0x400072d8; m = Mon(); m.reset(); O = []; FS = 8e6; FC = 2463.2e6; A = (0, 16, 32, 48, 64, 96, 0)
w = lambda r, v: m.call(WR, 119, 0, r, v)
def fill(v, n):
    t = time.time(); w(27, v)
    for a in range(n): w(5, a >> 4); w(6, a & 15); w(15, 0x2c); w(15, 0x28)
    return round(time.time() - t, 1)
def curve(h):
    L = []
    for a in A: m.wr(T1, 1 << 18 | (-a & 0xff) << 10 | 32); y = h.rx(FC, 24000, lna=24, vga=24)[4000:]; y = y - y.mean(); S = abs(np.fft.fft(y * np.hanning(len(y)))) / len(y) * 2; f = np.fft.fftfreq(len(y), 1 / FS); L.append(round(float(20 * np.log10(S[abs(f - 1.25e6) < 9e4].max())), 2))
    return L
def case(name, act):
    m.cmd("ch", 11)
    with Tone(m, 32, 0, 0):
        ref = curve(h); act(); L = curve(h); O.append(dict(state=name, before=ref, after=L)); print(f"{name:30}", "change dB", [round(b - a, 2) for a, b in zip(ref, L)], flush=True)
with HackRF(fs=FS, bw=7000000) as h:
    case("nothing", lambda: None)
    for b in range(8): case(f"bit {b} inverted ({0x2a ^ 1 << b:#04x})", lambda: w(15, 0x2a ^ 1 << b))
    for v in (0, 0x40, 0x80, 0xff): case(f"bypass off, memory = {v:#04x}", lambda: print("fill s", fill(v, 256)))
    case("nothing", lambda: None)
m.reset(); json.dump(dict(att=A, runs=O), open("../captures/exp108.json", "w"))
