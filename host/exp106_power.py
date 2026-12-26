"""64-QAM at 1.67 MBd on the air, channel 11, against the output gain of the transmitter (PBUS (7,1)); attenuator taken as linear or from the table measured at full power."""
from exp103_fast_fixed import *
def polar3(x, table, d_ns=65):
    w = polar2(x, d_ns, 0. if not table else -3.)
    if table: return w
    a = abs(np.fft.ifft(np.fft.fft(abs(x)) * np.exp(-2j * np.pi * np.fft.fftfreq(len(x), 1 / FW) * d_ns * 1e-9)).real); att = np.clip(np.round(-20 * np.log10(a / a.max() + 1e-9) / .256), 0, 127).astype(np.int64); return ((w.astype(np.int64) & ~(0xff << 10)) | (-att & 0xff) << 10).astype(np.uint32)
m = Mon(); m.reset(); O = []
with HackRF(fs=FS, bw=7000000) as h:
    for rnd in range(3):
        s = syms("qam64", 880, 60 + rnd); x = wave(s)
        for word, table, lna, vga in ((None, True, 24, 24), (None, False, 24, 24), (0x1f, False, 24, 30), (0x0f, False, 24, 36), (0x0f, True, 24, 36), (0x40, False, 40, 40)):
            m.cmd("ch", 11); w = polar3(x, table)
            with Tone(m, 32, 0, 0):
                if word is not None: m.call(0x4000747c, 7, 1, word)
                m.s.timeout = 6; go = threading.Event(); t = threading.Thread(target=lambda: (m.load(w), go.set(), m.cmd("u", hex(T1), len(w), 400))); t.start(); go.wait(5); time.sleep(.05); y = h.rx(FC + 25e6, 40000, lna=lna, vga=vga); t.join()
            q = demod(y, s); O.append(dict(round=rnd, word=word and hex(word), table=table, evm=round(q["evm"], 4), untracked=round(q["raw"], 4), err=q["err"], n=880, rms=round(float(np.sqrt(np.mean(abs(y) ** 2))), 3), r=[[round(float(v.real), 3), round(float(v.imag), 3)] for v in q["r"]])); print({k: v for k, v in O[-1].items() if k != "r"}, flush=True)
m.reset(); json.dump(O, open("../captures/exp106.json", "w"))
