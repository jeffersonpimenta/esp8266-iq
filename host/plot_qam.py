"""docs/img/tx_constellation.png from data/exp11.json"""
import json, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, numpy as np
from exp11_qam import syms
D = json.load(open("../data/exp11.json")); INK, SUB, BG, BLUE = "#191919", "#666666", "#ffffff", "#257de0"
fig, ax = plt.subplots(1, 2, figsize=(9, 4.9), facecolor=BG)
for a, (k, n) in zip(ax, (("qpsk", "QPSK"), ("qam16", "16-QAM"))):
    r = np.array(D[k]["r"]); i = np.unique(np.round(syms(k), 6)); a.set_facecolor(BG)
    a.scatter(r[:, 0], r[:, 1], s=34, c=BLUE, edgecolors=BG, linewidths=.8, label="received", zorder=2)
    a.scatter(i.real, i.imag, s=60, c=INK, marker="+", linewidths=1.4, label="ideal", zorder=3)
    a.set(xlim=(-1.6, 1.6), ylim=(-1.6, 1.6), aspect="equal", xticks=(-1, 0, 1), yticks=(-1, 0, 1)); a.set_xlabel("I", color=SUB); a.set_ylabel("Q", color=SUB)
    a.set_title(f"{n}: EVM {100*D[k]['evm']:.1f} %, {D[k]['errors']} of 350 symbols wrong", color=INK, fontsize=11, loc="left"); a.grid(color="#e4e3df", lw=.7); a.set_axisbelow(True)
    a.tick_params(colors=SUB, length=0); [s.set_visible(False) for s in a.spines.values()]
h, l = ax[0].get_legend_handles_labels(); fig.legend(h, l, loc="lower center", ncol=2, frameon=False, labelcolor=SUB)
fig.suptitle("Transmitted by an ESP8266EX at 250 kBd, received over the air by a HackRF", color=INK, fontsize=12, x=.02, ha="left")
fig.tight_layout(rect=(0, .05, 1, .98)); fig.savefig("../docs/img/tx_constellation.png", dpi=150)
