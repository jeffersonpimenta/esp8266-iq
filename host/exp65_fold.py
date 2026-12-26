"""Fold the stream of exp65 on the repetition period: fixed and random disturbances of the amplitude."""
from exp46_chip_fsk import *
msgs = [b"Hello ESP8266, this is a HackRF", b"raw IQ demodulated on the chip", b"packet three: 0123456789"]; R = 160e6 / 4354; w = wave(msgs); T = len(w) / FS
z = np.load("../captures/exp65.npz")["x"]; ref = abs(w)[(np.arange(int(T * R)) / R * FS).astype(int)] > .5; n = len(ref); print("period", n, "samples", round(T * 1e3, 1), "ms; edges of packets at", (np.flatnonzero(np.diff(ref.astype(int))) / R * 1e3).round(1).tolist())
for run, x in enumerate(z):
    a = abs(x); a = a / np.median(a[a > np.median(a) / 2]); k = int(len(a) / (T * R)) - 1; F = [a[int(round(j * T * R)):][:n] for j in range(k)]; M = np.median(F, 0)
    s = int(np.fft.ifft(np.fft.fft(M) * np.conj(np.fft.fft(ref.astype(float)))).real.argmax()); G = np.array([np.roll(f, -s) for f in F]); M = np.roll(M, -s); inside = ref & np.roll(ref, 6) & np.roll(ref, -6)
    dip = np.flatnonzero(inside & (M < .8)); g = np.split(dip, np.flatnonzero(np.diff(dip) > 3) + 1) if len(dip) else []
    print("run", run, "periods", k, "| fixed dips (ms, samples, depth):", [(round(q[0] / R * 1e3, 1), len(q), round(float(M[q].min()), 2)) for q in g][:8])
    r = inside & (abs(G - M) > .25); ev = []
    for j in range(k):
        q = np.flatnonzero(r[j]); ev += [(round((j * T + (e[0] + s) / R) * 1e3, 2), round((e[-1] - e[0] + 1) / R * 1e6), round(float(G[j][e].min()), 2), round(float(G[j][e].max()), 2)) for e in np.split(q, np.flatnonzero(np.diff(q) > 6) + 1) if len(e)]
    print("  random events:", len(ev), "| duration us", np.percentile([e[1] for e in ev], (10, 50, 90)).round().tolist() if ev else "", "| deeper than -30 %:", sum(e[2] < .7 for e in ev), "| first (ms, us, min, max):", ev[:10])
    t = np.sort([e[0] for e in ev]); print("  gaps ms:", np.diff(t).round(1)[:24].tolist())
