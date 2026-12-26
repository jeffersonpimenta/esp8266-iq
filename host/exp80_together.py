"""ESP8266 and HackRF listen at the same time. The ESP8266 (channel 11, hold, 0 Hz) marks gain changes; the HackRF records power per MHz in 25.6 us steps.
usage: exp80_together.py NAME ROUNDS CENTRE_MHZ [...]"""
import sys, threading
from exp79_dc_probe import *
from hackrf import HackRF
FS = 20e6; NF = 128; ST = 4; DT = NF * ST / FS; SEC = 1.6
if __name__ == "__main__":
    name, rounds, bands = sys.argv[1], int(sys.argv[2]), [float(v) for v in sys.argv[3:]]; D = {}; m = Mon()
    with HackRF(fs=FS, bw=20000000) as h:
        for rnd in range(rounds):
            for f in bands:
                m.reset(); m.baud(1500000); m.cmd("ch", 11); time.sleep(.1); m.hold_gain(); res = []
                th = threading.Thread(target=lambda: res.append(m.stream(0, R, 3.2, 8))); th.start(); time.sleep(.45); x = h.rx(f * 1e6, int(SEC * FS), lna=24, vga=20); th.join()
                n = len(x) // (NF * ST); P = np.zeros((n, NF), np.float32); W = np.hanning(NF).astype(np.float32)
                for i in range(0, n, 4096): j = min(n, i + 4096); s = abs(np.fft.fft(x[i * NF * ST:j * NF * ST].reshape(-1, NF) * W, axis=1)) ** 2; P[i:j] = s.reshape(-1, ST, NF).mean(1)
                P = np.fft.fftshift(P, 1); D[f"esp_{f:.0f}_{rnd}"] = res[0][0].astype(np.complex64); D[f"hrf_{f:.0f}_{rnd}"] = P; del x; a0, s, e = events(res[0][0]); print(f, rnd, "events", len(e), "short", sum(len(q) < 5 for q in e), flush=True)
    m.reset(); np.savez(f"../captures/exp80_{name}.npz", **D)
