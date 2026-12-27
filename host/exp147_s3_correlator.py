"""Does the estimator of the ESP32-S3 correlate the received signal with its tone generator? Scan of +/-10 MHz while the ESP8266 sends a tone."""
import json
from s3est import *
from tx import *
p = Peer3(); m = Mon(); m.reset(); m.cmd("ch", 11); p.ch(11); ready(p); F = np.arange(0, 65); O = {}
def scan():
    r = [measure(p, int(f), 8192) for f in F]; f = np.r_[-F[::-1], F]; v = np.r_[[abs(x[1]) for x in r][::-1], [abs(x[0]) for x in r]]; return f * .15625, v
try:
    for name, t in (("off", None), ("+1.25 MHz", 16), ("+5.0 MHz", 64), ("-3.125 MHz", -40), ("off again", None)):
        if t is None: f, v = scan()
        else:
            with Tone(m, t & 0x3ff, 40): f, v = scan()
            m.cmd("ch", 11)
        k = abs(f) > .3; i = np.flatnonzero(k)[v[k].argmax()]; O[name] = [f.tolist(), v.tolist()]; far = k & (abs(f - f[i]) > .5); print(f"{name:12s} peak at {f[i]:+.3f} MHz {v[i]:9.3f}  median {np.median(v[k]):.3f}  next {f[far][v[far].argmax()]:+.3f} MHz {v[far].max():.3f}", flush=True)
finally: off(p); m.reset()
json.dump(O, open("../captures/exp147.json", "w"))
