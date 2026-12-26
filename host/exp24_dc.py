"""Sensitivity of the receiver DC offset to the four DC words of a gain table entry. No carrier."""
from exp23_gain_table import *
def dc(m, n=3):
    v = np.array([(lambda x: (np.median(x.real), np.median(x.imag)))(iq(m.cap(ADC, 512)[0])) for _ in range(n)]); return np.median(v, 0)
if __name__ == "__main__":
    m = Mon(); m.reset(); m.cmd("ch", 6); m.wr(MUX, 0x20); t = time.time()
    for g in (0x008, 0x038, 0x078, 0x0f8, 0x1f8, 0x3f8):
        fill(m, g); b = dc(m); print(f"gain {g:#05x} base DC {b}", round(time.time() - t, 2), flush=True)
        for k, n in enumerate("abcd"):
            o = []
            for s in (-48, -12, 12, 48): v = [256] * 4; v[k] += s; fill(m, g, v); o.append((s, dc(m).tolist()))
            print("   word", n, o, flush=True)
