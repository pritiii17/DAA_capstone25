"""
shortest_path.py - Phase 3 (part 1): Dijkstra's single-source shortest paths.

Dijkstra (binary heap version)
  1. dist[source] = 0, every other dist = infinity.
  2. Push (0, source) into a min-heap.
  3. Pop the node u with the smallest distance. If it is already
     finalised, skip it (a stale heap entry).
  4. For every road (u, v, w): if dist[u] + w < dist[v], update
     dist[v], remember prev[v] = u and push (dist[v], v).   <- "relaxation"
  5. Repeat until the heap is empty.

Greedy choice: the closest unfinished node can never get shorter later,
because all edge weights are non-negative. That is why negative weights
are not allowed.

Time  : O((V + E) log V) with a binary heap
Space : O(V) for dist / prev / heap (plus the graph itself)

A simple O(V^2) array version (no heap) is also included so the two can
be compared in the performance phase.
"""

import heapq

INF = float("inf")


def dijkstra(graph, source):
    """Return (dist, prev) dictionaries from `source` to every node."""
    if source not in graph:
        raise KeyError(f"source node {source!r} not in graph")

    dist = {node: INF for node in graph.nodes()}
    prev = {node: None for node in graph.nodes()}
    dist[source] = 0
    visited = set()
    heap = [(0, source)]

    while heap:
        d, u = heapq.heappop(heap)
        if u in visited:          # stale entry, a shorter one was already used
            continue
        visited.add(u)
        for v, w in graph.neighbors(u):
            new_d = d + w
            if new_d < dist[v]:   # relaxation step
                dist[v] = new_d
                prev[v] = u
                heapq.heappush(heap, (new_d, v))
    return dist, prev


def dijkstra_array(graph, source):
    """Classic O(V^2) Dijkstra without a heap (for comparison only)."""
    nodes = graph.nodes()
    dist = {node: INF for node in nodes}
    prev = {node: None for node in nodes}
    dist[source] = 0
    unvisited = set(nodes)

    while unvisited:
        # linear scan for the closest unvisited node: O(V)
        u = min(unvisited, key=lambda n: dist[n])
        if dist[u] == INF:
            break                 # remaining nodes are unreachable
        unvisited.remove(u)
        for v, w in graph.neighbors(u):
            if v in unvisited and dist[u] + w < dist[v]:
                dist[v] = dist[u] + w
                prev[v] = u
    return dist, prev


def reconstruct_path(prev, source, target):
    """Follow prev[] pointers back from target to source."""
    path = []
    node = target
    while node is not None:
        path.append(node)
        if node == source:
            break
        node = prev[node]
    path.reverse()
    if not path or path[0] != source:
        return []                 # target is unreachable
    return path


def all_pairs_between(graph, points):
    """Run Dijkstra once from every point of interest.

    Returns
      dist_matrix[a][b] : shortest road distance from a to b
      prev_maps[a]      : prev[] map from source a (to rebuild real paths)

    Only |points| runs are needed (not |V|), so cost is
    O(k * (V + E) log V) where k = number of delivery points + depot.
    """
    dist_matrix = {}
    prev_maps = {}
    for p in points:
        dist, prev = dijkstra(graph, p)
        dist_matrix[p] = {q: dist[q] for q in points}
        prev_maps[p] = prev
    return dist_matrix, prev_maps
