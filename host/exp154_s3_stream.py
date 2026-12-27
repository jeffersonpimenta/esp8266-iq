"""First test of the continuous receiver of the ESP32-S3: a steady tone of the ESP8266, rates from 25 to 200 kSa/s."""
import sys
from s3stream import *
from tx import *
if __name__ == "__main__":
    p = Peer3(); p.reset(); m = Mon(); m.reset(); m.cmd("ch", 11); p.ch(1); p.ch(11); ready(p); p.call("phy_force_rx_gain", 1, 20)
    try:
        with Tone(m, 16, 60):
            frac(p, 3)                                                         # 7.75 steps = 1210.9 kHz, about 7 kHz below the tone
            for g, fs, sh in ((40, 25000, 9), (40, 50000, 8), (40, 100000, 7), (40, 125000, 7), (40, 150000, 6), (40, 170000, 6)):
                p.call("phy_force_rx_gain", 1, g)
                for fix in (True,) if fs != 50000 else (False, True):
                    try: x, r, e = stream(p, 7, fs, 1., sh, fix)
                    except Exception as q: print(fs, repr(q)[:150]); time.sleep(1); p.s.reset_input_buffer(); continue
                    f, S = psd(x, r, 4096); i = int(S.argmax()); t = np.arange(len(x)) / r; y = x * np.exp(-2j * np.pi * f[i] * t); w = max(1, int(r / 5000)); y = np.convolve(y, np.ones(w) / w, "valid")[::w]; ph = np.unwrap(np.angle(y)); a = abs(y); k = e["k"]
                    print(fs, "fix" if fix else "raw", {b: v for b, v in e.items() if b != "samples"}, "peak %.2f kHz" % (f[i] / 1e3), "level", round(float(abs(x).mean())), "floor %.1f dB" % (np.median(S) - S[i]), "| in 5 kHz: amplitude spread %.1f %%, largest phase step %.2f rad" % (100 * a.std() / a.mean(), abs(np.diff(ph)).max()), "| first after restart / others %.3f" % (abs(x[k::k]).mean() / abs(np.delete(x, np.s_[::k])).mean()), flush=True)
            frac(p, 0)
    finally: p.call("phy_force_rx_gain", 0, 0); off(p); m.reset()
