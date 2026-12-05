"""
draw_map.py - Draw the small road network and the final delivery route.

    python draw_map.py            -> output/map_small_route.png

Node positions are fixed by hand (rough Gurugram layout) only for drawing;
the algorithms never use them.
"""

import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from courier.data_io import load_parcels, load_graph  # noqa: E402
from courier.planner import plan_delivery  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))

POS = {
    "Depot": (0, 0), "Sector14": (1.0, 2.4), "Udyog": (3.2, 0.3), "SohnaRoad": (1.2, -3.0),
    "MGRoad": (3.3, 3.0), "Sector29": (2.8, 4.6), "CyberHub": (4.5, 1.6), "DLFPhase3": (5.6, 0.0),
    "GolfCourse": (4.2, -2.4), "Badshahpur": (-0.2, -4.8), "Palam": (6.6, -1.6),
}


def main():
    parcels = load_parcels(os.path.join(HERE, "data", "parcels_small.csv"))
    g = load_graph(os.path.join(HERE, "data", "edges_small.csv"))
    r = plan_delivery(parcels, g, "Depot", 30, use_two_opt=True)
    route_edges = {tuple(sorted(e)) for e in zip(r.full_path, r.full_path[1:])}
    stops = set(r.stops)

    fig, ax = plt.subplots(figsize=(8.5, 7.5), dpi=150)
    drawn = set()
    for u in g.nodes():
        for v, w in g.neighbors(u):
            e = tuple(sorted((u, v)))
            if e in drawn:
                continue
            drawn.add(e)
            (x1, y1), (x2, y2) = POS[u], POS[v]
            on = e in route_edges
            ax.plot([x1, x2], [y1, y2], color="#257de0" if on else "#c8c8c8",
                    linewidth=3 if on else 1.5, zorder=1)
            ax.text((x1 + x2) / 2, (y1 + y2) / 2, f"{w:g}", fontsize=8, color="#444444",
                    ha="center", va="center", zorder=3,
                    bbox=dict(boxstyle="round,pad=0.15", fc="white", ec="none"))
    for n, (x, y) in POS.items():
        if n == "Depot":
            color, size = "#191919", 260
        elif n in stops:
            color, size = "#f47230", 200
        else:
            color, size = "#bbbbbb", 140
        ax.scatter([x], [y], s=size, color=color, edgecolor="white", linewidth=2, zorder=4)
        ax.text(x, y + 0.38, n, ha="center", fontsize=9, color="#191919", zorder=5)

    order = " → ".join(r.final_tour)
    ax.set_title(f"Small dataset: road map and final route ({r.final_length:g} km)\n{order}",
                 loc="left", fontsize=10, color="#191919")
    ax.scatter([], [], s=80, color="#191919", label="Depot")
    ax.scatter([], [], s=80, color="#f47230", label="Delivery stop")
    ax.scatter([], [], s=80, color="#bbbbbb", label="Other location")
    ax.plot([], [], color="#257de0", linewidth=3, label="Roads driven")
    ax.legend(frameon=False, fontsize=8, loc="lower right")
    ax.set_ylim(-5.4, 5.4)
    ax.set_axis_off()
    ax.set_aspect("equal")
    fig.tight_layout()
    out = os.path.join(HERE, "output", "map_small_route.png")
    fig.savefig(out)
    print("saved", out)


if __name__ == "__main__":
    main()
