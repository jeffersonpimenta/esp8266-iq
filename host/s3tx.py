"""Polar modulation with the tone generator of the ESP32-S3, and a receiver for periodic QAM on the raw I/Q of the ESP8266."""
from peer import *
from rfmon import *
from exp11_qam import rrc_fft
import gain
T1S3, STEP3 = 0x60006040, 156250.
TW = 125e-9; NW, NR, FR8 = 3920, 2800, 160e6 / 28                             # 490 us: 3920 words of 125 ns, 2800 samples of the ESP8266
def words(x, base=4, att=28, delay=0., cyc=30):
    """periodic complex waveform, one value per word -> tone words. Phase by frequency with the error carried on, amplitude by attenuation"""
    n = len(x); tw = cyc / 240e6; g = abs(np.fft.ifft(np.fft.fft(abs(x)) * np.exp(-2j * np.pi * np.fft.fftfreq(n, tw) * delay)).real); a = np.clip(np.round(-20 * np.log10(g / g.max() + 1e-9) / .25) + att, 0, 127).astype(int)
    p = np.unwrap(np.angle(x)) / 2 / np.pi; k = STEP3 * tw; acc = p[0] + (p[-1] - p[0] + .5) % 1 - .5; w = np.empty(n, np.uint32)
    for i in range(n): f = int(np.clip(round((p[i] + base * k * (i + 1) - acc) / k), -512, 511)); acc += f * k; w[i] = 1 << 29 | 1 << 18 | (-int(a[i]) & 0xff) << 10 | f & 0x3ff
    return w
def syms(M, ns, seed): r = np.random.default_rng(seed); L = np.arange(1 - M, M, 2); s = r.choice(L, ns) + 1j * r.choice(L, ns); return s / np.sqrt(np.mean(abs(s) ** 2))
def wave(s, n, dur=490e-6): u = np.zeros(n, complex); u[::n // len(s)] = s; return np.fft.ifft(np.fft.fft(u) * rrc_fft(n, n / dur, len(s) / dur))
def demod(x, s, f0):
    """x: at least one period. Finds offset and time with the known waveform, one gain, slow phase (3 terms); returns EVM, errors, offset, symbols"""
    ns = len(s); ref = np.fft.fft(wave(s, NR)); x = x[:NR]; t = np.arange(NR) / FR8; best = (0,)
    for f in f0 + np.arange(-12e3, 12.1e3, 400): c = abs(np.fft.ifft(np.fft.fft(x * np.exp(-2j * np.pi * f * t)) * ref.conj())); i = int(c.argmax()); best = max(best, (float(c[i]), f, i))
    _, f, i = best; k = np.fft.fftfreq(NR, 1 / NR); Y = np.fft.fft(x * np.exp(-2j * np.pi * f * t)) * rrc_fft(NR, FR8, FR8 * ns / NR); out = (9e9,); A = np.unique(np.round(s, 6))
    for d in np.arange(i - 1.5, i + 1.51, .1):
        r = np.fft.ifft(Y * np.exp(2j * np.pi * k * d / NR))[::NR // ns]; u = (np.arange(ns) * NR / ns + d) % NR / NR - .5; q = r * s.conj(); g = np.angle(q.sum()); ph = np.polyfit(u, np.angle(q * np.exp(-1j * g)), 3, w=abs(s)); r = r * np.exp(-1j * (g + np.polyval(ph, u))); r = r / (np.vdot(s, r) / np.vdot(s, s)); e = float(np.sqrt(np.mean(abs(r - s) ** 2)))
        if e < out[0]: out = (e, int(np.sum(A[abs(r[:, None] - A).argmin(1)] != np.round(s, 6))), f, r)
    return out
def setup(p, m, word=0x3008, mhz=2462):
    m.reset(); m.cmd("ch", 11); dc = gain.calibrate(m); gain.set_gain(m, word, dc, 11); m.tune(mhz - 1); p.ch(11); time.sleep(.05)
FAILS = []
def send_and_hear(p, m, w, cyc=30, reps=100, n=7168):
    """plays the words in a loop for reps passes and captures in the middle, then switches the carrier off; returns samples without DC and the late writes. A failed transfer is
    noted in FAILS together with the tone register (bit 18 clear: the chip restarted) and repeated"""
    for k in range(4):
        try: p.load(w); p.start(T1S3, len(w), reps, cyc); time.sleep(.008); x = iq(m.cap(ADC, n)[0]); late = p.late(); p.wr(T1S3, 1 << 29); return x - x.mean(), late
        except Exception as e:
            time.sleep(1); p.s.reset_input_buffer()
            try: r = hex(p.rd(T1S3))
            except Exception: r = None; p.reset()
            FAILS.append((repr(e)[:40], r)); p.ch(11); p.call("phy_txtone_start", 2462, 0, 8)
    raise RuntimeError(FAILS)
