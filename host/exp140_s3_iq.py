"""Is 0x600060c0 of the ESP32-S3 a live receiver sample? The ESP8266 sends a tone at several offsets; control without it."""
import json
from peer import *
from tx import *
p = Peer3(); m = Mon(); m.reset(); m.cmd("ch", 11); p.ch(11); A = 0x600060c0; O = []
w, fs = p.cap(A, 4096); print("fs %.3f MSa/s" % (fs / 1e6), [hex(int(x)) for x in w[:24]], "distinct", len(np.unique(w)), "repeats of the previous %.2f" % np.mean(w[1:] == w[:-1]))
s9 = lambda v: ((v.astype(np.int64) & 0x1ff) ^ 0x100) - 0x100
def show(name):
    w, fs = p.cap(A, 8192); hi, lo = s9(w >> 19), s9(w >> 10); r = {}
    for k, x in (("hi+j lo", hi + 1j * lo), ("18 bit", ((w >> 10) & 0x3ffff).astype(float))):
        x = x - x.mean(); S = 20 * np.log10(abs(np.fft.fft(x * np.blackman(len(x)))) + 1e-9); f = np.fft.fftfreq(len(x), 1 / fs); i = int(S.argmax()); r[k] = (round(f[i] / 1e3, 1), round(float(S[i] - np.median(S)), 1))
    print(name, "std", round(float(hi.std()), 1), round(float(lo.std()), 1), "peak kHz, dB over median", r, flush=True)
show("quiet")
for f in (16, 24, -16):
    with Tone(m, f & 0x3ff, 40): m.cmd("ch", 11) if False else None; show(f"tone {f*78.125:.0f} kHz")
show("quiet")
print("neighbours", p.scan(0x600060a0, 24, 300))
