"""Residual of each capture against the known signal, in blocks of 25 us. usage: exp57_show.py CH"""
import sys, json
from exp57_failures import *
ch = int(sys.argv[1]); z = np.load(f"../captures/exp57_ch{ch}.npz"); rows, G, Rz, g0, r0, badR, badG = blocks(z["qam"])
off = np.array([np.sqrt((abs((q := iq(d)) - np.median(q.real) - 1j * np.median(q.imag))[:nb * B].reshape(nb, B) ** 2).mean(1)) for d in z["off"]]); n0 = np.median(off)
badR, badG = Rz > 3 * r0, abs(G / g0 - 1) > .3
print(f"channel {ch}: median gain {g0:.3g}, residual {r0:.1f}, empty channel {n0:.1f} LSB")
print("captures with a bad block:", int((badR | badG).any(1).sum()), "of", len(G), "| bad blocks:", int((badR | badG).sum()), "of", G.size, "| residual high, signal intact:", int((badR & ~badG).sum()), "| signal changed, residual normal:", int((badG & ~badR).sum()), "| both:", int((badR & badG).sum()))
print("empty channel: captures with activity:", int((off > 3 * n0).any(1).sum()), "of", len(off), "| blocks:", int((off > 3 * n0).sum()), "of", off.size)
for i in np.flatnonzero((badR | badG).any(1))[:14]: print(i, "corr %.2f" % rows[i][0], "gain", " ".join(f"{v/g0:.1f}" for v in G[i]), "| res", " ".join(f"{v/r0:.0f}" for v in Rz[i]))
json.dump(dict(channel=ch, captures=len(G), bad_captures=int((badR | badG).any(1).sum()), residual_only=int((badR & ~badG).sum()), signal_only=int((badG & ~badR).sum()), both=int((badR & badG).sum()), blocks=int(G.size), off_captures=int((off > 3 * n0).any(1).sum()), off_blocks=int((off > 3 * n0).sum()), off_total=int(off.size)), open(f"../captures/exp57_ch{ch}.json", "w"))
