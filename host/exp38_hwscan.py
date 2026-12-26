"""Integrator bandwidth (gives its sample rate) and a full scan with a carrier outside the +/-2.86 MHz of the raw captures."""
from hwscan import *
m = Mon(); m.reset(); m.cmd("ch", 6); O = {}
with HackRF() as h:
    h.tx(2438.25e6 - 51.5e3, 35); time.sleep(.2); m.hold_gain()
    for n in (4096, 16384):
        g = np.arange(-30, 31, 1.) * (1 if n == 4096 else .25); y = []
        for u in g: h.freq(2438.25e6 - 51.5e3 + u * 1e3); time.sleep(.012); y.append(bin_power(m, 16, n))
        O[f"bw{n}"] = [g.tolist(), y]; print("len", n, "offset kHz: dB", {float(a): round(float(b - max(y)), 1) for a, b in zip(g, y)}, flush=True)
    w = np.arange(-160, 161, 2)
    for f in (6.25e6, -5e6, None):
        if f: h.freq(2437e6 + f - 51.5e3)
        else: h.stop()
        time.sleep(.05); t = time.time(); y = scan(m, w); O[f"scan {f}"] = [w.tolist(), y.tolist()]; o = y.argsort()[::-1][:6]
        print("carrier", f, "top (MHz, dB)", [(float(w[i]) * .078125, round(float(y[i]), 1)) for i in o], "median", round(float(np.median(y)), 1), f"{(time.time()-t)/len(w)*1e3:.1f} ms/bin", flush=True)
json.dump(O, open("../captures/exp38.json", "w")); m.reset()
