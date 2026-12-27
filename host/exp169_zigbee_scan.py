"""Listens on the 16 channels of 802.15.4 with the ESP32-S3 (receive only). Counts captures, preambles, start delimiters and good checksums; no content is printed. Arguments: seconds per channel, gain, tag, threshold over the quiet level."""
import json, sys, collections
from s3burst import *
import zigbee as Z
T = float(sys.argv[1]); G = int(sys.argv[2]); tag = sys.argv[3]; K = float(sys.argv[4]) if len(sys.argv) > 4 else 2.; p = Peer3(); p.reset(); p.ch(6); O = []; KEEP = []
FT = {0: "beacon", 1: "data", 2: "ack", 3: "command"}
try:
    for ch in range(11, 27):
        tune(p, 2405 + 5 * (ch - 11), G); q = level(p); Y = []; t0 = time.time(); none = 0
        while time.time() - t0 < T:
            r = wait(p, K * q[0], 500, extra=1)
            if r: Y.append((r[0] - r[0].mean()).astype(np.complex64))
            else: none += 1
        D = [Z.decode(y, 3e6) for y in Y]; good = [z for z in D if z.get("crc")]; o = dict(ch=ch, gain=G, captures=len(Y), empty=none, preamble=sum(z["score"] >= .6 for z in D), sfd=sum("sfd" in z for z in D), crc_ok=len(good), cut=sum("sfd" in z and "crc" not in z for z in D), best=round(max([z["score"] for z in D], default=0), 2), types=dict(collections.Counter(FT.get(z["psdu"][0] & 7, "?") for z in good))); O.append(o); print(o, flush=True); KEEP += [y for y, z in zip(Y, D) if "sfd" in z][:5]
finally: p.wr(T1S3, 1 << 29); p.call("phy_force_rx_gain", 0, 0); p.reset()
json.dump(O, open(f"../captures/exp169_{tag}.json", "w"))
if KEEP: np.save(f"../captures/exp169_{tag}_raw.npy", np.array(KEEP))
