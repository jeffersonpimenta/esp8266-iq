"""When does the AGC of the ESP32-S3 lose frames? Free and forced gain in turn, 20 marked frames each, on several channels; and the gain index of the hardware (0x6001c08c bits 18:12) sampled fast in between."""
import json, sys
from peer import *
from rfmon import *
p = Peer3(); p.reset(); m = Mon(); m.reset(); O = []; T = float(sys.argv[1]) if len(sys.argv) > 1 else 50
def rx(n=20): p.clear(); b = send8266(m, n, 1500); time.sleep(.005); d, c = p.frames(); return len(np.unique(d[:, 1])) / max(1, n - b), (float(np.median(d[:, 2])) if len(d) else None)
def gain(n=8192): w, fs = p.cap(0x6001c08c, n); g = w >> 12 & 127; return g, fs
try:
    p.ch(11); m.cmd("ch", 11)
    for f in (10, 30, 50, 70): p.call("phy_force_rx_gain", 1, f); g, fs = gain(2048); print("forced", f, "index read", np.unique(g).tolist()[:6], end="; ")
    p.call("phy_force_rx_gain", 0, 0); print("rate %.1f MHz" % (fs / 1e6)); t0 = time.time(); k = 0
    while time.time() - t0 < T:
        ch = (11, 6, 1, 13)[k % 4]; k += 1; p.ch(ch); m.cmd("ch", ch); time.sleep(.03); g, fs = gain(); q = np.percentile(g, (1, 50, 99)).tolist(); a = rx(); p.call("phy_force_rx_gain", 1, 30); b = rx(); p.call("phy_force_rx_gain", 0, 0); c = rx(); O.append(dict(t=round(time.time() - t0, 2), ch=ch, free=a, forced=b, free2=c, idx=q, changes=int((np.diff(g.astype(int)) != 0).sum())))
finally: p.reset(); m.reset(); json.dump(O, open("../captures/exp170.json", "w"))
for ch in (11, 6, 1, 13): S = [o for o in O if o["ch"] == ch]; print("ch", ch, "n", len(S), "free", [round(o["free"][0], 2) for o in S], "forced mean %.2f" % np.mean([o["forced"][0] for o in S]), "free after forced", [round(o["free2"][0], 2) for o in S], "| idx median", [int(o["idx"][1]) for o in S][:12], "changes", [o["changes"] for o in S][:12])
