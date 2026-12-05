"""
benchmark.py - Phase 4: performance testing on growing input sizes.

Measures:
  1. Sorting        : merge sort vs quick sort vs insertion sort vs Python sorted()
  2. Knapsack       : 2-D DP table vs 1-D (space-optimised) DP vs greedy heuristic
  3. Dijkstra       : binary-heap version vs O(V^2) array version
  4. Route planning : nearest neighbour vs NN + 2-opt (runtime and route quality)
  5. Full pipeline  : share of time per step on small / medium / large datasets

Results are written to output/benchmark_results.csv and charts to output/*.png.
Each timing is the MEDIAN of several repeats to reduce noise.

Run:   python benchmark.py            (about 1-2 minutes)
       python benchmark.py --quick    (smaller sizes, a few seconds)
"""

import argparse
import csv
import os
import random
import statistics
import time

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

from courier.sorting import merge_sort, quick_sort, insertion_sort  # noqa: E402
from courier.knapsack import knapsack_01, knapsack_01_value_only, greedy_by_ratio  # noqa: E402
from courier.shortest_path import dijkstra, dijkstra_array, all_pairs_between  # noqa: E402
from courier.route_planner import nearest_neighbor_tour, two_opt, brute_force_tour  # noqa: E402
from courier.data_io import random_graph, random_parcels, load_parcels, load_graph  # noqa: E402
from courier.planner import plan_delivery  # noqa: E402

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "output")
os.makedirs(OUT, exist_ok=True)

# fixed colour order (colour-blind-checked categorical palette)
C = ["#257de0", "#f47230", "#00b894", "#f2a600", "#ee7fac"]
INK, INK2, GRID = "#191919", "#666666", "#e6e6e6"

rows = []   # all measurements, saved to CSV at the end


def timeit(fn, repeats=5):
    """Median wall-clock time of fn() in milliseconds."""
    times = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        fn()
        times.append((time.perf_counter() - t0) * 1000)
    return statistics.median(times)


def record(experiment, algorithm, n, ms, extra="", unit="ms"):
    rows.append([experiment, algorithm, n, round(ms, 4), extra if unit == "ms" else f"{extra} value is % (not ms)".strip()])
    print(f"  {experiment:<10}{algorithm:<28}n={n:<7}{ms:>10.3f} {unit:<3} {extra}")


def style(ax, title, xlabel, ylabel):
    ax.set_title(title, loc="left", fontsize=12, color=INK, pad=12)
    ax.set_xlabel(xlabel, color=INK2)
    ax.set_ylabel(ylabel, color=INK2)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color("#bbbbbb")
    ax.tick_params(colors=INK2)


def line_chart(fname, title, xlabel, ylabel, series):
    """series: list of (label, xs, ys). Lines get a legend AND end labels."""
    fig, ax = plt.subplots(figsize=(8, 4.6), dpi=150)
    for i, (label, xs, ys) in enumerate(series):
        ax.plot(xs, ys, color=C[i], linewidth=2, marker="o", markersize=5, label=label)
        ax.annotate(label, (xs[-1], ys[-1]), xytext=(6, 0), textcoords="offset points",
                    va="center", fontsize=8, color=INK)
    style(ax, title, xlabel, ylabel)
    ax.legend(frameon=False, fontsize=9, labelcolor=INK)
    ax.margins(x=0.15)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, fname))
    plt.close(fig)


# ---------------------------------------------------------------------------
def bench_sorting(quick):
    print("\n[1] Sorting parcels")
    sizes = [100, 500, 1000, 2000, 5000, 10000] if not quick else [100, 500, 1000]
    ins_limit = 2000 if not quick else 1000
    res = {"Merge sort": [], "Quick sort": [], "Insertion sort": [], "Python sorted() (Timsort)": []}
    for n in sizes:
        parcels = random_parcels(n, ["X"], seed=n)
        key = lambda p: p.sort_key()  # noqa: E731
        for name, fn in [("Merge sort", lambda: merge_sort(parcels, key)),
                         ("Quick sort", lambda: quick_sort(parcels, key)),
                         ("Python sorted() (Timsort)", lambda: sorted(parcels, key=key))]:
            ms = timeit(fn)
            res[name].append((n, ms))
            record("sorting", name, n, ms)
        if n <= ins_limit:
            ms = timeit(lambda: insertion_sort(parcels, key), repeats=3)
            res["Insertion sort"].append((n, ms))
            record("sorting", "Insertion sort", n, ms)
    line_chart("chart_sorting.png", "Sorting parcels: runtime vs number of parcels",
               "number of parcels (n)", "time (ms)",
               [(k, [a for a, _ in v], [b for _, b in v]) for k, v in res.items()])


