"""Fill the whole RX gain table (0x60009e00) with one gain word, so that the AGC has nothing left to choose.
Entry layout from set_rx_gain_testchip_50: w1 = gain<<17 | dc_a<<8 | dc_b>>1, w2 = dc_b<<31 | dc_c<<22 | dc_d<<13 | iq<<2; DC words 9 bits, 256 = middle."""
import json
from rfmon import *
from hackrf import HackRF
TAB, CTL = 0x60009e00, 0x60009a68
def fill(m, g, dc=(256,) * 4, n=128, iqc=0):
    a, b, c, d = dc; w1 = g << 17 | a << 8 | b >> 1; w2 = (b & 1) << 31 | c << 22 | d << 13 | (iqc & 0x7ff) << 2
    m.wrs([p for i in range(n) for p in ((CTL, 30), (TAB + 4 * i, w1), (CTL, 0x1e0), (TAB + 4 * i, w2))])
def apply(m, g, dc=(256,) * 4, ch=6, iqc=0):
    """fill() and make the receiver use it: an entry is only taken over when the index changes or the channel is set"""
    fill(m, g, dc, iqc=iqc); m.cmd("ch", ch); time.sleep(.004)
def look(m, n=5):
    r = []
    for _ in range(n):
        d, fs = m.cap(ADC, 1024); x = iq(d); f, S = spec(x, fs); r.append((S[abs(f - 1.05e6) < 4e4].max(), np.median(S), x.real.mean(), x.imag.mean(), (d[0] >> 20) & 0x7f))
    r = np.array(r); return [round(float(v), 1) for v in (np.median(r[:, 0]), np.ptp(r[:, 0]), np.median(r[:, 1]), np.median(r[:, 2]), np.median(r[:, 3]))] + [sorted({hex(int(v)) for v in r[:, 4]})]
if __name__ == "__main__":
    m = Mon(); m.reset(); m.cmd("ch", 6); m.wr(MUX, 0x20); R = {}
    with HackRF() as h:
        h.tx(2438e6, gain=25); time.sleep(.2); print("AGC", look(m), flush=True); t = time.time()
        for g in (0x000, 0x008, 0x038, 0x078, 0x0f8, 0x1f8, 0x3f8, 0x3ff):
            fill(m, g); R[hex(g)] = {}
            for v in (15, 25, 35): h.gain(v); time.sleep(.06); R[hex(g)][v] = look(m)
            print(f"gain word {g:#05x} [level, spread, floor, DC I, DC Q, index]", R[hex(g)], round(time.time() - t, 1), flush=True)
    m.reset(); json.dump(R, open("../captures/exp23.json", "w"))
