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
    return S
def model(t, H, tau, f): return (P.basis(t - tau)[:, U] @ H) * np.exp(2j * np.pi * f * t)
def corr(H, s, tau, f): m = model(s[0], H, tau, f); return abs(np.vdot(m, s[1])) / np.linalg.norm(m) / np.linalg.norm(s[1])
def align(H, s, p, steps=((1e-7, 4e4), (3e-8, 1.2e4), (1e-8, 4e3), (3e-9, 1.3e3))):
    for dt, df in steps:
        for _ in range(3):
            q = [(p[0] + i * dt, p[1] + j * df) for i in (-1, 0, 1) for j in (-1, 0, 1)]; n = q[int(np.argmax([corr(H, s, *v) for v in q]))]
            if n == p: break
            p = n
    return p
def estimate(S, rounds=5, ridge=.02):
    H = np.ones(52, complex); p = [(0., 0.)] * len(S)
    for _ in range(rounds):
        p = [align(H, s, v) for s, v in zip(S, p)]; A = []; b = []
        for s, v in zip(S, p):
            m = model(s[0], H, *v); g = np.vdot(m, s[1]) / np.vdot(m, m); A.append(P.basis(s[0] - v[0])[:, U] * np.exp(2j * np.pi * v[1] * s[0])[:, None] * g / abs(g)); b.append(s[1] / abs(g) / np.sqrt(np.mean(abs(H) ** 2)))
        A = np.vstack(A); b = np.concatenate(b); n = A.conj().T @ A; H = np.linalg.solve(n + ridge * np.trace(n).real / 52 * np.eye(52), A.conj().T @ b); H /= np.sqrt(np.mean(abs(H) ** 2))
    return H, p
def fit(H, S): return np.array([corr(H, s, *align(H, s, (0., 0.))) for s in S])
def match(a, b):
    """agreement of two channels, free delay and phase"""
    k = P.K[U]; return max(abs(np.sum(a * b.conj() * np.exp(2j * np.pi * k * d))) for d in np.arange(-.1, .1, .0005)) / np.linalg.norm(a) / np.linalg.norm(b)
