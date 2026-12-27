"""802.11 long training field on the irregular grid of the ESP8266 capture (5.714 MSa/s, below the 20 MHz bandwidth: the known sequence resolves the aliasing)."""
import numpy as np
L = np.array([1,1,-1,-1,1,1,-1,1,-1,1,1,1,1,1,1,-1,-1,1,1,-1,1,-1,1,1,1,1,0,1,-1,-1,1,1,-1,1,-1,1,-1,-1,-1,-1,-1,1,1,-1,-1,1,-1,1,-1,1,1,1,1], float)
K = np.arange(-26, 27); FS = 160e6 / 28; DF = 312.5e3
def basis(t): return np.exp(2j * np.pi * DF * np.outer(t, K)) * L                       # time from the start of T1; columns: carriers
def find(x, cfo=0., t0=-10e-6, t1=60e-6, step=25e-9, conj=False):
    """best start of T1 (seconds after the first sample), its normalised correlation, and the best elsewhere (more than 1 us away)"""
    x = np.conj(x) if conj else x; x = x - x.mean(); t = np.arange(len(x)) / FS; T = np.arange(t0, t1, step); c = np.zeros(len(T))
    for i, a in enumerate(T):
        s = (t >= a - 1.6e-6) & (t < a + 6.4e-6)
        if s.sum() < 34: continue
        y = x[s]; m = basis(t[s] - a).sum(1) * np.exp(2j * np.pi * cfo * t[s]); c[i] = abs(np.vdot(m, y)) / np.linalg.norm(m) / np.linalg.norm(y)
    i = c.argmax(); far = c[abs(T - T[i]) > 1e-6].max(); return T[i], c[i], far
