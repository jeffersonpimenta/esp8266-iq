"""The predistortion memory of the transmitter (analog block 119). Only inside `with Tone(...)`; the reset at its end restores the bypass."""
import numpy as np
from tx import *
def write(m, values, start=0): n = m.load(np.asarray(values, np.uint32) & 0xff); r = m.cmd("z", start, n); assert r.startswith("OK") if isinstance(r, str) else r.startswith(b"OK"), r
def tone_level(h, n=16000, f0=1.25e6, fc=2463.2e6, lna=24, vga=24):
    """complex amplitude of the tone at the HackRF (phase is arbitrary between calls), dBFS"""
    y = h.rx(fc, n + 4000, lna=lna, vga=vga)[4000:]; y = y - y.mean(); S = abs(np.fft.fft(y * np.hanning(len(y)))) / len(y) * 2; f = np.fft.fftfreq(len(y), 1 / 8e6); return float(20 * np.log10(S[abs(f - f0) < 9e4].max()))
