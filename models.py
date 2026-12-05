"""
models.py - Basic data structures used across the Mini-Courier Planner.

Parcel : one package that has to be delivered.
Graph  : the city road network (weighted, undirected, adjacency list).
"""

from dataclasses import dataclass


@dataclass
class Parcel:
    """One parcel waiting at the depot.

    parcel_id   : unique label, e.g. "P01"
    weight      : weight in kg (integer, needed by the knapsack DP table)
    value       : delivery value / revenue earned if this parcel is delivered
    deadline    : latest delivery time in hours from start of day (smaller = more urgent)
    priority    : 1 = normal, 2 = express, 3 = critical (higher = more important)
    destination : graph node where the parcel must be delivered
    """
    parcel_id: str
    weight: int
    value: int
    deadline: int
    priority: int
    destination: str

    def sort_key(self):
        """Key used to order parcels.

        Earliest deadline first; when two deadlines are equal the
        higher priority comes first (so we negate priority).
        """
        return (self.deadline, -self.priority)


class Graph:
    """Weighted undirected graph stored as an adjacency list.

    Example:  adj = { "D": [("A", 4), ("B", 2)], "A": [("D", 4)], ... }
    Space: O(V + E). An adjacency list is chosen over a matrix because
    road networks are sparse (each junction touches only a few roads).
    """

    def __init__(self):
        self.adj = {}

    def add_node(self, node):
        if node not in self.adj:
            self.adj[node] = []

    def add_edge(self, u, v, w):
        """Add a two-way road between u and v with length w (km)."""
        if w < 0:
            raise ValueError("Dijkstra's algorithm needs non-negative edge weights")
        self.add_node(u)
        self.add_node(v)
        self.adj[u].append((v, w))
        self.adj[v].append((u, w))

    def neighbors(self, u):
        return self.adj.get(u, [])

    def nodes(self):
        return list(self.adj.keys())

    def num_nodes(self):
        return len(self.adj)

    def num_edges(self):
        # every undirected edge is stored twice
        return sum(len(n) for n in self.adj.values()) // 2

    def __contains__(self, node):
        return node in self.adj
