"""set_rf_freq_offset(1 = 26 MHz crystal, MHz, offset in 1/1024 MHz): free tuning of the synthesizer. HackRF carrier only inside 2400 to 2483 MHz.
Receive: position of a fixed carrier for many offsets. Then carriers followed over the band. Transmit: tone seen by the HackRF."""
import json
from tx import *
from hackrf import HackRF
m = Mon(); O = {"fine": [], "band": [], "tx": []}; PPM = 50.0e3 / 2462e6
def tune(mhz, off=0): m.call("set_rf_freq_offset", 1, mhz, off & 0xffffffff); time.sleep(.01)
def where(f0):
    """carrier in a raw capture, Hz from the centre; and its height over the floor"""
    d, fs = m.cap(ADC, 4096); x = iq(d); x = x - x.mean(); N = 1 << 19; S = abs(np.fft.fft(x * np.blackman(len(x)), N)); f = np.fft.fftfreq(N, 1 / fs); i = int(np.argmax(np.where(abs(f) > 1e5, S, 0))); return float(f[i]), float(20 * np.log10(S[i] / np.median(S)))
with HackRF(fs=8e6, bw=7000000) as h:
    m.reset(); m.cmd("ch", 11); h.tx(2463.25e6 - 50e3, 34); time.sleep(.1)
    for off in (0, 1, 2, 5, 10, 50, 100, 200, 500, -500, -50, 0):
        tune(2462, off); O["fine"].append((off, *where(0)))
    b = O["fine"][0][1]; print("offset, carrier shift Hz (expected -976.6 per step):", [(o, round(f - b)) for o, f, _ in O["fine"]], flush=True)
    for mhz in (2402, 2409, 2415, 2424, 2433, 2445, 2450, 2459, 2468, 2475, 2481):
        s = 1 if mhz < 2480 else -1; h.stop(); h.tx(mhz * 1e6 * (1 + PPM) * 1 + s * 1.25e6, 34) if False else h.tx(mhz * 1e6 + s * 1.25e6 - 50e3, 34); time.sleep(.05); tune(mhz); f, d = where(0); O["band"].append((mhz, f, d))
    print("MHz, carrier kHz, over floor dB:", [(a, round(b / 1e3, 1), round(c)) for a, b, c in O["band"]], flush=True); h.stop()
    for mhz, off in ((2462, 0), (2462, 100), (2457, 0), (2445, 512)):
        m.reset(); m.cmd("ch", 11)
        with Tone(m, 16, 40, 0): tune(mhz, off); x = h.rx(mhz * 1e6 + off * 976.5625 - 1e6, 200000, lna=16, vga=10)
        f, S = psd(x, 8e6, 1 << 16); p = peaks(f, S, 1)[0]; O["tx"].append((mhz, off, float(p[0]) - 1e6, float(p[1]))); print("TX tone, programmed", mhz, off, ": HackRF sees it at %.1f kHz from there, %.1f dBFS" % ((p[0] - 1e6) / 1e3, p[1]), flush=True)
m.reset(); json.dump(O, open("../captures/exp87.json", "w"))
