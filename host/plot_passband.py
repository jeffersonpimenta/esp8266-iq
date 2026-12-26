"""docs/img/rx_passband.png from data/exp18.json"""
import json, matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, numpy as np
D = json.load(open("../data/exp18.json")); f = np.array([float(k) for k in D["bw"]]); y = np.array([v[0] for v in D["bw"].values()]); INK, SUB, BLUE = "#191919", "#666666", "#257de0"
fig, a = plt.subplots(figsize=(8, 3.9), facecolor="white"); a.plot(f, y, color=BLUE, lw=2, solid_capstyle="round")
a.axhline(D["off"][0], color=SUB, lw=1, ls=(0, (4, 3))); a.text(0, D["off"][0] + 1.5, "carrier off", color=SUB, ha="center")
a.set(xlim=(-16, 16), ylim=(-80, 0), xticks=range(-15, 16, 5), yticks=range(-80, 1, 20)); a.set_xlabel("Carrier offset from channel 6, MHz", color=SUB); a.set_ylabel("Received level, dBFS", color=SUB)
a.set_title("ESP8266 receiver passband, gain held, HackRF carrier over the air", color=INK, fontsize=11, loc="left"); a.grid(axis="y", color="#e4e3df", lw=.7); a.tick_params(colors=SUB, length=0); [s.set_visible(False) for s in a.spines.values()]
fig.tight_layout(); fig.savefig("../docs/img/rx_passband.png", dpi=150)
