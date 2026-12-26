"""What limits the fast 64-QAM on the air? Many passes of the same signal: the part that repeats (distortion), the part that does not (noise),
and what a short linear equaliser removes (reflections, filters). For the old and the new words. Optional argument: Wi-Fi channel."""
from exp103_fast_fixed import *
CH = int(sys.argv[1]) if len(sys.argv) > 1 else 6; RF = FC + (CH - 6) * 5e6; m = Mon(); m.reset(); O = []; ns = 880; k = np.fft.fftfreq(P, 1 / P).astype(int); band = abs(k) < ns * .62; t = np.arange(P) / FS
with HackRF(fs=FS, bw=7000000) as h:
    for g in ((16, 40), (32, 30)) if CH == 6 else ((24, 24), (24, 30)):
        for tag, f in (("old", lambda x: polar(x, -3., 1)), ("new", lambda x: polar2(x, 65))):
            s = syms("qam64", ns, 70); x = wave(s); y = None; m.cmd("ch", CH)
            with Tone(m, 32, 0, 0):
                m.s.timeout = 6; go = threading.Event(); w = f(x); th = threading.Thread(target=lambda: (m.load(w), go.set(), m.cmd("u", hex(T1), len(w), 600))); th.start(); go.wait(5); time.sleep(.05); y = h.rx(RF, 90000, lna=g[0], vga=g[1]); th.join()
            tone_off = h.rx(RF, 40000, lna=g[0], vga=g[1]); X = np.fft.fft(x); R = np.where(band, X[k % NW], 0); f0 = 2437e6 - FC + 2.5e6; z = y * np.exp(-2j * np.pi * f0 * np.arange(len(y)) / FS)
            c = lambda g_, D: max((abs(C).max(), v, int(abs(C).argmax())) for v in D for C in [np.fft.ifft(np.fft.fft(g_ * np.exp(-2j * np.pi * v * t)) * np.conj(R))])
            _, df, i0 = c(z[8000:8000 + P], np.arange(-70e3, -35e3, 200.)); a = 8000 + i0; Z = []
            for n in range(17):
                seg = z[a + n * P:][:P]; _, v, j = c(seg, np.arange(df - 600, df + 601, 50.)); Y = np.fft.fft(seg * np.exp(-2j * np.pi * v * t)); j = (j + P // 2) % P - P // 2
                b = max((abs(np.vdot(R, Y * np.exp(2j * np.pi * k * d / P))), d) for d in np.arange(j - 1.5, j + 1.6, .1))[1]; Y = Y * np.exp(2j * np.pi * k * b / P) * band; Z.append(Y / (np.vdot(R, Y) / np.vdot(R, R)))
            Z = np.array(Z); n0 = np.linalg.norm(R); M_ = Z.mean(0); T_ = np.arange(-4, 5); A = R[:, None] * np.exp(-2j * np.pi * np.outer(k, T_) / P * 2); q = np.linalg.lstsq(A[band], M_[band], rcond=None)[0]
            r = dict(gain=g, words=tag, total=float(np.median(np.linalg.norm(Z - R, axis=1)) / n0), repeats=float(np.linalg.norm(M_ - R) / n0), changes=float(np.median(np.linalg.norm(Z - M_, axis=1)) / n0), repeats_after_equaliser=float(np.linalg.norm(M_ - A @ q) / n0), rms_on=float(np.sqrt(np.mean(abs(y) ** 2))), rms_off=float(np.sqrt(np.mean(abs(tone_off - tone_off.mean()) ** 2))))
            O.append(r); print({a_: (round(b_, 4) if isinstance(b_, float) else b_) for a_, b_ in r.items()}, flush=True)
m.reset(); json.dump(O, open("../captures/exp104" + (f"_ch{CH}" if CH != 6 else "") + ".json", "w"))
