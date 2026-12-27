"""The ESP32-S3 in loopback as its own network analyser: linearity, repeatability, image, response over +/-20 MHz on three channels, settling of a setting, and whether the ESP8266 hears the tone."""
import json
from exp157_s3_loopback import *
db = lambda v: 20 * np.log10(abs(v) + 1e-9)
def start(p, ch, words=(0x7f, 0x184, 0x3f), loop=1): p.ch(1 if ch != 1 else 6); p.ch(ch); ready(p); p.call(DEBUG); p.call(LOOPEN, loop); p.call(LOOPGAIN, *words); p.call("start_tx_tone_step", 1, 16, 60, 0, 0, 0, 0, 0)
if __name__ == "__main__":
    p = Peer3(); p.reset(); O = {}
    try:
        start(p, 11); r = {}
        for a in (0, 20, 40, 60, 80, 100, 120, 127):
            z = np.array([one(p, 16, a) for _ in range(9)]); r[a] = [round(float(db(z[:, 0].mean())), 1), round(float(z[:, 0].std() / abs(z[:, 0].mean()) * 100), 2), round(float(db(z[:, 1].mean()) - db(z[:, 0].mean())), 1)]
        O["att"] = r; print("attenuation: [level dB, spread %, image dB]", r, flush=True)
        F = [f for f in range(-120, 121, 8) if f]
        for ch in (1, 6, 11):
            H = []
            for rep in range(2): start(p, ch); H.append([one(p, abs(f), 80)[0] if f > 0 else one(p, f, 80)[0] for f in F])
            H = np.array(H); L = db(H[0]); d = H[1] / H[0]; O[f"ch{ch}"] = [[[z.real, z.imag] for z in h] for h in H]
            ph = np.unwrap(np.angle(H[0])); print("ch", ch, "level dB at MHz:", {round(f * .15625, 1): round(float(l), 1) for f, l in list(zip(F, L))[::3]}, "| two setups: level %.2f dB, phase %.2f rad rms" % (db(d).std(), np.angle(d * d.mean().conj()).std()), flush=True)
        for words in ((0x7f, 0x184, 0x3f), (0x7f, 0x184, 0x3f), (0, 0x184, 0x3f), (0x1ff, 0x184, 0x3f), (0x7f, 0x180, 0x3f), (0x7f, 0, 0x3f), (0, 0, 0)): start(p, 11, words); print("words", [hex(w) for w in words], [round(float(db(one(p, 16, 80)[0])), 1) for _ in range(3)], flush=True)
        for bit in range(9): start(p, 11, (0x7f, 1 << bit, 0x3f)); print("rx bit", bit, round(float(db(one(p, 16, 80)[0])), 1), end="; ")
        print()
    finally: end(p); p.reset()
    json.dump(O, open("../captures/exp158.json", "w"))
