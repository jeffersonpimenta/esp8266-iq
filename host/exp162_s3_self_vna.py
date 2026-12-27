"""The ESP32-S3 as its own network analyser in the clean loopback: linearity against the attenuator, control without the loopback bit, response over +/-20 MHz on three channels, two setups each."""
import json
from s3loop import *
p = Peer3(); p.reset(); O = {}
try:
    for loop in (1, 0):
        w, l = clean(p, 11, loop); r = {}
        for a in (0, 10, 20, 30, 40, 60, 80, 100, 120):
            z = np.array([one(p, 16, a) for _ in range(7)]); r[a] = [round(float(db(abs(z[:, 0]).mean())), 2), round(float(z[:, 0].std() / abs(z[:, 0]).mean() * 100), 2), round(float(db(abs(z[:, 1]).mean()) - db(abs(z[:, 0]).mean())), 1), round(float(np.angle(z[:, 0].mean())), 3)]
        O[f"loop{loop}"] = r; print("loop", loop, "left", np.round(l, 1), "[dB, spread %, image dB, phase]", r, flush=True)
    F = [f for f in range(-128, 129, 8) if f]
    for ch in (1, 6, 11):
        H = []
        for rep in range(2):
            clean(p, ch); m = lambda f: np.mean([one(p, abs(f), 40)[0] if f > 0 else one(p, f, 40)[0] for _ in range(2)]); H.append([m(f) for f in F])
        H = np.array(H); f = np.array(F) * 156250.; d = H[1] / H[0]; L = db(H[0])
        t = np.arange(-2e-7, 2e-6, 2e-9); k = abs(f) < 9e6; D = [abs((H[0][k] / abs(H[0][k]) * np.exp(2j * np.pi * f[k] * u)).mean()) for u in t]; u = t[int(np.argmax(D))]
        O[f"ch{ch}"] = [[[z.real, z.imag] for z in h] for h in H]; print("ch", ch, "dB at MHz", {round(a / 1e6, 1): round(float(b), 1) for a, b in list(zip(f, L))[::2]}, "| within 9 MHz: ripple %.2f dB rms, delay %.0f ns (fit %.3f) | two setups: %.3f dB, %.3f rad" % (L[k].std(), u * 1e9, max(D), db(d)[k].std(), np.angle(d[k] * d[k].mean().conj()).std()), flush=True)
finally: end(p); p.reset()
json.dump(O, open("../captures/exp162.json", "w"))