def bench_knapsack(quick):
    print("\n[2] 0/1 Knapsack (capacity W = 200 kg)")
    W = 200
    sizes = [25, 50, 100, 200, 400, 800] if not quick else [25, 50, 100]
    res = {"DP 2-D table O(nW)": [], "DP 1-D array O(W) space": [], "Greedy ratio (not optimal)": []}
    gaps = []
    for n in sizes:
        parcels = random_parcels(n, ["X"], seed=1000 + n)
        best, _, _ = knapsack_01(parcels, W)
        g_val, _ = greedy_by_ratio(parcels, W)
        assert knapsack_01_value_only(parcels, W) == best
        gaps.append((n, best, g_val))
        for name, fn in [("DP 2-D table O(nW)", lambda: knapsack_01(parcels, W)),
                         ("DP 1-D array O(W) space", lambda: knapsack_01_value_only(parcels, W)),
                         ("Greedy ratio (not optimal)", lambda: greedy_by_ratio(parcels, W))]:
            ms = timeit(fn, repeats=3)
            res[name].append((n, ms))
            extra = f"value={best if 'DP' in name else g_val}"
            record("knapsack", name, n, ms, extra)
    line_chart("chart_knapsack.png", "0/1 Knapsack: runtime vs number of parcels (W = 200 kg)",
               "number of parcels (n)", "time (ms)",
               [(k, [a for a, _ in v], [b for _, b in v]) for k, v in res.items()])
    return gaps


def bench_dijkstra(quick):
    print("\n[3] Dijkstra single-source (about 3 roads per node)")
    sizes = [100, 250, 500, 1000, 2000, 5000] if not quick else [100, 250, 500]
    arr_limit = 2000
    res = {"Binary heap O((V+E) log V)": [], "Array scan O(V^2)": []}
    for v in sizes:
        g = random_graph(v, extra_edges_per_node=2, seed=v)
        d1, _ = dijkstra(g, "Depot")
        ms = timeit(lambda: dijkstra(g, "Depot"))
        res["Binary heap O((V+E) log V)"].append((v, ms))
        record("dijkstra", "Binary heap", v, ms, f"E={g.num_edges()}")
        if v <= arr_limit:
            d2, _ = dijkstra_array(g, "Depot")
            assert all(abs(d1[k] - d2[k]) < 1e-9 for k in d1)   # same answers
            ms = timeit(lambda: dijkstra_array(g, "Depot"), repeats=3)
            res["Array scan O(V^2)"].append((v, ms))
            record("dijkstra", "Array scan", v, ms, f"E={g.num_edges()}")
    line_chart("chart_dijkstra.png", "Dijkstra: heap vs array version",
               "number of locations (V)", "time (ms)",
               [(k, [a for a, _ in v], [b for _, b in v]) for k, v in res.items()])


def bench_tsp(quick):
    print("\n[4] Route planning: nearest neighbour vs 2-opt")
    g = random_graph(600, extra_edges_per_node=2, seed=7)
    nodes = [n for n in g.nodes() if n != "Depot"]
    sizes = [10, 25, 50, 100, 150, 200] if not quick else [10, 25, 50]
    rt = {"Nearest neighbour O(k^2)": [], "NN + 2-opt": []}
    for k in sizes:
        stops = random.Random(k).sample(nodes, k)
        dm, _ = all_pairs_between(g, ["Depot"] + stops)
        tour, nn_len = nearest_neighbor_tour("Depot", stops, dm)
        _, opt_len = two_opt(tour, dm)
        ms_nn = timeit(lambda: nearest_neighbor_tour("Depot", stops, dm))
        ms_2 = timeit(lambda: two_opt(nearest_neighbor_tour("Depot", stops, dm)[0], dm), repeats=3)
        rt["Nearest neighbour O(k^2)"].append((k, ms_nn))
        rt["NN + 2-opt"].append((k, ms_2))
        record("tsp", "Nearest neighbour", k, ms_nn, f"length={nn_len:g}")
        record("tsp", "NN + 2-opt", k, ms_2, f"length={opt_len:g} saved={100*(nn_len-opt_len)/nn_len:.1f}%")
    line_chart("chart_tsp_runtime.png", "Route planning: runtime vs number of stops",
               "number of delivery stops (k)", "time (ms)",
               [(k, [a for a, _ in v], [b for _, b in v]) for k, v in rt.items()])

    # quality against the exact optimum (brute force) on small instances
    print("    quality vs exact optimum (20 random instances each)")
    ks = [4, 5, 6, 7, 8]
    nn_gap, two_gap = [], []
    for k in ks:
        a, b = [], []
        for trial in range(20):
            stops = random.Random(100 * k + trial).sample(nodes, k)
            dm, _ = all_pairs_between(g, ["Depot"] + stops)
            t, nn_len = nearest_neighbor_tour("Depot", stops, dm)
            _, two_len = two_opt(t, dm)
            _, best = brute_force_tour("Depot", stops, dm)
            a.append(100 * (nn_len - best) / best)
            b.append(100 * (two_len - best) / best)
        nn_gap.append(statistics.mean(a))
        two_gap.append(statistics.mean(b))
        record("tsp_gap", "NN % above optimum", k, nn_gap[-1], unit="%")
        record("tsp_gap", "2-opt % above optimum", k, two_gap[-1], unit="%")

    fig, ax = plt.subplots(figsize=(8, 4.6), dpi=150)
    w = 0.38
    xs = range(len(ks))
    b1 = ax.bar([x - w / 2 - 0.01 for x in xs], nn_gap, w, color=C[0], label="Nearest neighbour")
    b2 = ax.bar([x + w / 2 + 0.01 for x in xs], two_gap, w, color=C[1], label="NN + 2-opt")
    for bars in (b1, b2):
        for bar in bars:
            ax.annotate(f"{bar.get_height():.1f}%", (bar.get_x() + bar.get_width() / 2, bar.get_height()),
                        xytext=(0, 3), textcoords="offset points", ha="center", fontsize=8, color=INK)
    ax.set_xticks(list(xs))
    ax.set_xticklabels([str(k) for k in ks])
    style(ax, "Route quality: average % longer than the exact optimum (20 runs each)",
          "number of delivery stops (k)", "% above optimal length")
    ax.legend(frameon=False, fontsize=9)
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "chart_tsp_quality.png"))
    plt.close(fig)


