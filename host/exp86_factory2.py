"""Hidden functions, second pass: fine tuning with chip_v6_set_chan_offset, the chip's own tone power meter, temperature sensor. Each call after a fresh reset."""
import json
from tx import *
from hackrf import HackRF
s16 = lambda v: ((v & 0xffff) ^ 0x8000) - 0x8000
m = Mon(); O = {"tune": [], "power": [], "temp": []}
def num(r): return int(str(r).split()[-1], 0) if not isinstance(r, int) else r
def step(tag, f):
    try: return f()
    except Exception as e: print(tag, "FAILED", repr(e)[:90], flush=True); m.s.close(); time.sleep(.3); globals()["m"] = Mon(); return None
with HackRF() as h:
    h.tx(2463.25e6 - 50e3, 34)
    for off in (0, 20, 100, 250, -100, -250, 0):
        def go():
            m.reset(); m.cmd("ch", 11); m.call("chip_v6_set_chan_offset", 11, off & 0xffffffff); time.sleep(.05); m.hold_gain(); d, fs = m.cap(ADC, 4096); x = iq(d); x = x - x.mean(); N = 1 << 18; S = abs(np.fft.fft(x * np.blackman(len(x)), N)); f = np.fft.fftfreq(N, 1 / fs); i = int(S.argmax()); return float(f[i]), float(20 * np.log10(S[i] / np.median(S)))
        r = step("tune", go); O["tune"].append((off, r)); print("offset argument", off, "carrier at kHz", r and round(r[0] / 1e3, 1), "over floor", r and round(r[1]), flush=True)
    h.stop()
for att in (0, 20, 40, 60, 80, 100, 120, 60):
    def go():
        m.reset(); m.cmd("ch", 11); m.call(DEBUGMODE); m.call(SET_TXGAIN, 0); m.call(XPD_TX_ON); return [s16(num(m.call("meas_tone_pwr_db", att))) for _ in range(4)]
    r = step("power", go); O["power"].append((att, r)); print("attenuation", att, "(0.25 dB steps) meter", r, flush=True)
def temp():
    m.reset(); v = num(m.call("tsen_meas")); w = [m.rd(0x60000d80 + 4 * i) & 0x7ff for i in range(8)]; return v, w
for _ in range(3): r = step("temp", temp); O["temp"].append(r); print("tsen_meas", r, flush=True)
m.reset(); print(m.ping()); json.dump(O, open("../captures/exp86.json", "w"))
