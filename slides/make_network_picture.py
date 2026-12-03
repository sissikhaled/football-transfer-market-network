"""Draw the whole transfer network in one picture, for the deck.

Every club with a paid transfer (2015/16 – 2025/26) is a dot, every pair of clubs that traded is a line.
Dot size = money the club moved (in + out); line width and brightness = fees paid between the two clubs.
Colours follow the ladder groups. The picture has a transparent background so it sits on the deck's dark slides.

Run from the repo root:  .venv/bin/python slides/make_network_picture.py
Writes slides/assets/network_full.png and prints the numbers shown next to it.
"""
from __future__ import annotations

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.patheffects as pe
import matplotlib.pyplot as plt
import networkx as nx
import numpy as np
import pandas as pd
from matplotlib.collections import LineCollection

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "slides" / "assets" / "network_full.png"

GROUPS = {  # ladder group -> colour (deck palette)
    "England": "#F2EBDD",
    "Rest of the Big-5": "#B8AE96",
    "Stepping stones": "#9AA05E",
    "South America": "#C9A86A",
    "Everyone else": "#6E6A5E",
}
BIG5 = {"Germany", "France", "Spain", "Italy"}
STEPS = {"Portugal", "Netherlands", "Belgium", "Austria", "Denmark"}
SOUTH_AM = {"Brazil", "Argentina", "Colombia", "Uruguay", "Chile", "Paraguay", "Ecuador", "Peru", "Venezuela", "Bolivia"}


def group(country) -> str:
    if country == "England":
        return "England"
    if country in BIG5:
        return "Rest of the Big-5"
    if country in STEPS:
        return "Stepping stones"
    if country in SOUTH_AM:
        return "South America"
    return "Everyone else"


t = pd.read_csv(ROOT / "data" / "processed" / "transfers_clean.csv")
p = t[t.is_paid]

# one node per club, one weighted edge per (seller, buyer) pair
edges = p.groupby(["from_club_id", "to_club_id"]).transfer_fee.sum().reset_index()
country = pd.concat([p[["from_club_id", "from_country"]].set_axis(["club", "country"], axis=1),
                     p[["to_club_id", "to_country"]].set_axis(["club", "country"], axis=1)])
country = country.dropna().drop_duplicates("club").set_index("club").country
name = pd.concat([p[["from_club_id", "from_club_name"]].set_axis(["club", "name"], axis=1),
                  p[["to_club_id", "to_club_name"]].set_axis(["club", "name"], axis=1)]).drop_duplicates("club").set_index("club").name
volume = (p.groupby("from_club_id").transfer_fee.sum().add(p.groupby("to_club_id").transfer_fee.sum(), fill_value=0))

G = nx.Graph()
for a, b, fee in edges.itertuples(index=False):
    w = np.log1p(fee / 1e6)
    if G.has_edge(a, b):
        G[a][b]["fee"] += fee
        G[a][b]["weight"] = np.log1p(G[a][b]["fee"] / 1e6)
    else:
        G.add_edge(a, b, fee=fee, weight=w)

print(f"{len(p):,} paid transfers · {G.number_of_nodes():,} clubs · {len(edges):,} directed links · "
      f"€{p.transfer_fee.sum() / 1e9:.1f}bn · {country.reindex(list(G.nodes)).nunique()} countries")

pos = nx.spring_layout(G, weight=None, k=0.05, iterations=300, seed=11)
xy = np.array([pos[n] for n in G.nodes])
# fisheye: spread the crowded centre and pull the far-out clubs in, keeping each club's direction
c0 = np.median(xy, axis=0)
d = xy - c0
r = np.linalg.norm(d, axis=1)
rank = r.argsort().argsort() / (len(r) - 1)          # 0 = centre, 1 = outermost
xy = d / np.maximum(r, 1e-9)[:, None] * (rank ** 0.5)[:, None] * np.array([1.35, 1.0])
pos = {n: xy[i] for i, n in enumerate(G.nodes)}

fig = plt.figure(figsize=(8.4, 6.0), dpi=300)
ax = fig.add_axes([0, 0, 1, 1])
ax.set_axis_off()
fig.patch.set_alpha(0)

ed = sorted(G.edges(data=True), key=lambda e: e[2]["fee"])
fees = np.array([d["fee"] for *_, d in ed]) / 1e6
segs = [(pos[a], pos[b]) for a, b, _ in ed]
widths = 0.12 + 1.6 * np.sqrt(fees / fees.max())
alphas = np.clip(0.05 + 0.55 * np.sqrt(fees / fees.max()), 0, 0.6)
cols = [(0.949, 0.922, 0.867, a) for a in alphas]
ax.add_collection(LineCollection(segs, linewidths=widths, colors=cols, zorder=1))

nodes = sorted(G.nodes, key=lambda n: volume.get(n, 0))
vol = np.array([volume.get(n, 0) for n in nodes]) / 1e6
ax.scatter([pos[n][0] for n in nodes], [pos[n][1] for n in nodes],
           s=1.5 + 110 * np.sqrt(vol / vol.max()),
           c=[GROUPS[group(country.get(n))] for n in nodes], linewidths=0.4, edgecolors="#1C1D1A", zorder=2)

placed = []
for n in sorted(G.nodes, key=lambda n: -volume.get(n, 0))[:14]:      # name the biggest clubs, skipping crowded spots
    x, y = pos[n]
    if len(placed) == 6 or any(abs(x - a) < 0.17 and abs(y - b) < 0.06 for a, b in placed):
        continue
    placed.append((x, y))
    ax.text(x, y + 0.022, name[n], color="#F2EBDD", fontsize=6.5, fontstyle="italic", family="Georgia",
            ha="center", va="bottom", zorder=3,
            path_effects=[pe.withStroke(linewidth=2.2, foreground="#1C1D1A")])

ax.set_xlim(xy[:, 0].min() - 0.02, xy[:, 0].max() + 0.02)
ax.set_ylim(xy[:, 1].min() - 0.02, xy[:, 1].max() + 0.04)
ax.set_aspect("equal", adjustable="datalim")
fig.savefig(OUT, transparent=True)
print("wrote", OUT)
for g in GROUPS:
    members = [n for n in G.nodes if group(country.get(n)) == g]
    print(f"  {g}: {len(members)} clubs, €{sum(volume.get(n, 0) for n in members) / 2e9:.1f}bn moved (in+out)/2")
