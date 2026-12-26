"""Why do single captures fail? Many raw captures of a known QAM signal, and of the empty channel. Saved for analysis (exp57_show.py)."""
import sys
from exp35_rx_qam import *
X, k = spectrum(syms(4, 252), P, FE); t = np.arange(4400) / FE; B = 144; nb = 4400 // B
def ideal(df, d):                                                    # received waveform for delay d (samples) and frequency df
    w = np.fft.ifft(X * np.exp(-2j * np.pi * k * d / P)); return np.tile(w, 4)[:4400] * np.exp(2j * np.pi * (OFF + df) * t)
def blocks(caps):
    """for each capture: match, complex gain, residual, all in blocks of 25.2 us"""
    rows = []
    for d in caps:
        x = iq(d); x = x - np.median(x.real) - 1j * np.median(x.imag); best = (0,)
        for a in range(0, 4400 - P, 720):                                # find the signal in the best part of the capture
            g = x[a:a + P]
            for df in np.arange(44e3, 58e3, 500.):
                C = np.fft.ifft(np.fft.fft(g * np.exp(-2j * np.pi * (OFF + df) * t[a:a + P])) * np.conj(X)); i = abs(C).argmax(); best = max(best, (float(abs(C[i]) / np.linalg.norm(g)), df, (i - a) % P))
        y = ideal(best[1], best[2]); gb = np.array([np.vdot(y[i * B:i * B + B], x[i * B:i * B + B]) / np.vdot(y[i * B:i * B + B], y[i * B:i * B + B]) for i in range(nb)])
        rx = x[:nb * B].reshape(nb, B); yy = y[:nb * B].reshape(nb, B); res = np.sqrt((abs(rx - gb[:, None] * yy) ** 2).mean(1)); rows.append((best[0], gb, res, np.sqrt((abs(rx) ** 2).mean(1))))
    G = np.array([abs(r[1]) for r in rows]); R = np.array([r[2] for r in rows]); g0, r0 = np.median(G), np.median(R)
    return rows, G, R, g0, r0, R > 3 * r0, abs(G / g0 - 1) > .3
if __name__ == "__main__":
    ch = int(sys.argv[1]) if len(sys.argv) > 1 else 6; N = int(sys.argv[2]) if len(sys.argv) > 2 else 90; F = 2407e6 + 5e6 * ch
    m = Mon(); m.reset(); m.cmd("ch", ch); s = syms(4, 252); D = {}
    with HackRF(fs=HS, bw=7000000) as h:
        h.tx(F + 2 * OFF, 38, wave(s)); time.sleep(.2); m.hold_gain(); m.baud(1500000); t0 = time.time()
        for tag in ("qam", "off"):
            if tag == "off": h.stop()
            L = []; tt = []
            for _ in range(N): tt.append(time.time() - t0); L.append(m.cap(ADC, 4400)[0])
            D[tag] = np.array(L); D["t_" + tag] = tt; print(tag, len(L), round(time.time() - t0, 1), "s", flush=True)
    m.reset(); np.savez_compressed(f"../captures/exp57_ch{ch}.npz", **D)
