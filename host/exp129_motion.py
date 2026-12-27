"""Channel state information of ESP8266 frames as a motion sensor. usage: exp129_motion.py LABEL SECONDS. One burst of 12 frames every 0.2 s or so."""
import json, sys
from peer import *
from rfmon import *
def record(sec):
    p = Peer(); m = Mon(); m.reset(); m.cmd("ch", 11); p.ch(11); m.cmd("j", 3, 11); m.call("system_phy_set_max_tpw", 40); T, H, R = [], [], []; t0 = time.time()
    while time.time() - t0 < sec:
        p.clear(); t = time.time() - t0; send8266(m, 12, 3000, 100); c = [x for x in p.csi() if len(x[4]) == 64]
        if len(c) < 6: continue
        h = np.array([x[4] for x in c]); T.append(t); H.append(h); R.append(np.mean([x[2] for x in c]))
    m.reset(); return np.array(T), H, np.array(R)
def features(T, H):
    """per burst: mean normalised amplitude profile; change to the burst about 1 s earlier; spread inside the burst"""
    ok = np.mean([abs(h).mean(0) for h in H], 0) > 1; A = []; w = []
    for h in H: a = abs(h[:, ok]); a = a / np.linalg.norm(a, axis=1, keepdims=True); u = a.mean(0); A.append(u); w.append(np.sqrt(np.mean(np.sum((a - u) ** 2, 1))))
    A = np.array(A); k = max(1, round(1 / np.median(np.diff(T)))); return np.linalg.norm(A[k:] - A[:-k], axis=1), np.array(w), int(ok.sum())
if __name__ == "__main__":
    label, sec = sys.argv[1], float(sys.argv[2]); print("start", time.strftime("%H:%M:%S"), flush=True); T, H, R = record(sec); print("end", time.strftime("%H:%M:%S")); d, w, n = features(T, H)
    np.savez_compressed(f"../captures/exp129_{label}.npz", t=T, rssi=R, n=[len(h) for h in H], h=np.concatenate(H).astype(np.complex64))
    print(label, "bursts", len(T), "carriers", n, "rssi mean %.1f std %.2f range %.1f" % (R.mean(), R.std(), np.ptp(R)), "| change over 1 s: median %.4f p90 %.4f max %.4f" % (np.median(d), np.percentile(d, 90), d.max()), "| inside burst median %.4f" % np.median(w))
    b = np.array_split(np.arange(len(d)), 12); print("change per twelfth", [round(float(np.median(d[i])), 4) for i in b]); print("rssi per twelfth  ", [round(float(np.mean(R[i])), 1) for i in np.array_split(np.arange(len(R)), 12)])
