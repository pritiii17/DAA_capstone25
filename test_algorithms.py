"""
test_algorithms.py - Correctness tests (Phase 4 "correctness evidence").

Each fast algorithm is checked against a slow but obviously-correct method:
  sorting   -> Python's built-in sorted()
  knapsack  -> brute force over all 2^n subsets
  dijkstra  -> Bellman-Ford and the O(V^2) array version
  NN / 2-opt-> valid tour (every stop once, starts and ends at depot),
               never shorter than the brute-force optimum

Run from the project root:   python -m unittest -v
"""

import os
import random
import sys
import unittest
from itertools import combinations

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from courier.models import Parcel, Graph  # noqa: E402
from courier.sorting import merge_sort, quick_sort, insertion_sort, prioritize_parcels  # noqa: E402
from courier.knapsack import knapsack_01, knapsack_01_value_only, greedy_by_ratio  # noqa: E402
from courier.shortest_path import dijkstra, dijkstra_array, reconstruct_path, all_pairs_between, INF  # noqa: E402
from courier.route_planner import nearest_neighbor_tour, two_opt, brute_force_tour, tour_length  # noqa: E402
from courier.data_io import random_graph, random_parcels, load_parcels, load_graph  # noqa: E402
from courier.planner import plan_delivery  # noqa: E402

DATA = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data")


def P(pid, w, v, d=12, pr=1, dest="A"):
    return Parcel(pid, w, v, d, pr, dest)


class TestSorting(unittest.TestCase):
    def test_numbers_match_builtin(self):
        rng = random.Random(1)
        for n in [0, 1, 2, 5, 50, 500]:
            data = [rng.randint(-100, 100) for _ in range(n)]
            for fn in (merge_sort, quick_sort, insertion_sort):
                self.assertEqual(fn(data), sorted(data), fn.__name__)

    def test_already_sorted_and_reversed(self):
        data = list(range(300))
        for fn in (merge_sort, quick_sort, insertion_sort):
            self.assertEqual(fn(data), data)
            self.assertEqual(fn(data[::-1]), data)

    def test_parcel_order_deadline_then_priority(self):
        parcels = [P("a", 1, 1, d=12, pr=1), P("b", 1, 1, d=10, pr=1),
                   P("c", 1, 1, d=12, pr=3), P("d", 1, 1, d=10, pr=2)]
        ids = [p.parcel_id for p in prioritize_parcels(parcels)]
        self.assertEqual(ids, ["d", "b", "c", "a"])

    def test_merge_sort_is_stable(self):
        parcels = [P(f"x{i}", 1, 1, d=10, pr=2) for i in range(20)]
        out = merge_sort(parcels, key=lambda p: p.sort_key())
        self.assertEqual([p.parcel_id for p in out], [p.parcel_id for p in parcels])

    def test_input_not_modified(self):
        data = [3, 1, 2]
        merge_sort(data)
        self.assertEqual(data, [3, 1, 2])


class TestKnapsack(unittest.TestCase):
    @staticmethod
    def brute_force(parcels, W):
        best = 0
        for r in range(len(parcels) + 1):
            for combo in combinations(parcels, r):
                if sum(p.weight for p in combo) <= W:
                    best = max(best, sum(p.value for p in combo))
        return best

    def test_textbook_example(self):
        # classic example: weights 1,3,4,5 values 1,4,5,7, W=7 -> 9 (items 3+4)
        items = [P("1", 1, 1), P("2", 3, 4), P("3", 4, 5), P("4", 5, 7)]
        best, chosen, _ = knapsack_01(items, 7)
        self.assertEqual(best, 9)
        self.assertEqual(sorted(p.parcel_id for p in chosen), ["2", "3"])

    def test_against_brute_force(self):
        rng = random.Random(42)
        for trial in range(60):
            n = rng.randint(0, 10)
            items = [P(str(i), rng.randint(1, 12), rng.randint(1, 60)) for i in range(n)]
            W = rng.randint(0, 40)
            best, chosen, _ = knapsack_01(items, W)
            self.assertEqual(best, self.brute_force(items, W))
            self.assertLessEqual(sum(p.weight for p in chosen), W)
            self.assertEqual(sum(p.value for p in chosen), best)
            self.assertEqual(knapsack_01_value_only(items, W), best)

    def test_greedy_can_be_wrong(self):
        # greedy picks ratio 6 (w10,v60) then can't fit others; DP takes the two others
        items = [P("a", 10, 60), P("b", 20, 100), P("c", 30, 120)]
        self.assertEqual(knapsack_01(items, 50)[0], 220)
        self.assertEqual(greedy_by_ratio(items, 50)[0], 160)

    def test_nothing_fits(self):
        best, chosen, _ = knapsack_01([P("a", 10, 5)], 3)
        self.assertEqual((best, chosen), (0, []))


