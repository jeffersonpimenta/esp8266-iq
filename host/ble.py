"""Bluetooth LE advertising: frame synthesis for tests, and a decoder for bursts of complex samples. Addresses are only used to count devices; nothing here prints them."""
import numpy as np
AA = 0x8E89BED6; CHANNEL = {2402: 37, 2426: 38, 2480: 39}
TYPES = {0: "ADV_IND", 1: "ADV_DIRECT_IND", 2: "ADV_NONCONN_IND", 3: "SCAN_REQ", 4: "SCAN_RSP", 5: "CONNECT_IND", 6: "ADV_SCAN_IND", 7: "ADV_EXT_IND"}
bits = lambda b: np.unpackbits(np.frombuffer(bytes(b), np.uint8), bitorder="little")
def whiten(ch, n):
    r = [1] + [ch >> i & 1 for i in range(5, -1, -1)]; o = np.empty(n, np.uint8)
    for i in range(n): b = r[6]; o[i] = b; r = [b] + r[:6]; r[4] ^= b
    return o
def crc24(d, init=0x555555):
    """register after the bits d (first sent first); the result as the 24 bits in the order sent"""
    c = init
    for b in d: f = (c >> 23 & 1) ^ int(b); c = c << 1 & 0xffffff; c ^= 0x65B if f else 0
    return np.array([c >> i & 1 for i in range(23, -1, -1)], np.uint8)
def frame(pdu, ch): d = bits(pdu); x = np.r_[d, crc24(d)] ^ whiten(ch, len(d) + 24); return np.r_[bits([0xAA]), bits(AA.to_bytes(4, "little")), x]
def modulate(b, fs, dev=250e3, up=16):
    s = np.repeat(2. * b - 1, up); g = np.exp(-.5 * (np.arange(-up, up + 1) / up / .265) ** 2); s = np.convolve(s, g / g.sum(), "same"); ph = 2 * np.pi * dev * np.cumsum(s) / (1e6 * up); t = np.arange(0, len(b) / 1e6, 1 / fs); return np.exp(1j * np.interp(t, np.arange(len(ph)) / 1e6 / up, ph))
def decode(x, fs, ch, tries=6):
    """packets in the burst: list of dict(type, pdu, crc, start us, cfo Hz, dev Hz)"""
    n = len(x); up = 16e6 / fs; t = np.arange(int(n * up)) / up; X = np.fft.fft(x); f = np.fft.fftfreq(n, 1 / fs); X[abs(f) > 1.0e6] = 0; y = np.fft.ifft(X)
    y = np.interp(t, np.arange(n), y.real) + 1j * np.interp(t, np.arange(n), y.imag); d = np.angle(y[8:] * y[:-8].conj()) / (2 * np.pi * 8 / 16e6); d = np.convolve(d, np.ones(8) / 8, "same")
    s = 2. * np.r_[bits([0xAA]), bits(AA.to_bytes(4, "little"))] - 1; m = len(s); N = len(d) - 16 * m
    if N < 1: return []
    W = np.lib.stride_tricks.as_strided(d, (N, m), (d.strides[0], 16 * d.strides[0])); mu = W.mean(1); s0 = s - s.mean(); c = W @ s0 / m / s0.var(); q = c * s0.std() / (W.std(1) + 1e-9); o = []; q = q.copy()
    for _ in range(tries):
        i = int(q.argmax())
        if q[i] < .75: break
        q[max(0, i - 200):i + 200] = 0; off = float(mu[i] - c[i] * s.mean()); k = np.arange(i + 16 * m, len(d), 16); b = (d[k] > off).astype(np.uint8); w = b ^ whiten(ch, len(b))
        if len(w) < 40: continue
        h = np.packbits(w[:16], bitorder="little"); L = int(h[1]) & 0x3f if ch < 37 else int(h[1]); e = 16 + 8 * L
        if len(w) < e + 24: o.append(dict(type=TYPES.get(int(h[0]) & 15, "?"), len=L, crc=None, start=i / 16, cfo=off, dev=float(c[i]), score=float(W[i].std()))); continue
        o.append(dict(type=TYPES.get(int(h[0]) & 15, "?"), len=L, pdu=np.packbits(w[:e], bitorder="little").tobytes(), crc=bool((crc24(w[:e]) == w[e:e + 24]).all()), start=i / 16, cfo=off, dev=float(c[i])))
    return o
if __name__ == "__main__":
    r = np.random.default_rng(1); ok = {}
    for snr in (30, 15, 10, 6):
        g = 0
        for k in range(40):
            pdu = bytes([0, 6 + 20]) + r.bytes(26); b = modulate(frame(pdu, 38), 3.2e6) * np.exp(2j * np.pi * 4e4 * np.arange(1) ); x = np.r_[np.zeros(300), b, np.zeros(300)]; x = x * np.exp(2j * np.pi * 4e4 / 3.2e6 * np.arange(len(x))) + (r.normal(size=len(x)) + 1j * r.normal(size=len(x))) * 10 ** (-snr / 20) / 2 ** .5; D = decode(x, 3.2e6, 38); g += any(z["crc"] and z["pdu"] == pdu for z in D)
        ok[snr] = g
    print("synthetic packets decoded of 40, by SNR in 3.2 MHz:", ok); print("wrong channel:", sum(any(z["crc"] for z in decode(x, 3.2e6, 37)) for _ in range(5)))
