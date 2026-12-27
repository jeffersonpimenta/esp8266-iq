"""Channel estimate (52 carriers) on the ESP8266 from raw I/Q of the long training field. Each frame has only 46 samples for 52 unknowns, but the
sampling grid falls differently in every frame, so frames are pooled: time, frequency and complex gain per frame, one common channel."""
import numpy as np, preamble as P
from exp135_show import bursts
U = P.L != 0
def segments(X):
    """(times relative to T1, samples) of every frame with a clear training field"""
    S = []
    for x in X:
        for a, n in bursts(x):
            if a < 40: continue
            y = x[a - 20:a + 200]; t1, c, far = P.find(y, 0, t0=8e-6, t1=20e-6, step=50e-9)
            if c < .6: continue
            t = np.arange(len(y)) / P.FS; s = (t >= t1 - 1.2e-6) & (t < t1 + 6.3e-6); S.append((t[s] - t1, y[s] - np.median(x)))
    return prepare(S)
def rows(X, cfo=30e3, least=.6):
    """the same from the output of command v (exp137.preambles); also the indices of the frames kept"""
    S, k = [], []
    for i, y in enumerate(X):
        t1, c, far = P.find(y, cfo, t0=8.5e-6, t1=12.5e-6, step=50e-9)
        if c < least: continue
        t = np.arange(len(y)) / P.FS; s = (t >= t1 - 1.2e-6) & (t < t1 + 6.3e-6); S.append((t[s] - t1, y[s] - y.mean())); k.append(i)
    return prepare(S), k
W = 2 * np.pi * P.DF * P.K[U]
def prepare(S): return [(t, y, P.basis(t)[:, U]) for t, y in S]
def solve(H, s, p, n=4):
    """Gauss-Newton for time, frequency offset, complex gain and DC of one frame; returns (time, offset), gain, DC, normalised correlation"""
    t, y, B = s; tau, f = p; one = np.ones(len(t))
    for i in range(n + 1):
        c = np.exp(-1j * W * tau) * H; r = np.exp(2j * np.pi * f * t); m = (B @ c) * r; (g, d), *_ = np.linalg.lstsq(np.c_[m, one], y, rcond=None)
        if i == n: break
        J = np.c_[m, 1j * m, 1e-8 * g * (B @ (-1j * W * c)) * r, 1e3 * g * 2j * np.pi * t * m, one, 1j * one]; e = y - g * m - d
        q, *_ = np.linalg.lstsq(np.r_[J.real, J.imag], np.r_[e.real, e.imag], rcond=None); tau += np.clip(q[2], -5, 5) * 1e-8; f += np.clip(q[3], -20, 20) * 1e3
    z = y - d; return (tau, f), g, d, abs(np.vdot(m, z)) / np.linalg.norm(m) / np.linalg.norm(z)
def estimate(S, rounds=5, ridge=.02, start=None):
    """common channel of the prepared frames, and (time, offset) of each"""
    H = np.ones(52, complex) if start is None else start; p = [(0., 30e3)] * len(S)
    for _ in range(rounds):
        n = np.zeros((52, 52), complex); b = np.zeros(52, complex)
        for i, s in enumerate(S):
            p[i], g, d, _ = solve(H, s, p[i], 2); A = s[2] * np.exp(-1j * W * p[i][0]) * np.exp(2j * np.pi * p[i][1] * s[0])[:, None]; n += A.conj().T @ A; b += A.conj().T @ ((s[1] - d) / g)
        H = np.linalg.solve(n + ridge * np.trace(n).real / 52 * np.eye(52), b); H /= np.sqrt(np.mean(abs(H) ** 2))
    return H, p
def fit(H, S, p=(0., 30e3)): return np.array([solve(H, s, p, 6)[3] for s in S])
def match(a, b):
    """agreement of two channels, free delay and phase"""
    k = P.K[U]; return max(abs(np.sum(a * b.conj() * np.exp(2j * np.pi * k * d))) for d in np.arange(-.1, .1, .0005)) / np.linalg.norm(a) / np.linalg.norm(b)
