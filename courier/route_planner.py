"""
route_planner.py - Phase 3 (part 2): Overall delivery route.

Visiting every delivery point once and returning to the depot with the
minimum total distance is the Travelling Salesman Problem (TSP), which is
NP-hard: the exact answer needs O(n!) brute force or O(n^2 * 2^n) DP.

Nearest-Neighbour (NN) approximation (greedy)
  1. Start at the depot.
  2. Repeatedly go to the closest stop that has not been visited yet.
  3. After all stops are visited, return to the depot.
  Time: O(k^2) for k stops (given the distance matrix from Dijkstra).
  NN is not guaranteed optimal; on bad inputs it can be about O(log k)
  times worse than the optimum, but in practice it is usually within
  ~25% and is very fast.

2-opt improvement (optimisation, used in Phase 4)
  Repeatedly pick two edges (a-b) and (c-d) of the tour and check if
  reconnecting them as (a-c) and (b-d) - i.e. reversing the segment
  between them - makes the tour shorter. Stop when no swap helps.

Exact brute force is included only to measure how close NN gets on
small inputs (it is impossible for large k).
"""

from itertools import permutations

from .shortest_path import reconstruct_path, INF


def tour_length(tour, dist_matrix):
    """Total distance of a tour given as a list of points (depot ... depot)."""
    return sum(dist_matrix[tour[i]][tour[i + 1]] for i in range(len(tour) - 1))


def nearest_neighbor_tour(depot, stops, dist_matrix):
    """Greedy nearest-neighbour tour. Returns (tour, length)."""
    unvisited = [s for s in dict.fromkeys(stops) if s != depot]   # unique, keep order
    tour = [depot]
    current = depot
    total = 0

    while unvisited:
        # choose the closest unvisited stop (ties -> first in list)
        nxt = min(unvisited, key=lambda s: dist_matrix[current][s])
        d = dist_matrix[current][nxt]
        if d == INF:
            raise ValueError(f"stop {nxt!r} is unreachable from {current!r}")
        total += d
        tour.append(nxt)
        unvisited.remove(nxt)
        current = nxt

    total += dist_matrix[current][depot]   # come back to the depot
    tour.append(depot)
    return tour, total


def two_opt(tour, dist_matrix):
    """Improve a closed tour with 2-opt swaps. Returns (new_tour, length)."""
    best = list(tour)
    improved = True
    while improved:
        improved = False
        # positions 0 and -1 are the depot and stay fixed
        for i in range(1, len(best) - 2):
            for j in range(i + 1, len(best) - 1):
                a, b = best[i - 1], best[i]
                c, d = best[j], best[j + 1]
                delta = (dist_matrix[a][c] + dist_matrix[b][d]) - \
                        (dist_matrix[a][b] + dist_matrix[c][d])
                if delta < -1e-9:
                    best[i:j + 1] = reversed(best[i:j + 1])
                    improved = True
    return best, tour_length(best, dist_matrix)


def brute_force_tour(depot, stops, dist_matrix):
    """Exact optimum by trying every order. Only for <= 9 stops."""
    stops = [s for s in dict.fromkeys(stops) if s != depot]
    if len(stops) > 9:
        raise ValueError("brute force is only practical for up to 9 stops")
    best_tour, best_len = [depot, depot], 0
    if not stops:
        return best_tour, best_len
    best_len = INF
    for perm in permutations(stops):
        t = [depot, *perm, depot]
        length = tour_length(t, dist_matrix)
        if length < best_len:
            best_tour, best_len = t, length
    return best_tour, best_len


def expand_tour(tour, prev_maps):
    """Turn a stop-to-stop tour into the full road-by-road path.

    Each hop a -> b is replaced by the actual Dijkstra path from a to b.
    """
    full = [tour[0]]
    for a, b in zip(tour, tour[1:]):
        leg = reconstruct_path(prev_maps[a], a, b)
        full.extend(leg[1:])          # skip 'a' (already in the list)
    return full
