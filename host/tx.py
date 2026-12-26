"""Transmit helpers. The carrier is on only inside `with Tone(...)`."""
from rfmon import *
DEBUGMODE, WORKMODE, XPD_TX_ON, XPD_TX_OFF = 0x4000737c, 0x40007648, 0x40007740, 0x400076fc
SET_TXGAIN, START_TONE, STOP_TONE = 0x40007610, 0x400068b4, 0x4000698c
T1, T2, T3 = 0x600005b8, 0x600005bc, 0x600005c4
class Tone:
    def __init__(self, m, f=64, att=40, gain=0, tone=True): self.a = m, f, att, gain, tone
    def __enter__(self):
        m, f, att, gain, tone = self.a
        m.call(DEBUGMODE); m.call(SET_TXGAIN, gain); m.call(XPD_TX_ON)
        if tone: m.call(START_TONE, 1, f, att, 0, 0, 0, 0, 0, 0)
        return self
    def __exit__(self, *_):
        # Entering debug mode again hangs after XPD_TX_OFF + WORKMODE, so always end with a hardware reset.
        self.a[0].reset(); self.a[0].cmd("ch", 6)
def psd(x, fs, n=4096):
    """averaged spectrum, dBFS per bin for a carrier"""
    w = np.blackman(n); X = x[:len(x) // n * n].reshape(-1, n); X = (X - X.mean()) * w
    P = (np.abs(np.fft.fftshift(np.fft.fft(X, axis=1), axes=1)) ** 2).mean(0) / w.sum() ** 2
    return np.fft.fftshift(np.fft.fftfreq(n, 1 / fs)), 10 * np.log10(P + 1e-15)
def peaks(f, S, k=5, guard=100e3):
    S = S.copy(); S[abs(f) < 60e3] = -200; o = []          # HackRF DC spike
    for _ in range(k): i = S.argmax(); o.append((f[i], S[i])); S[abs(f - f[i]) < guard] = -200
    return o
