"""Does 0x60009830 follow a HackRF carrier? Channel 6, several offsets, TX off as control."""
import json
from rfmon import *
from hackrf import HackRF
m = Mon(); m.cmd("ch", 6); C = 2437e6; rows = []
def shot(label, n=8):
    f = P = 0; pk = []
    for _ in range(n):
        d, fs = m.cap(ADC, 4096); x = iq(d); f, S = spec(x, fs); k = S.argmax()
        pk.append((f[k] / 1e6, S[k], S[k] - np.median(S), np.abs(x - x.mean()).std()))
    pk = np.array(pk); med = np.median(pk, 0)
    print(f"{label:>10} peaks MHz {np.round(pk[:,0],3)} level {med[1]:.1f} dBFS, over median {med[2]:.1f} dB", flush=True)
    rows.append(dict(label=label, peaks_mhz=pk[:,0].tolist(), dbfs=med[1], snr=med[2], fs=fs))
shot("off")
with HackRF() as h:
    h.tx(C, gain=20)
    for off in (-2.0, -1.0, 0.5, 1.5, 2.5):
        h.freq(C + off * 1e6); time.sleep(0.1); shot(f"{off:+}")
shot("off")
json.dump(rows, open("../captures/exp01.json", "w"), indent=1)
