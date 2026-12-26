"""Captures started by the AGC against captures at random times. Carrier pulses of 200 us every 10 ms (2 % of the time)."""
import json
from rfmon import *
from hackrf import HackRF
m = Mon(); m.reset(); m.cmd("ch", 6); w = np.zeros(80000, complex); w[:1600] = 1; O = {}
def hit(d, fs):
    x = iq(d); f = 1.25e6; k = lambda y: abs(np.mean((y - x.mean()) * np.exp(-2j * np.pi * f * np.arange(len(y)) / fs))) / (abs(y - x.mean()).std() + abs(y - x.mean()).mean()); a = x[:200]; return k(a) > .4, k(x[:900]) > .4
with HackRF(fs=8e6, bw=7000000) as h:
    for on in (1, 0):
        if on: h.tx(2438.2e6, 38, w); time.sleep(.2)
        else: h.stop()
        for name, g in (("triggered", lambda: m.triggered(1024, 200)), ("random", lambda: m.cap(ADC, 1024))):
            t = time.time(); L = [g() for _ in range(120)]; H = [hit(*v) for v in L if v is not None]
            O[f"{name} pulses={on}"] = dict(n=len(L), timeouts=sum(v is None for v in L), start_in_pulse=int(sum(a for a, _ in H)), s=round(time.time() - t, 1)); print(name, "pulses", on, O[f"{name} pulses={on}"], flush=True)
m.reset(); json.dump(O, open("../captures/exp49.json", "w"))
