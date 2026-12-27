"""Data over the continuous receiver of the ESP32-S3: the ESP8266 sends 100000 random bits as 2-FSK without a pause (command m), the S3 streams I/Q for the whole time. No SDR."""
import json, threading
from s3stream import *
from tx import *
BAUD, FS = 20000, 170000
def send(m, base, bits, out):
    """feeds the stream of the ESP8266: 512 bytes for each R"""
    b = bits.astype(np.uint8).tobytes(); n = 0; m.s.timeout = 3; m.s.write(f"m {base:#x} {160000000 // BAUD} {len(b)}\n".encode()); r = b""
    while True:
        c = m.s.read(1)
        if c == b"R":
            if n < len(b): m.s.write(b[n:n + 512]); n += 512
        elif c == b"\n":
            if r.startswith(b"OK") or r.startswith(b"ERR"): break
            r = b""
        elif not c: r = b"timeout " + r; break
        else: r += c
    out.append(r.decode())
def receive(x, fs, bits, baud=BAUD):
    """discriminator, blind symbol timing per 1000 bits, one alignment for the whole message; returns errors, symbol of the first bit, clock error in ppm"""
    d = np.angle(x[1:] * x[:-1].conj()); T = fs / baud; C = np.r_[0, np.cumsum(d - DC)]
    
    def at(t): t = np.clip(t, 0, len(C) - 2); j = t.astype(int); return C[j] + (t - j) * (C[j + 1] - C[j])
    I = lambda t: at(t + T * .85) - at(t + T * .15)
    nsym = int(len(d) / T) - 2; tau = 0.; soft = []; taus = []
    for s in range(0, nsym, 1000):
        k = np.arange(s, min(s + 1000, nsym)); cand = tau + np.arange(-.5, .5, .05) * T if s == 0 else tau + np.arange(-.1, .101, .02) * T
        tau = cand[int(np.argmax([abs(I(k * T + c)).mean() for c in cand]))]; soft.append(I(k * T + tau)); taus.append(tau)
    taus = np.array(taus) / T; s = np.sign(np.concatenate(soft)); ref = 2. * bits - 1; h = ref[:2000]; c = np.correlate(s[:len(s) - len(ref) + 2000], h, "valid"); i = int(c.argmax()); got = s[i:i + len(ref)]
    return dict(errors=int((got != ref[:len(got)]).sum()), n=len(got), start=i, corr=round(float(c[i] / 2000), 3), at=np.flatnonzero(got != ref[:len(got)])[:20].tolist(), drift_ppm=round(float((taus[-1] - taus[10]) / (len(taus) - 11) / 1000 * 1e6), 1)), got, taus
if __name__ == "__main__":
    p = Peer3(); p.reset(); m = Mon(); m.reset(); m.cmd("ch", 11); p.ch(1); p.ch(11); ready(p); p.call("phy_force_rx_gain", 1, 30); O = []
    try:
        for rnd in range(4):
            t0 = time.time()
            bits = np.random.default_rng(560 + rnd).integers(0, 2, 100000)
            with Tone(m, 16, 60):
                base = m.rd(0x600005b8); out = []; th = threading.Thread(target=lambda: (time.sleep(.3), send(m, base, bits, out))); th.start()
                try: x, r, e = stream(p, 8, FS, 6.2, 7)
                finally: th.join()
            m.cmd("ch", 11); f, S = psd(x, r, 1024); on = S > S.max() - 10; DC = 2 * np.pi * (f[on].min() + f[on].max()) / 2 / r
            q, got, taus = receive(x, r, bits); bad = np.random.default_rng(1).integers(0, 2, 100000) * 2 - 1; q.update(wrong_bits=round(float((got != bad[:len(got)]).mean()), 3), sender=out, took=round(time.time() - t0, 1), band=[round(float(v) / 1e3, 1) for v in (f[on].min(), f[on].max())], **{k: v for k, v in e.items()}); O.append(q); print(q, flush=True)
    finally: p.call("phy_force_rx_gain", 0, 0); off(p); m.reset()
    json.dump(O, open("../captures/exp156.json", "w"), default=float); np.save("../captures/exp156_last.npy", x)
