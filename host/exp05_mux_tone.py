"""Which debug sources carry the received tone? Raw captures for carrier off, +1.0 and +1.9 MHz; analysis below."""
import sys
from rfmon import *
MUX = 0x60009a28; F = "../captures/exp05.npz"; SEL = [h << 8 | l for h in (0, 1, 2, 3) for l in range(32)]
def record():
    from hackrf import HackRF
    m = Mon(); m.reset(); m.cmd("ch", 6); D = {}   # AGC: PBUS debug mode costs about 30 dB of SNR
    def sweep(tag):
        a = []
        for v in SEL: m.wr(MUX, v); d, fs = m.cap(ADC, 1024); a.append(d)
        D[tag] = np.array(a); D["fs"] = fs; m.wr(MUX, 0x22)
    sweep("off")
    with HackRF() as h:
        h.tx(2438e6, gain=35); time.sleep(.3); sweep("a"); h.freq(2438.9e6); time.sleep(.1); sweep("b")
    np.savez_compressed(F, **D)
def scores(W, sh, wd, fs):
    """W: (sources, samples). Peak near 1.05 and 1.95 MHz over median, dB, for one signed field"""
    x = ((W >> sh) & ((1 << wd) - 1)).astype(np.float32); x -= (x >= 1 << (wd - 1)) * np.float32(1 << wd)
    x -= x.mean(1, keepdims=True); X = np.abs(np.fft.rfft(x * np.blackman(W.shape[1]), axis=1))
    f = np.fft.rfftfreq(W.shape[1], 1 / fs); md = np.median(X, 1) + 1e-3
    return [20 * np.log10((X[:, abs(f - t) < 25e3].max(1) + 1e-6) / md) for t in (1.05e6, 1.95e6)]
if __name__ == "__main__":
    if "show" not in sys.argv: record()
    z = np.load(F); fs = float(z["fs"]); A, B, O = z["a"], z["b"], z["off"]; best = [[] for _ in SEL]
    for wd in (4, 5, 6, 7, 8, 9, 10, 12):
        for sh in range(0, 21 - wd):
            (a1, a2), (b1, b2), (o1, o2) = (scores(W, sh, wd, fs) for W in (A, B, O))
            # the tone must be there when expected, and absent when the carrier is elsewhere or off
            d = np.minimum(a1, b2) - np.max([b1, a2, o1, o2], 0)
            for i in range(len(SEL)): best[i].append((d[i], sh, wd))
    for i, v in enumerate(SEL):
        best[i].sort(reverse=True); live = np.bitwise_or.reduce(A[i]) & ~np.bitwise_and.reduce(A[i])
        print(f"{v:03x} live {live:08x}", " ".join(f"[{s+w-1}:{s}]+{d:.0f}dB" for d, s, w in best[i][:4]) if best[i][0][0] > 20 else "-")
