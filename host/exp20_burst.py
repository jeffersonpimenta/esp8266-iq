"""Half-word 7+7 bit bursts against 10+10 bit captures: SNR, continuity of the carrier phase, rate."""
import json
from rfmon import *
from hackrf import HackRF
def ana(x, fs, full):
    f, S = spec(x * 512 / full, fs); k = S.argmax(); t = np.arange(len(x)) / fs; y = (x - x.mean()) * np.exp(-2j * np.pi * f[k] * t)
    B = 256; p = np.unwrap(np.angle(y[:len(y) // B * B].reshape(-1, B).mean(1))); i = np.arange(len(p)); r = np.degrees(p - np.polyval(np.polyfit(i, p, 1), i))
    return dict(n=len(x), fs=fs, ms=1e3 * len(x) / fs, peak=float(f[k]), dbfs=float(S[k]), snr=float(S[k] - np.median(S)), step=float(abs(np.diff(r)).max()))
if __name__ == "__main__":
    m = Mon(); m.reset(); m.cmd("ch", 6); print(m.ping()); R = []
    with HackRF() as h:
        h.tx(2438e6, gain=35); time.sleep(.2); m.hold_gain()
        for _ in range(4):
            d, fs = m.cap(ADC, 7168); a = ana(iq(d), fs, 512); x, fs = m.burst(); b = ana(x, fs, 64); R += [a, b]
            for n, q in (("10 bit", a), (" 7 bit", b)): print(n, {k: round(v, 3) if abs(v) < 1e4 else round(v) for k, v in q.items()}, flush=True)
        h.stop(); print("off", ana(*m.burst(), 64)["dbfs"])
    json.dump(R, open("../captures/exp20.json", "w"))
