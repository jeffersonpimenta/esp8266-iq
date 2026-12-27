"""Sample rate of the estimator from the run length data of exp149: level = A |sinc(offset n / rate)|, offset = first + 39.06 kHz x fraction."""
import numpy as np
N = np.array([512, 1024, 2048, 4096, 8192, 16384]); V = np.array([[2430.7,1966.4,641.2,501.9,124.3,106.5],[1831.8,288.6,286.2,227.6,57.7,48.0],[960.7,561.3,180.2,153.0,34.1,32.8],[158.5,133.6,126.2,109.7,27.9,23.5]])
R = []
for fs in (20e6, 40e6, 80e6, 160e6):
    b = (9e9,)
    for d in np.arange(-150e3, 150e3, 500):
        for A in np.geomspace(1500, 12000, 60): e = np.mean((A * abs(np.sinc((d + 39062.5 * np.arange(4)[:, None]) * N / fs)) - V) ** 2) ** .5; b = min(b, (e, d, A))
    R.append((fs / 1e6, b)); print("%.0f MSa/s: rms error %.0f, offset %.1f kHz, A %.0f" % (fs / 1e6, b[0], b[1] / 1e3, b[2]))
