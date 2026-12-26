"""Packets framed and sent by the ESP8266, 2-FSK with +/-5 kHz from a generator with 78 kHz steps; demodulated from a HackRF recording."""
import json, threading
from tx import *
from exp46_chip_fsk import crc
from hackrf import HackRF
FS, FC, F = 2e6, 2438.0e6, 1.27e6                    # F is not a multiple of 78.125 kHz
def demod(x):
    t = np.arange(len(x)); y = x * np.exp(-2j * np.pi * (2437e6 + F - 50e3 - FC) / FS * t); y = y[:len(y) // 50 * 50].reshape(-1, 50).mean(1)
    d = np.r_[0, np.angle(y[1:] * np.conj(y[:-1]))]; S = np.convolve(d, np.ones(10), "full")[:len(d)]; A = np.convolve(d, np.ones(160), "full")[:len(d)] / 16; out = []; n = 400; sy = [int(b) for b in f"{0xAAAA2DD4:032b}"]
    while n < len(d) - 400:
        b = S[n - 310:n + 1:10] > A[n]
        if (b != sy).sum() <= 1:
            q = n + 13; g = lambda k: bytes(np.packbits(S[q:q + 80 * k:10][:8 * k] > A[n])); L = g(1)[0]; p = g(L + 3)
            dev = S[q:q + 80 * (L + 3):10] / 10 / 2 / np.pi * FS / 50; out.append((len(p) == L + 3 and crc(p[:L + 1]) == int.from_bytes(p[L + 1:L + 3], "big"), p[1:L + 1], float(np.median(abs(dev - np.median(A[n]) / 10 / 2 / np.pi * FS / 50))), float(abs(y[q:q + 400]).mean()))); n = q + 80 * (L + 3) if out[-1][0] else n + 20
        n += 1
    return out
if __name__ == "__main__":
    m = Mon(); print(m.ping()); m.reset(); m.cmd("ch", 6); T = [f"ESP8266 packet number {i:02d}".encode() for i in range(20)]
    def go():
        time.sleep(.2)
        for t in T: m.send_packet(t, F)
    with HackRF(fs=FS, bw=1750000) as h:
        with Tone(m, 16, 48, 0): m.wr(T1, 0); th = threading.Thread(target=go); th.start(); x = h.rx(FC, int(3.2 * FS), lna=16, vga=20); th.join()
        z = h.rx(FC, int(.5 * FS), lna=16, vga=20)
    r = demod(x); ok = [t for g, t, *_ in r if g]; O = dict(sent=len(T), good=len(ok), text_ok=sum(t in T for t in ok), distinct=len(set(ok)), bad=len(r) - len(ok), off=len(demod(z)), dev_hz=float(np.median([v[2] for v in r])) if r else None); print(O, ok[:2]); json.dump(O, open("../captures/exp48.json", "w"))
