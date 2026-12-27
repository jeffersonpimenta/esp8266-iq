"""I/Q in time from the running estimator of the ESP32-S3: which accumulators carry I and Q at 0 Hz, then bursts with a tone of the ESP8266."""
import json
from s3est import *
from tx import *
def burst(p, n=1600, cyc=60):
    """complex samples (differences of the accumulators) and the rate; one pair every cyc CPU cycles"""
    p.wr(T1S3, 1 << 29 | 1 << 18); p.s.reset_input_buffer(); p.s.write(f"q {n} {cyc}\n".encode()); r = p.s.readline().split()
    if r[:1] != [b"BIN"]: raise RuntimeError(r)
    v = np.frombuffer(p.s.read(8 * n), "<u4").reshape(-1, 2); d = np.diff(v, axis=0).astype(np.int32).astype(float); x = d[:, 0] + 1j * d[:, 1]; return x, 240e6 / cyc, int(r[2])
if __name__ == "__main__":
    p = Peer3(); p.reset(); m = Mon(); m.reset(); m.cmd("ch", 11); p.ch(1); p.ch(11); ready(p); p.call("phy_force_rx_gain", 1, 30)
    try:
        with Tone(m, 16, 60):
            A = []
            for _ in range(30): c = p.rd(CT) & 0xfffe0000 | 64 << 2; p.wr(T1S3, 1 << 29 | 1 << 18); p.wr(CT, c); p.wr(CT, c | 1); p.wr(CT, c | 3); A.append(np.array(p.rd(AC, 4), dtype=np.uint32).astype(np.int32))
            print("standard deviation of a, b, c, d at 0 Hz:", np.std(A, 0).round())
        O = []
        for t in (None, 16, -8, 20, 28, -20, None):
            m.cmd("ch", 11)
            if t is None: x, fs, l = burst(p)
            else:
                with Tone(m, t & 0x3ff, 60): x, fs, l = burst(p)
            x = x - x.mean(); S = 20 * np.log10(abs(np.fft.fft(x * np.blackman(len(x)))) + 1e-9); f = np.fft.fftfreq(len(x), 1 / fs); i = int(S.argmax()); im = S[abs(f + f[i]).argmin()]
            print("tone", None if t is None else t * 78.125, "kHz: late", l, "std I %.0f Q %.0f" % (x.real.std(), x.imag.std()), "peak %.1f kHz, over median %.1f dB, image %.1f dB" % (f[i] / 1e3, S[i] - np.median(S), im - S[i]), flush=True); O.append((t, l, float(f[i]), float(S[i] - np.median(S)), float(im - S[i])))
        json.dump(O, open("../captures/exp151.json", "w"))
    finally: p.call("phy_force_rx_gain", 0, 0); off(p); m.reset()
