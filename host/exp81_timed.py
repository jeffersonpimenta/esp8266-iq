"""exp80 with a common clock: PC time of the command to the ESP8266 and of every USB block of the HackRF. Finds the remaining delay by coincidence counts.
usage: exp81_timed.py NAME SAMPLE_RATE ROUNDS CENTRE_MHZ [...]"""
import sys, json, threading, ctypes as C
from exp79_dc_probe import *
from hackrf import HackRF, CB
NF = 128
def rx(h, f, n, lna=24, vga=20):
    """raw int8 samples and arrival time of each block"""
    h.stop(); got = []; tt = []
    def cb(t): tt.append(time.perf_counter()); got.append(np.ctypeslib.as_array(t[0].buf, (t[0].vlen,)).view(np.int8).copy()); return 0
    h._cb = CB(cb); h.freq(f); h.ck(h.l.hackrf_set_lna_gain(h.h, C.c_uint32(lna))); h.ck(h.l.hackrf_set_vga_gain(h.h, C.c_uint32(vga))); h.ck(h.l.hackrf_start_rx(h.h, h._cb, None)); h.mode = "rx"
    while len(got) * 131072 < n: time.sleep(.005)
    h.stop(); k = min(len(got), len(tt)); return np.concatenate(got[:k]), np.array(tt[:k])
def power(b, fs, dt=25.6e-6):
    st = round(dt * fs / NF); n = len(b) // (2 * NF * st); P = np.zeros((n, NF), np.float32); W = np.hanning(NF).astype(np.float32)
    for i in range(0, n, 2048): j = min(n, i + 2048); c = b[i * 2 * NF * st:j * 2 * NF * st].astype(np.float32); P[i:j] = (abs(np.fft.fft((c[0::2] + 1j * c[1::2]).reshape(-1, NF) * W, axis=1)) ** 2).reshape(-1, st, NF).mean(1)
    return np.fft.fftshift(P, 1), NF * st / fs
if __name__ == "__main__":
    name, fs, rounds, bands = sys.argv[1], float(sys.argv[2]), int(sys.argv[3]), [float(v) for v in sys.argv[4:]]; D = {}; m = Mon()
    with HackRF(fs=fs, bw=int(min(20e6, fs * .9))) as h:
        for rnd in range(rounds):
            for f in bands:
                m.reset(); m.baud(1500000); m.cmd("ch", 11); time.sleep(.1); m.hold_gain(); res = []; t0 = []
                w0 = m.s.write
                def wr(b): 
                    if b[:2] == b"n ": t0.append(time.perf_counter())
                    return w0(b)
                m.s.write = wr; th = threading.Thread(target=lambda: res.append(m.stream(0, R, 3.4, 8))); th.start(); time.sleep(.4); b, tt = rx(h, f * 1e6, int(2 * fs)); th.join(); m.s.write = w0
                P, dt = power(b, fs); blk = 131072 / fs; fit = np.polyfit(np.arange(len(tt)), tt, 1); k = f"{f:.0f}_{rnd}"; D["esp_" + k] = res[0][0].astype(np.complex64); D["hrf_" + k] = P; D["meta_" + k] = np.array([f, fs, dt, (np.min(tt - np.arange(len(tt)) * blk) - blk - t0[0])])
                print(k, "blocks", len(tt), "period/expected %.5f" % (fit[0] / blk), "late max ms %.1f" % (1e3 * np.max(tt - tt[0] - np.arange(len(tt)) * blk)), "offset ms %.1f" % (1e3 * D["meta_" + k][3]), "events", len(events(res[0][0])[2]), flush=True)
    m.reset(); np.savez(f"../captures/exp81_{name}.npz", **D)