def bench_pipeline():
    print("\n[5] Full pipeline on bundled datasets")
    configs = [("small", 30), ("medium", 120), ("large", 300)]
    steps = ["1_sorting", "2_knapsack_dp", "3_dijkstra", "4_nn_tsp", "5_two_opt"]
    labels = ["Sorting", "Knapsack DP", "Dijkstra", "NN TSP", "2-opt"]
    shares = []
    names = []
    for name, cap in configs:
        parcels = load_parcels(os.path.join(HERE, "data", f"parcels_{name}.csv"))
        graph = load_graph(os.path.join(HERE, "data", f"edges_{name}.csv"))
        runs = [plan_delivery(parcels, graph, "Depot", cap, use_two_opt=True).timings for _ in range(5)]
        med = {s: statistics.median(r[s] for r in runs) * 1000 for s in steps}
        total = sum(med.values())
        for s in steps:
            record("pipeline", s, len(parcels), med[s], name)
        record("pipeline", "TOTAL", len(parcels), total, name)
        shares.append([100 * med[s] / total for s in steps])
        names.append(f"{name}\n{len(parcels)} parcels\n{total:.1f} ms total")

    fig, ax = plt.subplots(figsize=(8, 3.8), dpi=150)
    left = [0] * len(names)
    for j, lab in enumerate(labels):
        vals = [sh[j] for sh in shares]
        ax.barh(names, vals, left=left, color=C[j], label=lab, edgecolor="white", linewidth=2, height=0.55)
        for i, v in enumerate(vals):
            if v > 6:
                ax.text(left[i] + v / 2, i, f"{v:.0f}%", ha="center", va="center", fontsize=8,
                        color="#0b0b0b" if C[j] == "#f2a600" else "white")
        left = [l + v for l, v in zip(left, vals)]
    style(ax, "Where the time goes: share of runtime per step", "% of total runtime", "")
    ax.grid(axis="x", color=GRID)
    ax.grid(axis="y", visible=False)
    ax.invert_yaxis()
    ax.set_xlim(0, 100)
    ax.legend(frameon=False, fontsize=8, ncol=5, loc="upper center", bbox_to_anchor=(0.5, -0.2))
    fig.tight_layout()
    fig.savefig(os.path.join(OUT, "chart_pipeline_breakdown.png"))
    plt.close(fig)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--quick", action="store_true", help="smaller sizes for a fast check")
    args = ap.parse_args()

    bench_sorting(args.quick)
    gaps = bench_knapsack(args.quick)
    bench_dijkstra(args.quick)
    bench_tsp(args.quick)
    bench_pipeline()

    print("\nKnapsack: DP optimum vs greedy value")
    for n, best, g in gaps:
        print(f"  n={n:<5} DP={best:<6} greedy={g:<6} greedy loses {best - g}")

    path = os.path.join(OUT, "benchmark_results.csv")
    with open(path, "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["experiment", "algorithm", "n", "time_ms_or_percent", "notes"])
        w.writerows(rows)
    print(f"\nSaved {path} and charts in {OUT}")
