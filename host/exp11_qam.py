"""Arbitrary IQ through the tone generator: QPSK and 16-QAM, root raised cosine, EVM measured with the HackRF."""
import json, sys, threading
from exp10_polar import *
G = "../captures/exp11.npz"; SPS, NS = 20, 350                                  # 250 kBd at 5 MSa/s
LUT_A = np.array([0, 8, 16, 20, 32, 44, 56, 68, 80, 92, 104, 116, 128]); LUT_DB = np.array([0, -.2, -1.1, -1.6, -3.7, -4.9, -7.5, -10.1, -13.7, -15.7, -19, -22.9, -29.3])
def rrc_fft(n, fs, bd, a=.35):
    f = abs(np.fft.fftfreq(n, 1 / fs)); lo, hi = bd * (1 - a) / 2, bd * (1 + a) / 2
    return np.sqrt(np.where(f <= lo, 1, np.where(f >= hi, 0, .5 * (1 + np.cos(np.pi * (f - lo) / (hi - lo))))))
def syms(kind, seed=3):
    r = np.random.default_rng(seed); L = np.array([-1, 1]) if kind == "qpsk" else np.array([-3, -1, 1, 3])
    s = r.choice(L, NS) + 1j * r.choice(L, NS); return s / np.sqrt(np.mean(abs(s) ** 2))
def wave(s):
    u = np.zeros(NS * SPS, complex); u[::SPS] = s; return np.fft.ifft(np.fft.fft(u) * rrc_fft(len(u), 5e6, 250e3))
def polar(x, top_db=-3.0):
    db = 20 * np.log10(abs(x) / abs(x).max() + 1e-6) + top_db
    att = np.round(np.interp(db, LUT_DB[::-1], LUT_A[::-1])).astype(int)
    return phase_words(np.unwrap(np.angle(x)) / 2 / np.pi, att=att)
def record():
    from hackrf import HackRF
    m = Mon(); m.reset(); m.cmd("ch", 6); D = {}
    with HackRF(fs=FS, bw=7000000) as h:
        for k in ("qpsk", "qam16"):
            with Tone(m, 32, 0, 0):
                late = []; m.s.timeout = 6; t = threading.Thread(target=lambda: late.append(m.play(T1, polar(wave(syms(k))), CYC, 900))); t.start(); time.sleep(0.5)
                D[k] = h.rx(FC, 80000, lna=16, vga=20).astype(np.complex64); t.join(); print(k, "late", late, "max", abs(D[k]).max())
    np.savez_compressed(G, **D)
def demod(x, s, seed_check=True):
    """returns EVM and received symbols; one complex gain and one frequency are fitted, no equaliser"""
    P = int(NS * SPS / 5e6 * FS); t = np.arange(len(x)) / FS; best = (0,)                 # P = one period in RX samples
    X = np.fft.fft(wave(s)); k = np.fft.fftfreq(len(X), 1 / len(X)).astype(int); R = np.zeros(P, complex); R[k[abs(k) < 400]] = X[abs(k) < 400]
    seg = x[8000:8000 + P]; tt = t[:P]
    for df in np.arange(-70e3, -35e3, 100.):
        C = np.fft.ifft(np.fft.fft(seg * np.exp(-2j * np.pi * (2437e6 - FC + 2.5e6 + df) * tt)) * np.conj(R)); i = abs(C).argmax()
        if abs(C[i]) > best[0]: best = (abs(C[i]), df, i)
    def rec(df, i):
        y = np.fft.fft(seg * np.exp(-2j * np.pi * (2437e6 - FC + 2.5e6 + df) * tt)); q = np.fft.fftfreq(P, 1 / FS)
        z = np.fft.ifft(y * rrc_fft(P, FS, 250e3) * np.exp(2j * np.pi * q * i / FS)); r = z[::SPS * int(FS) // 5000000]; g = np.vdot(s, r) / np.vdot(s, s); return r / g
    ev = lambda r: np.sqrt(np.mean(abs(r - s) ** 2)); _, df, i = best
    c = min(((ev(rec(df + a, i + b)), df + a, i + b) for a in np.arange(-150, 151, 15.) for b in np.arange(-3, 3.1, .5)), key=lambda v: v[0])
    return c[0], c[1], rec(c[1], c[2])
def track(r, s, half=10):
    """Remove slow LO phase drift: phase over the neighbours of each symbol, the symbol itself left out (data-aided)"""
    c = r * np.conj(s); k = np.ones(2 * half + 1); k[half] = 0
    y = r * np.exp(-1j * np.angle(np.convolve(c, k, "same"))); return y / (np.vdot(s, y) / np.vdot(s, s))
if __name__ == "__main__":
    if "show" not in sys.argv: record()
    z = np.load(G); out = {}
    for k in ("qpsk", "qam16"):
        s = syms(k); e, df, r = demod(z[k], s); w = demod(z[k], syms(k, 99))[0]; A = np.unique(np.round(s, 6))
        nerr = lambda r: int(np.sum(A[abs(r[:, None] - A).argmin(1)] != np.round(s, 6)))
        raw, err0, r = e, nerr(r), track(r, s); e, err = np.sqrt(np.mean(abs(r - s) ** 2)), nerr(r)
        w = np.sqrt(np.mean(abs(track(demod(z[k], syms(k, 99))[2], syms(k, 99)) - syms(k, 99)) ** 2))
        out[k] = dict(evm=e, evm_untracked=raw, errors_untracked=err0, df=df, wrong=w, errors=err, r=[[float(v.real), float(v.imag)] for v in r]); print(f"{k}: untracked EVM {100*raw:.1f} % ({err0} errors); tracked EVM {100*e:.1f} %  ({20*np.log10(e):.1f} dB), symbol errors {err}/{NS}, df {df:.0f} Hz, control with wrong symbols EVM {100*w:.0f} %")
    json.dump(out, open("../captures/exp11.json", "w"))
