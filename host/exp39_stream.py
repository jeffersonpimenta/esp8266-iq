"""Continuous narrowband reception: phase continuity of a carrier, then thousands of QPSK symbols in a row."""
import json
from rfmon import *
from hackrf import HackRF
from exp11_qam import rrc_fft
FS, BD, NS = 20000, 4000, 64; T = NS / BD; P = int(T * FS); NH = int(T * 8e6); F0 = 1.25e6
def syms(seed): r = np.random.default_rng(seed); return (r.choice([-1, 1], NS) + 1j * r.choice([-1, 1], NS)) / 2 ** .5
def spectrum(s, n, fs): k = np.fft.fftfreq(n, 1 / n).astype(int); return np.fft.fft(s)[k % NS] * rrc_fft(n, fs, BD), k
if __name__ == "__main__":
    m = Mon(); print(m.ping()); m.reset(); m.cmd("ch", 6); O = {}
    with HackRF(fs=8e6, bw=7000000) as h:
        off = 2437e6 + F0 - 52.0e3; h.tx(off, 35); time.sleep(.2); m.hold_gain(); x, late = m.stream(F0, FS, 6)
        i = np.arange(len(x)); f, S = np.fft.fftfreq(len(x), 1 / FS), abs(np.fft.fft(x * np.hanning(len(x)))); f0 = f[S.argmax()]; dp = np.angle(x[1:] * np.conj(x[:-1]) * np.exp(-2j * np.pi * f0 / FS))
        O["carrier"] = dict(n=len(x), late=late, f=float(f0), level=float(abs(x).mean()), max_step=float(np.degrees(abs(dp)).max()), rms_step=float(np.degrees(dp.std())), amp_spread=float(abs(x).std() / abs(x).mean())); print("carrier", O["carrier"], flush=True)
        s = syms(1); X, _ = spectrum(s, NH, 8e6); w = np.fft.ifft(X); h.stop(); h.tx(off, 38, .9 * w / abs(np.r_[w.real, w.imag]).max()); time.sleep(.1); x, late = m.stream(F0, FS, 6); h.stop(); z, _ = m.stream(F0, FS, .5); print("level", abs(x).mean(), "carrier off", abs(z).mean(), "clip", abs(np.r_[x.real, x.imag]).max())
    def demod(s):
        R, k = spectrum(s, P, FS); H = rrc_fft(P, FS, BD); t = np.arange(P) / FS; e2 = []; err = []; lag = []
        for a in range(0, len(x) - P + 1, P):
            g = x[a:a + P]; b = (9e9,)
            c = max((abs(C).max(), d, abs(C).argmax()) for d in np.arange(-3000, 3001, 25.) for C in [np.fft.ifft(np.fft.fft(g * np.exp(-2j * np.pi * d * t)) * np.conj(R))])
            for u in np.arange(-15, 16, 5.):
                Y = np.fft.fft(g * np.exp(-2j * np.pi * (c[1] + u) * t)) * H
                for v in np.arange(-.5, .51, .125): Z = np.zeros(NS, complex); np.add.at(Z, k % NS, Y * np.exp(2j * np.pi * k * (c[2] + v) / P)); r = np.fft.ifft(Z); r = r / np.vdot(s, r) * np.vdot(s, s); e = np.mean(abs(r - s) ** 2); b = min(b, (e, c[2] + v, c[1] + u, int(np.sum((np.sign(r.real) != np.sign(s.real)) | (np.sign(r.imag) != np.sign(s.imag))))))
            e2.append(b[0]); lag.append(b[1]); err.append(b[3])
        return e2, err, lag
    n = len(x) // P; e, r, l = demod(s); O["qpsk"] = dict(late=late, n=n * NS, evm=float(np.sqrt(np.mean(e))), worst=float(np.sqrt(max(e))), err=sum(r), lag=l); x = x[:20 * P]; w = demod(syms(2)); O["qpsk"]["wrong"] = float(np.sqrt(np.mean(w[0])))
    print("QPSK", {k: v for k, v in O["qpsk"].items() if k != "lag"}, "lag samples", l[0], l[n // 2], l[-1]); json.dump(O, open("../captures/exp39.json", "w")); m.reset()
