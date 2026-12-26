"""Same packets, but streamed as I/Q and demodulated on the PC: are packets damaged on the way into the chip, or by the receiver code?
usage: exp65_radio_or_software.py [show]"""
import json, sys
from exp46_chip_fsk import *
msgs = [b"Hello ESP8266, this is a HackRF", b"raw IQ demodulated on the chip", b"packet three: 0123456789"]; CYC = 4354; R = 160e6 / CYC; SPS = R / BD
if "show" not in sys.argv:
    m = Mon(); m.reset(); m.baud(1500000); X = []; late = []
    with HackRF(fs=FS, bw=1750000) as h:
        for i in range(3):
            m.wr(0x600005b8, 0); m.hold_gain(False); h.stop(); m.cmd("ch", 11); h.tx(2462e6 + 1.25e6 - 51e3, 20, wave(msgs)); time.sleep(.1); m.hold_gain(); x, r = m.stream(1.25e6, R, 13, 9); X.append(x); late.append(r[0])
    m.reset(); np.savez_compressed("../captures/exp65.npz", x=np.array(X, np.complex64), late=late)
z = np.load("../captures/exp65.npz"); O = []; print("late reads", z["late"].tolist(), "clipped", int((np.maximum(abs(z["x"].real), abs(z["x"].imag)) > 32000).sum()))
P = []
for x in msgs:
    b = np.unpackbits(np.frombuffer(packet(x), np.uint8)) * 2. - 1; n = int(len(b) * SPS); P.append((b, b[np.minimum((np.arange(n) / SPS).astype(int), len(b) - 1)]))
for run, x in enumerate(z["x"]):
    d = np.angle(x[1:] * np.conj(x[:-1])) * R / 2 / np.pi / DEV; a = abs(x); A = np.median(a[a > np.median(a) / 2]); d = np.where(a[1:] > 0, d, 0); N = len(d); F = np.fft.fft(d, 2 * N)
    for k, (b, t) in enumerate(P):
        c = np.fft.ifft(F * np.conj(np.fft.fft(t - t.mean(), 2 * N))).real[:N - len(t)] / len(t); per = int(sum(len(q[0]) + 40 for q in P) * SPS); s0 = int(c[:per].argmax())
        for j in range(int((N - len(t) - s0) / (sum(len(q[0]) + 40 for q in P) * SPS)) + 1):
            e = int(round(s0 + j * sum(len(q[0]) + 40 for q in P) * SPS)); lo = max(0, e - 20); w = c[lo:e + 20]
            if not len(w): continue
            i = lo + int(w.argmax()); seg = d[i:i + len(t)]; v = np.array([seg[int(q * SPS + 2):int((q + 1) * SPS - 1)].mean() for q in range(len(b))]); off = np.median(v[b > 0]) / 2 + np.median(v[b < 0]) / 2; err = np.flatnonzero((v > off) != (b > 0)); am = a[i:i + len(t)] / A
            am = np.array([am[int(q * SPS):int((q + 1) * SPS)].mean() for q in range(len(b))]); O.append(dict(run=run, msg=k, t=round(i / R, 4), bit_errors=len(err), first=int(err[0]) if len(err) else None, last=int(err[-1]) if len(err) else None, amp_min=round(float(am.min()), 2), amp_max=round(float(am.max()), 2), disturbed=int((abs(am - 1) > .3).sum())))
bad = [o for o in O if o["bit_errors"]]; print(len(O), "packets,", len(bad), "with bit errors,", sum(o["disturbed"] > 0 for o in O), "with amplitude off by 30 % in a symbol")
for o in bad[:25]: print(o)
print("error free but disturbed:", [o for o in O if not o["bit_errors"] and o["disturbed"]][:6])
json.dump(dict(late=z["late"].tolist(), packets=len(O), bad=bad), open("../captures/exp65.json", "w"))
