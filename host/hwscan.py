"""Spectrum scan with the ESP8266's own correlator: T1 is the local oscillator, the I/Q estimator integrates. No raw samples needed."""
from exp37_iq_est import *
def bin_power(m, word, n=4096, wait=.001):
    """power in dB (arbitrary reference) at word * 78.125 kHz from the channel centre, word may be negative"""
    m.wr(T1, 1 << 18 | abs(word) & 0x3ff); _, r = est(m, 0, n, wait); return 10 * np.log10(corr([float(v) for v in r])[0 if word >= 0 else 1] / float(n) ** 2 + 1e-9)
def scan(m, words, n=4096): r = np.array([bin_power(m, int(w), n) for w in words]); m.wr(T1, 0); return r
