"""
data_io.py - Loading datasets and generating random test data.

File formats (plain CSV so they can be opened in Excel):

parcels_*.csv : parcel_id,weight,value,deadline,priority,destination
edges_*.csv   : from,to,distance_km
"""

import csv
import random

from .models import Parcel, Graph


def load_parcels(path):
    parcels = []
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            parcels.append(Parcel(
                parcel_id=row["parcel_id"].strip(),
                weight=int(row["weight"]),
                value=int(row["value"]),
                deadline=int(row["deadline"]),
                priority=int(row["priority"]),
                destination=row["destination"].strip(),
            ))
    return parcels


def load_graph(path):
    g = Graph()
    with open(path, newline="", encoding="utf-8") as f:
        for row in csv.DictReader(f):
            g.add_edge(row["from"].strip(), row["to"].strip(), float(row["distance_km"]))
    return g


def save_parcels(parcels, path):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["parcel_id", "weight", "value", "deadline", "priority", "destination"])
        for p in parcels:
            w.writerow([p.parcel_id, p.weight, p.value, p.deadline, p.priority, p.destination])


def save_graph(graph, path):
    seen = set()
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["from", "to", "distance_km"])
        for u in graph.nodes():
            for v, d in graph.neighbors(u):
                edge = tuple(sorted((u, v)))
                if edge not in seen:
                    seen.add(edge)
                    w.writerow([u, v, d])


# ---------------------------------------------------------------------------
# Random data generators (used for the "larger dataset" tests and benchmarks)
# ---------------------------------------------------------------------------
def random_graph(num_nodes, extra_edges_per_node=2, seed=None, depot="Depot"):
    """Connected random road network.

    First a random spanning tree is built (guarantees every node is
    reachable), then extra random roads are added to create alternatives.
    """
    rng = random.Random(seed)
    names = [depot] + [f"N{i:03d}" for i in range(1, num_nodes)]
    g = Graph()
    for n in names:
        g.add_node(n)
    # spanning tree: connect each new node to a random earlier node
    for i in range(1, num_nodes):
        j = rng.randrange(0, i)
        g.add_edge(names[i], names[j], rng.randint(1, 20))
    # extra edges
    for _ in range(num_nodes * extra_edges_per_node):
        a, b = rng.sample(names, 2)
        g.add_edge(a, b, rng.randint(1, 20))
    return g


def random_parcels(num_parcels, destinations, seed=None):
    rng = random.Random(seed)
    parcels = []
    for i in range(1, num_parcels + 1):
        parcels.append(Parcel(
            parcel_id=f"P{i:04d}",
            weight=rng.randint(1, 15),
            value=rng.randint(10, 120),
            deadline=rng.randint(10, 20),       # hour of the day
            priority=rng.randint(1, 3),
            destination=rng.choice(destinations),
        ))
    return parcels