class TestDijkstra(unittest.TestCase):
    @staticmethod
    def bellman_ford(g, src):
        dist = {n: INF for n in g.nodes()}
        dist[src] = 0
        for _ in range(g.num_nodes() - 1):
            for u in g.nodes():
                for v, w in g.neighbors(u):
                    if dist[u] + w < dist[v]:
                        dist[v] = dist[u] + w
        return dist

    def test_small_known_graph(self):
        g = Graph()
        for u, v, w in [("S", "A", 4), ("S", "B", 1), ("B", "A", 2), ("A", "C", 1), ("B", "C", 5)]:
            g.add_edge(u, v, w)
        dist, prev = dijkstra(g, "S")
        self.assertEqual(dist, {"S": 0, "A": 3, "B": 1, "C": 4})
        self.assertEqual(reconstruct_path(prev, "S", "C"), ["S", "B", "A", "C"])

    def test_against_bellman_ford_random(self):
        for seed in range(15):
            g = random_graph(40, seed=seed)
            d1, prev = dijkstra(g, "Depot")
            d2, _ = dijkstra_array(g, "Depot")
            d3 = self.bellman_ford(g, "Depot")
            self.assertEqual(d1, d3)
            self.assertEqual(d2, d3)
            # every reconstructed path really has the reported length
            for t in g.nodes():
                path = reconstruct_path(prev, "Depot", t)
                length = sum(min(w for x, w in g.neighbors(a) if x == b) for a, b in zip(path, path[1:]))
                self.assertEqual(length, d1[t])

    def test_unreachable_node(self):
        g = Graph()
        g.add_edge("A", "B", 1)
        g.add_node("Z")
        dist, prev = dijkstra(g, "A")
        self.assertEqual(dist["Z"], INF)
        self.assertEqual(reconstruct_path(prev, "A", "Z"), [])

    def test_negative_weight_rejected(self):
        with self.assertRaises(ValueError):
            Graph().add_edge("A", "B", -1)


class TestRoute(unittest.TestCase):
    def test_tours_valid_and_never_beat_optimum(self):
        g = random_graph(80, seed=3)
        nodes = [n for n in g.nodes() if n != "Depot"]
        for trial in range(25):
            stops = random.Random(trial).sample(nodes, random.Random(trial).randint(1, 7))
            dm, _ = all_pairs_between(g, ["Depot"] + stops)
            nn, nn_len = nearest_neighbor_tour("Depot", stops, dm)
            t2, len2 = two_opt(nn, dm)
            _, best = brute_force_tour("Depot", stops, dm)
            for tour in (nn, t2):
                self.assertEqual(tour[0], "Depot")
                self.assertEqual(tour[-1], "Depot")
                self.assertEqual(sorted(tour[1:-1]), sorted(stops))
            self.assertAlmostEqual(nn_len, tour_length(nn, dm))
            self.assertLessEqual(len2, nn_len + 1e-9)       # 2-opt never makes it worse
            self.assertGreaterEqual(len2, best - 1e-9)       # nothing beats the optimum


class TestPipeline(unittest.TestCase):
    def test_small_dataset_end_to_end(self):
        parcels = load_parcels(os.path.join(DATA, "parcels_small.csv"))
        graph = load_graph(os.path.join(DATA, "edges_small.csv"))
        r = plan_delivery(parcels, graph, "Depot", 30, use_two_opt=True)
        self.assertEqual(r.best_value, 315)
        self.assertLessEqual(r.total_weight, 30)
        self.assertEqual(r.nn_length, 33)
        self.assertEqual(r.final_length, 32)
        self.assertEqual(len(r.delivery_schedule), len(r.selected))
        self.assertEqual(r.full_path[0], "Depot")
        self.assertEqual(r.full_path[-1], "Depot")
        # consecutive nodes in the full path must be joined by a road
        for a, b in zip(r.full_path, r.full_path[1:]):
            self.assertIn(b, [v for v, _ in graph.neighbors(a)])

    def test_random_end_to_end(self):
        g = random_graph(100, seed=9)
        parcels = random_parcels(200, [n for n in g.nodes() if n != "Depot"], seed=9)
        r = plan_delivery(parcels, g, "Depot", 80, use_two_opt=True)
        self.assertLessEqual(r.total_weight, 80)
        self.assertEqual(len(r.selected) + len(r.left_behind), 200)


if __name__ == "__main__":
    unittest.main(verbosity=2)
