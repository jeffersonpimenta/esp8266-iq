"""Force the RX gain through the PBUS debug mode, then measure gain steps and passband."""
import json, sys
from rfmon import *
from hackrf import HackRF
DEBUGMODE, SET_RXGAIN, WORKMODE = 0x4000737c, 0x4000754c, 0x40007648
C = 2437e6; out = {}
def level(m, off, n=3, N=2048):
    """dBFS near the expected (aliased) tone frequency, for n captures; plus clip fraction"""
    r = []; clip = 0
    for _ in range(n):
        d, fs = m.cap(ADC, N); x = iq(d); f, S = spec(x, fs)
        t = (off + 0.05e6 + fs / 2) % fs - fs / 2
        r.append(S[np.abs(f - t) < 40e3].max()); clip = max(clip, np.mean((abs(x.real) > 505) | (abs(x.imag) > 505)))
    return np.array(r), clip
if __name__ == "__main__":
    m = Mon(); m.cmd("ch", 6)
    with HackRF() as h:
        h.tx(C + 1.5e6, gain=10)
        print("AGC", level(m, 1.5e6, 8)[0].round(1))
        m.call(DEBUGMODE)
        print("debugmode, no gain write", level(m, 1.5e6, 8)[0].round(1))
        out["gain"] = {}
        for g in [0] + [1 << b for b in range(10)] + [0x3f, 0x7f, 0xff, 0x1ff, 0x3ff, 0x300, 0x3c0, 0x3e0, 0x3f0, 0x3f8]:
            m.call(SET_RXGAIN, g); time.sleep(0.002); l, c = level(m, 1.5e6)
            out["gain"][g] = l.tolist(); print(f"gain {g:#05x}: {l.round(1)} clip {c:.3f}", flush=True)
        h.stop(); print("control, TX off, last gain", level(m, 1.5e6, 3)[0].round(1))
    m.call(WORKMODE); print(m.ping())
    json.dump(out, open("../captures/exp02.json", "w"))
