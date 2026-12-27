"""The estimator of the ESP32-S3 after a clean start and with forced receiver gain: scan with tones at known offsets, image rejection, run length."""
import json
from s3est import *
from tx import *
p = Peer3(); p.reset(); m = Mon(); m.reset(); m.cmd("ch", 11); p.ch(1); p.ch(11); ready(p); p.call("phy_force_rx_gain", 1, 30); F = np.arange(2, 65, 2); O = {}
def scan(n=1024): r = [measure(p, int(f), n) for f in F]; return np.r_[-F[::-1], F] * .15625, np.r_[[abs(x[1]) for x in r][::-1], [abs(x[0]) for x in r]]
try:
    f, z = scan(); print("off: max %.1f median %.1f" % (z.max(), np.median(z)))
    for t in (16, 64, -40, 96, -96):
        with Tone(m, t & 0x3ff, 60): f, v = scan()
        m.cmd("ch", 11); i = int(v.argmax()); O[t] = v.tolist(); im = v[np.abs(f + f[i]).argmin()]; far = abs(f - f[i]) > .8; print(f"tone {t*.078125:+.3f} MHz: peak {f[i]:+.3f}, {db if 0 else 20*np.log10(v[i]):.1f} dB; image {20*np.log10(im/v[i]):.1f} dB; rest at most {20*np.log10(v[far].max()/v[i]):.1f} dB", flush=True)
    with Tone(m, 32, 60):
        for q in range(4):
            frac(p, q); print("fraction", q, {n: round(float(np.median([abs(measure(p, 16, n)[0]) for _ in range(7)])), 1) for n in (512, 1024, 2048, 4096, 8192, 16384)}, flush=True)
        frac(p, 0)
finally: p.call("phy_force_rx_gain", 0, 0); off(p); m.reset()
json.dump(O, open("../captures/exp149.json", "w"))
