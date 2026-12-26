"""Fixed gain 0x1ff: repeatability, linearity, passband, channel coverage."""
from exp02_gain_bw import *
m = Mon(); m.cmd("ch", 6); r = {}
with HackRF() as h:
    h.tx(C + 1.5e6, gain=30); m.call(DEBUGMODE)
    for g in (0x7f, 0xff, 0x1ff):
        m.call(SET_RXGAIN, g); l, c = level(m, 1.5e6, 10); print(f"repeat gain {g:#x}: {l.round(1)} clip {c:.3f}", flush=True)
    m.call(SET_RXGAIN, 0xff)
    r["lin"] = {}
    for v in (0, 10, 15, 20, 25, 30, 35, 40):
        h.gain(v); time.sleep(.05); l, c = level(m, 1.5e6, 5); r["lin"][v] = l.tolist()
        print(f"hackrf vga {v}: {np.median(l):.1f} dBFS spread {np.ptp(l):.1f} clip {c:.3f}", flush=True)
    h.gain(30); r["bw"] = {}
    for o in (-20, -16, -13, -11, -10, -9, -8, -7, -5, -3, -1.5, 1.5, 3, 5, 7, 8, 9, 10, 11, 13, 16, 20):
        h.freq(C + o * 1e6); time.sleep(.05); l, c = level(m, o * 1e6, 3); r["bw"][o] = l.tolist()
        print(f"offset {o:+}: {np.median(l):.1f}", flush=True)
    m.call(WORKMODE); r["ch"] = {}
    for ch in range(1, 14):
        m.cmd("ch", ch); h.freq(2407e6 + 5e6 * ch + 1.5e6); time.sleep(.05); m.call(DEBUGMODE); m.call(SET_RXGAIN, 0xff)
        l, c = level(m, 1.5e6, 3); r["ch"][ch] = l.tolist(); m.call(WORKMODE); print(f"ch {ch}: {l.round(1)}", flush=True)
m.cmd("ch", 6); json.dump(r, open("../captures/exp03.json", "w"))
