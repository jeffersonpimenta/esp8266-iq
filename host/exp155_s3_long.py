"""Is the stream of the ESP32-S3 really continuous? Long runs with a steady tone about 46 kHz off the centre: one missing sample is a phase step of 2 pi 46 kHz / rate."""
import json
from s3stream import *
from tx import *
p = Peer3(); p.reset(); m = Mon(); m.reset(); m.cmd("ch", 11); p.ch(1); p.ch(11); ready(p); p.call("phy_force_rx_gain", 1, 30); O = []
try:
    with Tone(m, 16, 60):
        frac(p, 2)
        for fs, sh, T in ((100000, 7, 20.), (170000, 7, 20.), (200000, 7, 3.)):
            t0 = time.time()
            try: x, r, e = stream(p, 7, fs, T, sh)
            except Exception as q: print(fs, repr(q)[:200], flush=True); time.sleep(1); p.s.reset_input_buffer(); O.append(dict(fs=fs, failed=repr(q)[:200])); continue
            wall = time.time() - t0; f, S = psd(x, r, 8192); i = int(S.argmax()); d = np.angle(x[1:] * x[:-1].conj() * np.exp(-2j * np.pi * f[i] / r)); one = abs(np.angle(np.exp(2j * np.pi * f[i] / r)))
            # phase before and after each sample, averages of 8: a lost sample stays as a step, noise does not
            y = x * np.exp(-2j * np.pi * f[i] / r * np.arange(len(x))); c = np.convolve(y, np.ones(8), "valid"); st = np.abs(np.angle(c[8:] * c[:-8].conj()))
            o = dict(fs=fs, seconds=T, wall=round(wall, 2), peak_khz=round(f[i] / 1e3, 2), step_if_lost=round(float(one), 2), largest_step=round(float(st.max()), 2), over_half=int((st > one / 2).sum()), rms_step=round(float(d.std()), 3), level=round(float(abs(x).mean())), **e); O.append(o); print(o, flush=True)
            if T > 10:                                                          # control: drop one sample on purpose
                k = len(x) // 2; z = np.delete(x, k); y = z * np.exp(-2j * np.pi * f[i] / r * np.arange(len(z))); c = np.convolve(y, np.ones(8), "valid"); s2 = np.abs(np.angle(c[8:] * c[:-8].conj())); print("   control, one sample removed: largest step near it %.2f, over half %d" % (s2[k - 30:k + 30].max(), (s2 > one / 2).sum()), flush=True)
        frac(p, 0)
finally: p.call("phy_force_rx_gain", 0, 0); off(p); m.reset()
json.dump(O, open("../captures/exp155.json", "w"))
