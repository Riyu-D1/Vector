"""rebuild/lighten/plot_pockets.py - draw section + pockets for each out/*.json (review aid)."""
import glob, json, os, sys
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from shapely import wkt
H = os.path.dirname(os.path.abspath(__file__))
fs = sorted(glob.glob(os.path.join(H, "out", "*.json")))
fig, axs = plt.subplots(1, len(fs), figsize=(4 * len(fs), 6))
for ax, f in zip(axs if len(fs) > 1 else [axs], fs):
    r = json.load(open(f))
    F = wkt.loads(r["section_wkt"])
    for g in (F.geoms if hasattr(F, "geoms") else [F]):
        ax.fill(*g.exterior.xy, color="0.8")
        for i in g.interiors:
            ax.fill(*zip(*i.coords), color="w")
    for p in r["pockets_wkt"]:
        g = wkt.loads(p); ax.fill(*g.exterior.xy, color="tab:red", alpha=0.6)
    ax.set_aspect("equal"); ax.set_title("%s\n-%.2f cc" % (r["name"], r["saved_cc"]), fontsize=8)
fig.tight_layout(); fig.savefig(os.path.join(H, "pockets.png"), dpi=70)
