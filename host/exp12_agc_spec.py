"""1) Does phy_disable_agc hold the RX gain with good SNR?  2) Spectrum of the 16-QAM transmission, 2400 to 2500 MHz."""
import json, threading
from exp11_qam import *
from hackrf import HackRF
m = Mon(); m.reset(); m.cmd("ch", 6); R = {}
def lv(n=6):
    o = []
    for _ in range(n): d, fs = m.cap(ADC, 2048); f, S = spec(iq(d), fs); o.append((S[abs(f - 1.55e6) < 4e4].max(), np.median(S)))
    o = np.array(o); return f"tone {np.median(o[:,0]):6.1f} dBFS spread {np.ptp(o[:,0]):4.1f} floor {np.median(o[:,1]):6.1f}"
with HackRF() as h:
    h.tx(2438.5e6, gain=30); time.sleep(.2)
    for mode in ("agc", "phy_disable_agc"):
        if mode != "agc": h.gain(30); time.sleep(.2); m.call("phy_disable_agc")
        for g in (30, 20, 10, 20, 30, 40): h.gain(g); time.sleep(.1); print(f"{mode:16} VGA {g}: {lv()}", flush=True)
    m.call("phy_enable_agc")
with HackRF(fs=20e6, bw=15000000) as h:
    for tag in ("off", "on"):
        def sweep(): 
            o = []
            for c in range(2406, 2500, 12):
                f, S = psd(h.rx(c * 1e6, 100000, lna=16, vga=16), 20e6, 2048); k = (abs(f) < 6e6) & (abs(f) > 5e4); o += list(zip((f[k] + c * 1e6) / 1e6, S[k]))
            return np.array(o)
        if tag == "off": R[tag] = sweep()
        else:
            m.reset(); m.cmd("ch", 6)
            with Tone(m, 32, 0, 0):
                m.s.timeout = 8; stop = []
                w = polar(wave(syms("qam16"))); 
                def loop():
                    while not stop: m.play(T1, w, CYC, 1400)
                t = threading.Thread(target=loop); t.start(); time.sleep(.5); R[tag] = sweep(); stop.append(1); t.join()
on, off = R["on"], R["off"]; f = on[:, 0]; sig = abs(f - 2439.45) < .2; p = lambda s: 10 * np.log10((10 ** (s / 10)).sum())
print("signal power", round(p(on[sig, 1]), 1), "dBFS"); d = on.copy(); d[abs(f - 2439.45) < .4, 1] = -200
for _ in range(12): i = d[:, 1].argmax(); print(f"{d[i,0]:.3f} MHz ({d[i,0]-2437:+.2f} from LO): {d[i,1]:.1f} dBFS, off {off[abs(f-d[i,0])<.1,1].max():.1f}, rel. peak {d[i,1]-on[sig,1].max():.1f}"); d[abs(f - d[i, 0]) < .3, 1] = -200
np.savez_compressed("../captures/exp12.npz", on=on.astype(np.float32), off=off.astype(np.float32))
