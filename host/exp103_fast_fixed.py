"""64-QAM at 1.67 MBd on the air with the fast player: old words (delay 1 word, phase step between passes) against new ones (delay in ns, passes joined). Interleaved. Optional argument: Wi-Fi channel."""
from exp33_fast_qam import *
from hackrf import HackRF
def polar2(x, d_ns, top=-3., base=32, clocks=6):
    n = len(x); a = abs(np.fft.ifft(np.fft.fft(abs(x)) * np.exp(-2j * np.pi * np.fft.fftfreq(n, 1 / FW) * d_ns * 1e-9)).real); att = np.round(np.interp(20 * np.log10(a / a.max() + 1e-6) + top, LUT_DB[::-1], LUT_A[::-1])).astype(int)
    p = np.unwrap(np.angle(x)) / 2 / np.pi; acc = p[0] + (p[-1] - p[0] + .5) % 1 - .5; w = np.empty(n, np.uint32)
    for i in range(n): f = max(-512, min(511, int(round((p[i] + base * clocks * (i + 1) / 1024 - acc) * 1024 / clocks)))); acc += f * clocks / 1024; w[i] = 1 << 18 | (-int(att[i]) & 0xff) << 10 | f & 0x3ff
    return w
def shot(m, h, w, ch=6, lna=16, vga=40):
    m.cmd("ch", ch)
    with Tone(m, 32, 0, 0):
        m.s.timeout = 6; go = threading.Event(); t = threading.Thread(target=lambda: (m.load(w), go.set(), m.cmd("u", hex(T1), len(w), 600))); t.start(); go.wait(5); time.sleep(.05); x = h.rx(FC + (ch - 6) * 5e6, 40000, lna=lna, vga=vga); t.join()
    return x
if __name__ == "__main__":
    CH = int(sys.argv[1]) if len(sys.argv) > 1 else 6; GAIN = (16, 40) if CH == 6 else (24, 24); m = Mon(); m.reset(); O = []
    with HackRF(fs=FS, bw=7000000) as h:
        for rnd in range(4 if CH == 6 else 3):
            s = syms("qam64", 880, 40 + rnd); x = wave(s)
            for tag, w in [("old, 1 word", polar(x, -3., 1))] + [(f"new, {d} ns", polar2(x, d)) for d in ((40, 65, 90, 115) if CH == 6 else (40, 65, 90))]:
                y = shot(m, h, w, CH, *GAIN); q = demod(y, s); r = q.pop("r"); A = np.unique(np.round(s, 6)); b = np.flatnonzero(A[abs(r[:, None] - A).argmin(1)] != np.round(s, 6)); O.append(dict(round=rnd, words=tag, evm=round(q["evm"], 4), err=q["err"], n=880, at_seam=int(np.sum((b < 4) | (b > 875))), rms=round(float(np.sqrt(np.mean(abs(y) ** 2))), 3), r=[[round(float(v.real), 3), round(float(v.imag), 3)] for v in r])); print({k: v for k, v in O[-1].items() if k != "r"}, flush=True)
    json.dump(O, open("../captures/exp103" + (f"_ch{CH}" if CH != 6 else "") + ".json", "w"))
