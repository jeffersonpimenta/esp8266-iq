"""Bluetooth LE advertising around us at three receiver gains, received by the ESP32-S3 through its estimator: energy trigger on the chip, decoding with CRC on the PC. Prints counts, never addresses."""
import json, sys, collections, hashlib
from s3burst import *
from ble import *
p = Peer3(); p.reset(); p.ch(6); O = []; T = float(sys.argv[1]) if len(sys.argv) > 1 else 5.5; RAW = []
try:
    for mhz in (2402, 2426, 2480):
        best = None
        for g in (10, 30, 60):
            tune(p, mhz, g); q = level(p); th = 2.2 * q[0]; t0 = time.time(); n = 0; none = 0; late = 0; D = []; lv = []
            while time.time() - t0 < T:
                r = wait(p, th, 1000)
                if r is None: none += 1; continue
                y, fs, us, l, part = r; n += 1; late += l; y = y - np.median(y.real) - 1j * np.median(y.imag); d = decode(y, fs, CHANNEL[mhz]); D += d
                if len(RAW) < 90: RAW.append(y.astype(np.complex64))
                for z in d:
                    if z["crc"]: i = int(z["start"] * fs / 1e6); lv.append(20 * np.log10(abs(y[i:i + 200]).mean()))
            good = [z for z in D if z["crc"]]; dev = {hashlib.sha256(z["pdu"][2:8]).hexdigest()[:8] for z in good}
            o = dict(mhz=mhz, gain=g, quiet=[float(v) for v in q], triggers=n, empty=none, late=late, part=part, access=len(D), crc_ok=len(good), crc_bad=sum(z["crc"] is False for z in D), cut=sum(z["crc"] is None for z in D), devices=len(dev), ids=sorted(dev), level_db=[round(float(v)) for v in (np.percentile(lv, (0, 50, 100)) if lv else [])], types=dict(collections.Counter(z["type"] for z in good)), cfo_khz=[round(float(v) / 1e3, 1) for v in (np.percentile([z["cfo"] for z in good], (0, 50, 100)) if good else [])], dev_khz=round(float(np.median([z["dev"] for z in good])) / 1e3) if good else None); O.append(o); print({k: v for k, v in o.items() if k not in ('ids', 'quiet', 'part', 'empty')}, flush=True)
finally: p.wr(T1S3, 1 << 29); p.call("phy_force_rx_gain", 0, 0); p.reset()
A = [i for o in O for i in o["ids"]]; print("devices in all:", len(set(A)), "| on more than one channel:", sum(len({o["mhz"] for o in O if i in o["ids"]}) > 1 for i in set(A)))
[o.pop("ids") for o in O]; json.dump(O, open("../captures/exp167.json", "w")); np.save("../captures/exp167_raw.npy", np.array(RAW))
