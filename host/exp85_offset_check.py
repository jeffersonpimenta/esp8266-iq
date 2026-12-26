"""Check the carrier offset at 0x60009800 against the HackRF: the square of a 1 Mb/s beacon (BPSK) has a line at twice its carrier offset. No data is demodulated.
Second part: the ESP8266 against the HackRF, from a HackRF carrier received by the ESP8266."""
import json, collections
from rfmon import *
from hackrf import HackRF
from wifilog import frames
FS = 20e6; m = Mon(); O = {}
with HackRF(fs=FS, bw=20000000) as h:
    A = []
    for _ in range(4):
        x = h.rx(2422e6, int(.4 * FS), lna=16, vga=10); x -= x.mean(); p = (abs(x[:len(x) // 2000 * 2000]) ** 2).reshape(-1, 2000).mean(1); k = np.flatnonzero(p > 8 * np.percentile(p, 20)); e = np.split(k, np.flatnonzero(np.diff(k) > 2) + 1) if len(k) else []; print("  lengths x 0.1 ms", sorted([len(v) for v in e if len(v) > 5]), "level range dB", round(float(10 * np.log10(p.max() / np.percentile(p, 20))), 1), "max", round(float(abs(x).max()), 2))
        for q in e:
            if not 27 <= len(q) <= 36: continue                               # 2.7 to 3.6 ms: the two beacons
            y = x[(q[0] + 2) * 2000:(q[-1] - 1) * 2000] ** 2; N = 1 << 19; S = abs(np.fft.fft(y * np.hanning(len(y)), N)); f = np.fft.fftfreq(N, 1 / FS); w = abs(f) < 3e5; i = int(np.argmax(np.where(w, S, 0))); A.append((float(f[i] / 2), float(20 * np.log10(S[i] / np.median(S[w])))))
    print("beacon carrier against the HackRF, Hz (line over median, dB):", [(round(a), round(b, 1)) for a, b in A], flush=True); 
    m.reset(); h.stop(); h.tx(2423.25e6 - 50e3, 34); m.cmd("ch", 3); time.sleep(.2); m.hold_gain(); x, _ = m.stream(1.25e6, 20000, 1, 10); F = np.fft.fftfreq(len(x), 1 / 20000); c = float(F[abs(np.fft.fft(x)).argmax()]); esp = 50e3 - c                                      # carrier seen at c: HackRF - ESP
m.reset(); m.cmd("ch", 3); L = []; frames(m); t = time.time()
while time.time() - t < 8:
    v = m.rd(0x60009800); k = frames(m)[0]
    if k and k[-1][3] == 0x80 and k[-1][2] > -65: L.append(((v >> 8 & 255) ^ 128) - 128)
m.reset(); ap = float(np.median([a for a, b in A if b > 15])); O = dict(beacons=A, ap_minus_hackrf=ap, stream_hz=c, hackrf_minus_esp_if_stream_positive=float(esp), codes=collections.Counter(L).most_common(6), code_mean=float(np.mean([v for v in L if 5 < v < 30]))); print(O["codes"], "mean code", O["code_mean"], "=> kHz with 107/64:", O["code_mean"] * 107 / 64); print("AP - HackRF %.1f kHz | HackRF carrier (sent 50 kHz low) seen by ESP at %.1f kHz => HackRF - ESP = %.1f kHz | AP - ESP = %.1f kHz" % (ap / 1e3, c / 1e3, (c + 50e3) / 1e3, (ap + c + 50e3) / 1e3))
json.dump(O, open("../captures/exp85.json", "w"))
