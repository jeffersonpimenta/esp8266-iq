"""Is the tone generator a phase-continuous NCO? Paced writes to T1: attenuation staircase, then a pseudo-random phase."""
import sys, threading
from tx import *
F = "../captures/exp10.npz"; FC, FS = 2438.2e6, 8e6; CYC = 32; N = CYC // 2      # N: 80 MHz clocks per word
def word(f, att=0): return 1 << 18 | (-np.asarray(att) & 0xff) << 10 | (np.asarray(f) & 0x3ff)
def phase_words(phi, base=32, att=0):
    """frequency words whose accumulated phase tracks phi (turns), error fed back"""
    acc = 0.0; w = np.empty(len(phi), int)
    for i, p in enumerate(phi):
        e = p + base * N * (i + 1) / 1024 - acc; f = int(round(e * 1024 / N)); f = max(-512, min(511, f)); w[i] = f; acc += f * N / 1024
    return word(w, att)
def target(n=7000, bw=200e3, rms=0.35, seed=1):
    fs = 160e6 / CYC; X = np.fft.fft(np.random.default_rng(seed).normal(size=n)); X[abs(np.fft.fftfreq(n, 1 / fs)) > bw] = 0
    p = np.fft.ifft(X).real; p -= p.mean(); return p / p.std() * rms
def record():
    from hackrf import HackRF
    m = Mon(); m.reset(); m.cmd("ch", 6); D = {}
    stair = np.r_[word(np.full(8, 16)), word(np.full(256, 32), np.arange(256))]
    with HackRF(fs=FS, bw=7000000) as h:
        for tag, w, cyc, reps, n in (("stair", stair, 3200, 200, 160000), ("phase", phase_words(target()), CYC, 900, 60000)):
            with Tone(m, 32, 0, 0):
                late = []; m.s.timeout = 6; t = threading.Thread(target=lambda: late.append(m.play(T1, w, cyc, reps))); t.start(); time.sleep(0.5)
                D[tag] = h.rx(FC, n, lna=16, vga=16).astype(np.complex64); t.join(); print(tag, "late writes", late, "of", len(w) * reps, "max", abs(D[tag]).max())
    np.savez_compressed(F, **D)
def show():
    z = np.load(F); x = z["stair"]; t = np.arange(len(x)) / FS
    lp = lambda y, k: np.convolve(y, np.hanning(k) / np.hanning(k).sum(), "same")
    a = abs(lp(x * np.exp(-2j * np.pi * 1.25e6 * t), 81)); b = abs(lp(x * np.exp(-2j * np.pi * 0.0 * t), 81))
    f, S = psd(x, FS); print("stair peaks rel. LO MHz", [(round((FC + u - 2437e6) / 1e6, 3), round(v)) for u, v in peaks(f, S, 4)])
    sl = int(FS * 20e-6); per = 264 * sl; mk = np.convolve(b, np.ones(8 * sl), "valid"); s = mk[:per].argmax()
    c = [20 * np.log10(a[s + (8 + k) * sl + sl // 4: s + (8 + k) * sl + 3 * sl // 4].mean() + 1e-9) for k in range(256)]
    c = np.array(c); print("att dB rel. 0:", {k: round(float(c[k] - c[0]), 1) for k in list(range(0, 17, 2)) + list(range(20, 256, 12))})
    x = z["phase"]; phi = target(); ts = np.arange(int(len(phi) * CYC / 160e6 * FS)) / FS
    ref = np.exp(2j * np.pi * (np.interp(ts, (np.arange(len(phi)) + 1) * CYC / 160e6, phi) + 2.5e6 * ts)); best = (0,)
    y = x[:len(ref) * 2 + 10]; L = 1 << 16
    for df in np.arange(-70e3, -30e3, 150.):
        r = ref * np.exp(2j * np.pi * (2437e6 - FC + df) * ts); C = np.fft.ifft(np.fft.fft(y, L) * np.conj(np.fft.fft(r, L)))[:len(y) - len(r)]
        k = abs(C).argmax(); q = abs(C[k]) / np.linalg.norm(r) / np.linalg.norm(y[k:k + len(r)])
        if q > best[0]: best = (q, df, k)
    q, df, k = best; print(f"correlation {q:.4f} at df {df:.0f} Hz, lag {k}")
    wrong = np.exp(2j * np.pi * (np.interp(ts, (np.arange(len(phi)) + 1) * CYC / 160e6, target(seed=2)) + (2437e6 - FC + 2.5e6 + df) * ts))
    C = np.fft.ifft(np.fft.fft(y, L) * np.conj(np.fft.fft(wrong, L)))[:len(y) - len(ref)]; print("control, wrong sequence:", round(float(abs(C).max() / np.linalg.norm(wrong) / np.linalg.norm(y[:len(ref)])), 4))
if __name__ == "__main__":
    if "show" not in sys.argv: record()
    show()
