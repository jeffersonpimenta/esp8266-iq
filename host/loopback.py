"""The transmitter of the ESP8266 heard by its own receiver, without other equipment. From the calibration code (ram_rfcal_rxiq) and the ROM."""
from tx import *
I2C, FORCE, RX_ON, SET_RXGAIN, RXCLK, TXCLK, LOOPGAIN, STOP_TONE = 0x4000730c, 0x4000747c, 0x400076cc, 0x4000754c, 0x40006550, 0x4000650c, 0x400067c8, 0x4000698c
def setup(m, ch=11, txgain=0, rxgain=0x1ff, switches=True, loopgain=None):
    m.reset(); m.cmd("ch", ch); m.call(DEBUGMODE); m.call(SET_TXGAIN, txgain); m.call(XPD_TX_ON); m.call(RX_ON); m.call(RXCLK, 1); m.call(TXCLK, 1)
    if loopgain: m.call(LOOPGAIN, *loopgain)
    elif rxgain is not None: m.call(SET_RXGAIN, rxgain)
    if switches: m.call(I2C, 119, 0, 16, 2, 2, 1); m.call(I2C, 119, 0, 24, 7, 7, 1)
def tone(m, f, att): m.call(START_TONE, 1, f & 0x3ff, att, 0, 0, 0, 0, 0, 0)
def look(m, f, n=2048):
    """level at f (Hz), at -f, and the median, dB; standard deviation of the capture in LSB"""
    d, fs = m.cap(ADC, n); x = iq(d); s = float(x.std()); x = x - x.mean(); S = 20 * np.log10(abs(np.fft.fft(x * np.blackman(n))) / n / .42 + 1e-9); g = np.fft.fftfreq(n, 1 / fs); at = lambda v: float(S[abs((g - v + fs / 2) % fs - fs / 2) < 1.2e4].max()); return round(at(f), 1), round(at(-f), 1), round(float(np.median(S)), 1), round(s, 1)
def null_dc(m):
    """tone off: centre the receiver with PBUS words (4,1) for I and (5,1) for Q; returns the words and what is left"""
    w = [0x100, 0x100]; m.call(FORCE, 4, 2, 0x100); m.call(FORCE, 5, 2, 0x100); m.wr(0x600005b8, 0)
    def mean(): d, _ = m.cap(ADC, 256); x = iq(d); return x.real.mean(), x.imag.mean()
    lo, hi = [0, 0], [511, 511]
    for _ in range(9):
        w = [(a + b) // 2 for a, b in zip(lo, hi)]; m.call(FORCE, 4, 1, w[0]); m.call(FORCE, 5, 1, w[1]); v = mean()
        for i in (0, 1):
            if v[i] < 0: lo[i] = w[i]
            else: hi[i] = w[i]
    return w, tuple(round(float(q)) for q in v)
def level(m, f, att): m.wr(0x600005b8, 1 << 18 | (-att & 0xff) << 10 | f & 0x3ff)
FS = 4e6                                                                    # the full-duplex loop takes 40 CPU cycles
def duplex(m, words):
    """play the words (at most 7168) and capture the receiver at the same time; one sample per word"""
    return fire(m, m.load(words))
def fire(m, n):
    """the second half of duplex(): play the n loaded words. The samples replace them in the buffer"""
    m.s.reset_input_buffer(); m.s.write(f"y {n}\n".encode()); r = m.s.readline().split()
    if r[:1] != [b"BIN"] or round(int(r[2]) / n) != 40: raise RuntimeError(r)
    return iq(np.frombuffer(m.s.read(4 * n), "<u4"))
def polar_words(x, base=16, clocks=20, delay=175e-9, seam=True):
    """complex waveform at 4 MSa/s -> words; base: carrier in steps of 78.125 kHz; attenuation 0.256 dB per step, 32 dB range.
    delay: the amplitude is sent this much later than the phase (exp98, exp100); the waveform is taken as periodic.
    seam: start from the phase of the last sample, so that repeated passes join without a phase step"""
    n = len(x); g = abs(np.fft.ifft(np.fft.fft(abs(x)) * np.exp(-2j * np.pi * np.fft.fftfreq(n, 1 / FS) * delay)).real); a = np.clip(np.round(-20 * np.log10(g / g.max() + 1e-9) / .256), 0, 127).astype(int); p = np.unwrap(np.angle(x)) / 2 / np.pi; acc = p[0] + (p[-1] - p[0] + .5) % 1 - .5 if seam else 0.; w = np.empty(len(x), np.uint32)
    for i in range(len(x)):
        f = max(-512, min(511, int(round((p[i] + base * clocks * (i + 1) / 1024 - acc) * 1024 / clocks)))); acc += f * clocks / 1024; w[i] = 1 << 18 | (-int(a[i]) & 0xff) << 10 | f & 0x3ff
    return w
def ready(m, gain=0x20, ch=11): setup(m, ch, rxgain=0); m.call(FORCE, 7, 1, gain); return null_dc(m)
