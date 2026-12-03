"""Plot the MD80 v3.0 component bodies from solids.json (probe.py) in KiCad page coordinates
(x = 150 + X, y = 100 - Y), top side and bottom side, each body labelled with its index and plan size.
Also writes md80_parts.csv: index, side, KiCad x/y centre, plan size, height.
"""
import csv
import json
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle

here = os.path.dirname(os.path.abspath(__file__))
rows = json.load(open(os.path.join(here, "solids.json")))
parts = []
for r in rows:
    if r["i"] == 0:
        continue
    (x0, y0, z0), (x1, y1, z1) = r["min"], r["max"]
    if max(r["size"][:2]) > 20 or x1 < -32 or x0 > 30 or y1 < -30 or y0 > 30:
        continue
    if z0 >= 1.59:
        side = "F"
    elif z1 <= 0.01:
        side = "B"
    else:
        side = "THT"
    parts.append(dict(i=r["i"], side=side, kx0=150 + x0, kx1=150 + x1, ky0=100 - y1, ky1=100 - y0,
                      w=x1 - x0, h=y1 - y0, dz=r["size"][2]))
with open(os.path.join(here, "md80_parts.csv"), "w", newline="") as f:
    w = csv.writer(f)
    w.writerow(["i", "side", "x", "y", "w", "h", "height"])
    for p in parts:
        w.writerow([p["i"], p["side"], round((p["kx0"] + p["kx1"]) / 2, 2), round((p["ky0"] + p["ky1"]) / 2, 2),
                    round(p["w"], 2), round(p["h"], 2), round(p["dz"], 2)])
fig, axs = plt.subplots(1, 2, figsize=(22, 11))
for ax, side, title in ((axs[0], "F", "MD80 v3.0 top (as seen from top)"),
                        (axs[1], "B", "MD80 v3.0 bottom (seen from top, x not mirrored)")):
    ax.add_patch(Circle((150, 100), 27.5, fill=False, ec="0.6"))
    for hx, hy in ((134.5, 84.5), (165.5, 84.5), (134.5, 115.5), (165.5, 115.5)):
        ax.add_patch(Circle((hx, hy), 1.6, fill=False, ec="k"))
    for p in parts:
        if p["side"] not in (side, "THT"):
            continue
        c = "tab:blue" if p["side"] == side else "tab:gray"
        ax.add_patch(Rectangle((p["kx0"], p["ky0"]), p["w"], p["h"], fc=c, alpha=0.35, ec=c))
        if p["w"] * p["h"] > 1.0:
            ax.text((p["kx0"] + p["kx1"]) / 2, (p["ky0"] + p["ky1"]) / 2, f"{p['i']}\n{p['w']:.1f}x{p['h']:.1f}",
                    ha="center", va="center", fontsize=6)
    ax.set_xlim(119, 179)
    ax.set_ylim(129, 71)
    ax.set_aspect("equal")
    ax.grid(alpha=0.3)
    ax.set_title(title)
fig.tight_layout()
fig.savefig(os.path.join(here, "md80_placement.png"), dpi=80, facecolor="white")
print(len(parts), "bodies;", sum(p["side"] == "F" for p in parts), "top,", sum(p["side"] == "B" for p in parts),
      "bottom,", sum(p["side"] == "THT" for p in parts), "through")
