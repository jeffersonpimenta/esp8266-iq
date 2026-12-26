"""docs/img/rx_qam.png from data/exp35.json"""
import json, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, numpy as np
from exp35_rx_qam import syms
D = [q for q in json.load(open("../data/exp35.json")) if q["r"] and q["kbd"] == 2000]; INK, SUB, BG, BLUE = "#191919", "#666666", "#ffffff", "#257de0"
fig, ax = plt.subplots(1, 2, figsize=(9, 4.9), facecolor=BG)
for a, q in zip(ax, D):
    r = np.array(q["r"]); i = np.unique(np.round(syms(int(q["M"] ** .5), 504), 6)); a.set_facecolor(BG)
    a.scatter(r[:, 0], r[:, 1], s=12, c=BLUE, edgecolors=BG, linewidths=.3, label="received", zorder=2); a.scatter(i.real, i.imag, s=44, c=INK, marker="+", linewidths=1.2, label="ideal", zorder=3)
    a.set(xlim=(-1.6, 1.6), ylim=(-1.6, 1.6), aspect="equal", xticks=(-1, 0, 1), yticks=(-1, 0, 1)); a.set_xlabel("I", color=SUB); a.set_ylabel("Q", color=SUB)
    a.set_title(f"{q['M']}-QAM: EVM {100*q['evm']:.1f} %, {q['err']} of {q['n']} symbols wrong", color=INK, fontsize=11, loc="left"); a.grid(color="#e4e3df", lw=.7); a.set_axisbelow(True); a.tick_params(colors=SUB, length=0); [s.set_visible(False) for s in a.spines.values()]
h, l = ax[0].get_legend_handles_labels(); fig.legend(h, l, loc="lower center", ncol=2, frameon=False, labelcolor=SUB, markerscale=1.8)
fig.suptitle("Sent by a HackRF at 2 MBd, received over the air as raw IQ by an ESP8266EX", color=INK, fontsize=12, x=.02, ha="left"); fig.tight_layout(rect=(0, .05, 1, .98)); fig.savefig("../docs/img/rx_qam.png", dpi=150)
