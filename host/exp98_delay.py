"""Delay of the amplitude against the phase, in the loopback: fractions of a word, three data sets each, order shuffled."""
import json
from exp94_loop_qam import *
def words_d(x, d):
    """d: delay of the amplitude in words (250 ns), may be a fraction"""
    a = abs(np.fft.ifft(np.fft.fft(abs(x)) * np.exp(-2j * np.pi * k * d / P)).real); w = polar_words(x, base, delay=0, seam=False); at = np.clip(np.round(-20 * np.log10(a / a.max() + 1e-9) / .256), 0, 127).astype(int)
    w = (w & ~np.uint32(0xff << 10)) | ((-at & 0xff) << 10).astype(np.uint32); return np.r_[w, w].astype(np.uint32)
if __name__ == "__main__":
    m = Mon(); ready(m, 0x40); D = [0, .4, .6, .8, 1, 1.2, 1.4, 1.8]; R = {}
    todo = [(ns, seed, d) for ns in (448, 896) for seed in (5, 21, 22) for d in D]; np.random.default_rng(0).shuffle(todo)
    for ns, seed, d in todo:
        ns, seed = int(ns), int(seed); s = syms(8, ns, seed); q = demod(duplex(m, words_d(wave(s), d)), s); R.setdefault((ns, float(d)), []).append((round(q[0], 4), q[1]))
    m.reset(); O = [dict(kbd=FS * ns / P / 1e3, delay_ns=250 * d, evm=[a for a, _ in v], err=sum(b for _, b in v), n=3 * ns) for (ns, d), v in sorted(R.items())]
    for o in O: print(o)
    json.dump(O, open("../captures/exp98.json", "w"))
