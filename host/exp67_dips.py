"""What causes the amplitude dips of 381 and 952 us? Stream on channel 11 with different transmitted signals and HackRF sample rates, all of constant amplitude."""
import json, collections
from exp46_chip_fsk import *
R = 160e6 / 4354; O = []; rng = np.random.default_rng(1)
def fsk(fs, n=2000): f = np.repeat(rng.integers(0, 2, n) * 2. - 1, int(fs / BD)); f -= f.mean(); return .9 * np.exp(2j * np.pi * np.cumsum(f) * DEV / fs)
def tone(fs): return np.full(4096, .9 + 0j)
def two(fs): n = int(fs / 100); return .9 * np.exp(2j * np.pi * 5e3 * np.arange(n) / fs)
m = Mon(); m.reset(); m.baud(1500000)
for rnd in range(2):
    for fs, bw, cases in ((2e6, 1750000, (("carrier", tone, 20), ("carrier", tone, 34), ("carrier +5 kHz", two, 20), ("FSK", fsk, 20), ("FSK", fsk, 34))), (8e6, 7000000, (("carrier", tone, 20), ("FSK", fsk, 20), ("FSK", fsk, 34)))):
        with HackRF(fs=fs, bw=bw) as h:
            for name, g, v in cases:
                m.wr(0x600005b8, 0); m.hold_gain(False); h.stop(); m.cmd("ch", 11); h.tx(2462e6 + 1.25e6 - 51e3, v, g(fs)); time.sleep(.1); m.hold_gain(); x, r = m.stream(1.25e6, R, 2.5, 9); a = abs(x); a = a / np.median(a)
                k = np.flatnonzero(a < .7); e = np.split(k, np.flatnonzero(np.diff(k) > 2) + 1) if len(k) else []; d = [round(len(q) / R * 1e6 / 27.2) * 27 for q in e]
                O.append(dict(round=rnd, fs=fs, signal=name, vga=v, level=float(np.median(abs(x))), dips=len(e), per_s=round(len(e) / 2.5, 1), lengths=collections.Counter(d).most_common(5), depth=float(np.median([a[q].min() for q in e])) if e else None)); print(O[-1], flush=True)
m.reset(); json.dump(O, open("../captures/exp67.json", "w"))
