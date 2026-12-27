"""IEEE 802.15.4 at 2.4 GHz (Zigbee, Thread): O-QPSK frame synthesis and a decoder for bursts of complex samples."""
import numpy as np
C0 = np.array([int(c) for c in "11011001110000110101001000101110"]); CH = [np.roll(C0, 4 * k) for k in range(8)]; CH += [c ^ (np.arange(32) & 1) for c in CH]
def crc16(b):
    c = 0
    for x in b:
        c ^= x
        for _ in range(8): c = c >> 1 ^ (0x8408 if c & 1 else 0)
    return c
def frame(psdu): c = crc16(psdu); b = bytes([0, 0, 0, 0, 0xA7, len(psdu) + 2]) + bytes(psdu) + bytes([c & 255, c >> 8]); return [n for x in b for n in (x & 15, x >> 4)]
def modulate(sym, fs):
    c = 2. * np.concatenate([CH[s] for s in sym]) - 1; n = int((len(c) + 1) * .5e-6 * fs); t = np.arange(n) / fs / 1e-6; i = np.floor(t).astype(int); q = np.floor(t - .5).astype(int); I = np.r_[c[0::2], 0]; Q = np.r_[c[1::2], 0]
    return np.where(i < len(I), I[np.minimum(i, len(I) - 1)], 0) * np.sin(np.pi * (t - i)) + 1j * np.where(q >= 0, Q[np.clip(q, 0, len(Q) - 1)], 0) * np.sin(np.pi * (t - .5 - q))
UP = 12e6; NS = 192; _s = lambda k: modulate([k, k, k], UP)[NS:2 * NS]; REF = np.array([_s(k) for k in range(16)]); REF[:, :6] = 0; REF /= np.sqrt((abs(REF) ** 2).sum(1))[:, None]
def decode(x, fs, need=.6):
    """best preamble of the burst: dict(score, cfo, start us, sfd, len, psdu, crc)"""
    n = len(x); m = int(n * UP / fs); X = np.fft.fft(x); f = np.fft.fftfreq(n, 1 / fs); X[abs(f) > 1.3e6] = 0; Y = np.zeros(m, complex); h = n // 2; Y[:h] = X[:h]; Y[-h:] = X[-h:]; y = np.fft.ifft(Y) * m / n; t = np.arange(m) / UP
    N = 1 << int(np.ceil(np.log2(m + NS))); F = np.fft.fft(y, N); g = np.fft.fftfreq(N, 1 / UP); E = np.convolve(abs(y) ** 2, np.ones(NS), "full")[NS - 1:NS - 1 + m]; best = (0,)
    for cfo in np.arange(-90e3, 91e3, 15e3):
        r = REF[0] * np.exp(2j * np.pi * cfo * np.arange(NS) / UP); c = np.fft.ifft(F * np.fft.fft(r, N).conj())[:m]; k = m - 5 * NS
        if k < 1: return dict(score=0.)
        s = sum(abs(c[j * NS:j * NS + k]) for j in range(5)) / np.sqrt(sum(E[j * NS:j * NS + k] for j in range(5)) * 5 + 1e-9); i = int(s.argmax())
        if s[i] > best[0]: d = sum(c[i + (j + 1) * NS] * np.conj(c[i + j * NS]) for j in range(4)); best = (float(s[i]), cfo, i, d)
    if best[0] < need: return dict(score=best[0])
    s, cfo, i, d = best; e = np.angle(d) / 2 / np.pi / 16e-6; cfo = cfo + (e - cfo + 31250) % 62500 - 31250; z = y * np.exp(-2j * np.pi * cfo * t); k = (m - i) // NS; W = z[i:i + k * NS].reshape(k, NS); a = abs(W @ REF.conj().T); S = a.argmax(1); q = a.max(1) / np.sqrt((abs(W) ** 2).sum(1) + 1e-9); o = dict(score=s, cfo=float(cfo), start=i / 12)
    for j in range(2, min(12, k - 3)):
        if S[j] == 7 and S[j + 1] == 10:
            b = [int(S[u]) | int(S[u + 1]) << 4 for u in range(j + 2, k - 1, 2)]; L = b[0] & 127; o.update(sfd=True, len=L, quality=round(float(q[j + 2:j + 4 + 2 * L].mean()), 3))
            if len(b) >= L + 1 and L > 2: p = bytes(b[1:L + 1]); o.update(psdu=p[:-2], crc=crc16(p[:-2]) == p[-2] | p[-1] << 8)
            break
    return o
if __name__ == "__main__":
    assert crc16(b"123456789") == 0x2189; r = np.random.default_rng(1); ok = {}; sc = []
    for snr in (20, 10, 5, 2, 0):
        g = 0
        for k in range(15):
            d = r.bytes(12); x = modulate(frame(d), 3e6); x = np.r_[np.zeros(400), x, np.zeros(400)] * np.exp(2j * np.pi * 47e3 / 3e6 * np.arange(len(x) + 800)); x = x + (r.normal(size=len(x)) + 1j * r.normal(size=len(x))) * 10 ** (-snr / 20) / 2 ** .5; z = decode(x, 3e6, .3); g += bool(z.get("crc")) and z["psdu"] == d
        ok[snr] = g
    for k in range(15): sc.append(decode(r.normal(size=4800) + 1j * r.normal(size=4800), 3e6, .9)["score"])
    print("synthetic frames of 15, by SNR in 3 MHz:", ok, "| score of noise at most %.2f" % max(sc))
