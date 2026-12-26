"""Best amplitude delay on the air for three word lengths, at full power (measured table of the attenuator) and at low power (PBUS (7,1) = 0x0f, linear steps). Half a word plus a fixed delay of the chip is expected."""
import json, sys, threading
from tx import *
from exp11_qam import rrc_fft, LUT_A, LUT_DB
from hackrf import HackRF
HF = 8e6; FC = 2438.2e6
def build(cyc, NW, ns, seed, d_ns, table=True):
    fw = 160e6 / cyc; clocks = cyc // 2; base = 32; r = np.random.default_rng(seed); L = np.array([-3, -1, 1, 3]); s = (r.choice(L, ns) + 1j * r.choice(L, ns)) / np.sqrt(10); u = np.zeros(NW, complex); u[::NW // ns] = s
    x = np.fft.ifft(np.fft.fft(u) * rrc_fft(NW, fw, fw * ns / NW)); k = np.fft.fftfreq(NW, 1 / NW); a = abs(np.fft.ifft(np.fft.fft(abs(x)) * np.exp(-2j * np.pi * k * d_ns * 1e-9 * fw / NW)).real)
    db = 20 * np.log10(a / a.max() + 1e-6); at = np.round(np.interp(db - 3, LUT_DB[::-1], LUT_A[::-1]) if table else np.clip(-db / .256, 0, 127)).astype(int); at = np.minimum(at, 127); p = np.unwrap(np.angle(x)) / 2 / np.pi; acc = 0.; w = np.empty(NW, np.uint32)
    for i in range(NW): f = max(-512, min(511, int(round((p[i] + base * clocks * (i + 1) / 1024 - acc) * 1024 / clocks)))); acc += f * clocks / 1024; w[i] = 1 << 18 | (-int(at[i]) & 0xff) << 10 | f & 0x3ff
    return w, s, x, fw
def demod(y, s, x, T):
    """slice aligned with the start of a pass, as in exp33: a small phase step is possible between passes"""
    P = int(round(T * HF)); ns = len(s); k = np.fft.fftfreq(P, 1 / P).astype(int); X = np.fft.fft(x); R = np.where(abs(k) < ns, X[k % len(x)], 0); H = rrc_fft(P, HF, ns / T); t = np.arange(P) / HF; f0 = 2437e6 - FC + 2.5e6
    lag = lambda g, D: max((abs(C).max(), v, int(abs(C).argmax())) for v in D for C in [np.fft.ifft(np.fft.fft(g * np.exp(-2j * np.pi * (f0 + v) * t)) * np.conj(R))])
    i0 = 8000 + lag(y[8000:8000 + P], np.arange(-75e3, -25e3, 500.))[2]; g = y[i0:i0 + P]; _, df, i = lag(g, np.arange(-75e3, -25e3, 250.)); i = (i + P // 2) % P - P // 2
    def rec(v, d): Z = np.zeros(ns, complex); np.add.at(Z, k % ns, np.fft.fft(g * np.exp(-2j * np.pi * (f0 + v) * t)) * H * np.exp(2j * np.pi * k * d / P)); r = np.fft.ifft(Z); return r / (np.vdot(s, r) / np.vdot(s, s))
    e, v, d = min((float(np.sqrt(np.mean(abs(rec(df + a, i + b) - s) ** 2))), df + a, i + b) for a in np.arange(-300, 301, 50.) for b in np.arange(-2, 2.1, .25)); return e, v, i
CASES = {12: (7040, 440), 40: (2112, 528), 48: (1760, 440)}; T = 528e-6                    # cycles per word: words, symbols in one period
if __name__ == "__main__":
    c = int(sys.argv[1]) if len(sys.argv) > 1 else 0; m = Mon(); m.reset(); m.cmd("ch", 6); O = []; RAW = {}
    with HackRF(fs=HF, bw=7000000) as h:
        for cyc in ([c] if c else CASES):
            NW, ns = CASES[cyc]
            for power, d in [(p, d) for p in ("full", "low") for d in (0, 50, 100, 150, 200)]:
                w, s, x, fw = build(cyc, NW, ns, 1, d, power == "full")
                with Tone(m, 32, 0, 0):
                    if power == "low": m.call(0x4000747c, 7, 1, 0x0f)
                    m.s.timeout = 6; go = threading.Event(); late = []
                    def run():
                        m.load(w); go.set(); late.append(int(m.cmd("u" if cyc == 12 else "t", hex(T1), NW, 500, *(() if cyc == 12 else (cyc,))).split()[1]))
                    t = threading.Thread(target=run); t.start(); go.wait(5); time.sleep(.03); y = h.rx(FC, 28000, lna=16 if power == "full" else 24, vga=40); t.join()
                q = demod(y, s, x, T); O.append(dict(cycles=cyc, word_ns=cyc / .16, kbd=round(ns / T / 1e3), power=power, delay_ns=d, evm=round(q[0], 4), freq=round(q[1]), level=round(float(np.sqrt(np.mean(abs(y) ** 2))), 3), reply=late)); RAW[f"{cyc}_{power}_{d}"] = y.astype(np.complex64); print(O[-1], flush=True)
    json.dump(O, open("../captures/exp99_air.json", "w"))
    np.savez_compressed("../captures/exp99_air.npz", **RAW)
