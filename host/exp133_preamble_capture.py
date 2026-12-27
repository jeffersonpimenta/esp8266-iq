"""Raw I/Q of the ESP8266 while the ESP32 sends OFDM frames: captures that start when the AGC reacts, for a channel estimate from the preamble."""
import sys
from peer import *
from rfmon import *
def grab(m, p, count, n=512):
    X = []; fs = 0
    for _ in range(count):
        p.s.reset_input_buffer(); p.s.write(b"t 6 4000 11 100\n"); r = m.triggered(n, 60); p.s.readline()
        if r is None: continue
        X.append(iq(r[0])); fs = r[1]
    return np.array(X), fs
if __name__ == "__main__":
    ch = int(sys.argv[1]); p = Peer(); m = Mon(); m.reset(); m.cmd("ch", ch); p.ch(ch); X, fs = grab(m, p, 150); m.reset(); np.savez_compressed(f"../captures/exp133_{ch}.npz", x=X, fs=fs)
    a = abs(X - np.median(X, 1, keepdims=True)); print("captures", X.shape, "fs %.4f MSa/s" % (fs / 1e6)); print("mean level per 16 samples", a.mean(0).reshape(-1, 16).mean(1).round().astype(int))
