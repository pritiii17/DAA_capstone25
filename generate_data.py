"""
generate_data.py - Create the medium and large test datasets.

Run from the project root:
    python data/generate_data.py

A fixed random seed is used so the same files are produced every time
(results in the report can be reproduced exactly).
"""

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from courier.data_io import random_graph, random_parcels, save_graph, save_parcels  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))

DATASETS = {
    # name   : (locations, parcels, seed)
    "medium": (60, 150, 11),
    "large": (400, 1500, 22),
}

if __name__ == "__main__":
    for name, (n_nodes, n_parcels, seed) in DATASETS.items():
        g = random_graph(n_nodes, extra_edges_per_node=2, seed=seed)
        dests = [n for n in g.nodes() if n != "Depot"]
        parcels = random_parcels(n_parcels, dests, seed=seed)
        save_graph(g, os.path.join(HERE, f"edges_{name}.csv"))
        save_parcels(parcels, os.path.join(HERE, f"parcels_{name}.csv"))
        print(f"{name:<7}: {g.num_nodes()} locations, {g.num_edges()} roads, {len(parcels)} parcels")
