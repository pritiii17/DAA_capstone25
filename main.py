"""
main.py - Run the Mini-Courier Planner on a dataset and print a full trace.

Examples
    python main.py                               # small dataset, capacity 30 kg
    python main.py --capacity 20                 # different van capacity
    python main.py --dataset medium --two-opt    # bigger data + 2-opt improvement
    python main.py --parcels my_parcels.csv --edges my_roads.csv --depot Depot
"""

import argparse
import os
import sys

from courier.data_io import load_parcels, load_graph
from courier.knapsack import format_dp_table, greedy_by_ratio
from courier.planner import plan_delivery, format_hour
from courier.route_planner import brute_force_tour

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")


def line(ch="=", n=78):
    print(ch * n)


def section(title):
    print()
    line()
    print(title)
    line()


def parcel_table(parcels):
    print(f"{'#':>3}  {'ID':<6}{'Wt(kg)':>7}{'Value':>7}{'Deadline':>10}{'Priority':>10}  Destination")
    for i, p in enumerate(parcels, 1):
        print(f"{i:>3}  {p.parcel_id:<6}{p.weight:>7}{p.value:>7}{p.deadline:>8}:00"
              f"{p.priority:>10}  {p.destination}")


def main(argv=None):
    ap = argparse.ArgumentParser(description="Mini-Courier Planner (DAA capstone)")
    ap.add_argument("--dataset", default="small", choices=["small", "medium", "large"],
                    help="which bundled dataset to use (default: small)")
    ap.add_argument("--parcels", help="path to a custom parcels CSV")
    ap.add_argument("--edges", help="path to a custom roads CSV")
    ap.add_argument("--depot", default="Depot", help="start / end node (default: Depot)")
    ap.add_argument("--capacity", type=int, default=30, help="van capacity in kg (default: 30)")
    ap.add_argument("--sort", default="merge_sort",
                    choices=["merge_sort", "quick_sort", "insertion_sort"])
    ap.add_argument("--two-opt", action="store_true", help="improve the NN route with 2-opt")
    ap.add_argument("--show-table", action="store_true",
                    help="print the full DP table (automatic for the small dataset)")
    args = ap.parse_args(argv)

    parcels_path = args.parcels or os.path.join(DATA, f"parcels_{args.dataset}.csv")
    edges_path = args.edges or os.path.join(DATA, f"edges_{args.dataset}.csv")
    parcels = load_parcels(parcels_path)
    graph = load_graph(edges_path)
    if args.depot not in graph:
        sys.exit(f"Depot {args.depot!r} is not a node in {edges_path}")

    small = len(parcels) <= 15

    section("MINI-COURIER PLANNER  |  DAA Capstone (ETCCDA302)")
    print(f"Parcels file : {os.path.relpath(parcels_path, HERE)}  ({len(parcels)} parcels)")
    print(f"Roads file   : {os.path.relpath(edges_path, HERE)}  "
          f"({graph.num_nodes()} locations, {graph.num_edges()} roads)")
    print(f"Depot        : {args.depot}")
    print(f"Van capacity : {args.capacity} kg")
    print(f"Sort method  : {args.sort}   |   2-opt: {'on' if args.two_opt else 'off'}")

    if small:
        section("INPUT PARCELS (arrival order)")
        parcel_table(parcels)
        section("ROAD NETWORK (adjacency list)")
        for node in graph.nodes():
            nbrs = ", ".join(f"{v}({w:g})" for v, w in graph.neighbors(node))
            print(f"{node:<11}-> {nbrs}")

    result = plan_delivery(parcels, graph, args.depot, args.capacity,
                           sort_algorithm=args.sort, use_two_opt=args.two_opt)

    # ---------------- Phase 2 -------------------------------------------
    section("PHASE 2a  |  PARCELS SORTED BY (deadline ASC, priority DESC)  - merge sort")
    if small:
        parcel_table(result.sorted_parcels)
    else:
        parcel_table(result.sorted_parcels[:10])
        print(f"  ... {len(parcels) - 10} more")

    section("PHASE 2b  |  0/1 KNAPSACK DP  - which parcels fit in the van")
    reachable = [p for p in result.sorted_parcels if p.destination in graph]
    if small or args.show_table:
        print("dp[i][c] = best value using first i parcels with capacity c\n")
        print(format_dp_table(reachable, result.dp_table, args.capacity))
        print()
    print(f"Optimal value dp[n][W]      : {result.best_value}")
    print(f"Weight used                 : {result.total_weight} / {args.capacity} kg")
    print(f"Parcels selected            : {len(result.selected)} of {len(parcels)}")
    print("Selected (priority order)   : " + ", ".join(p.parcel_id for p in result.selected[:25])
          + (" ..." if len(result.selected) > 25 else ""))
    if small:
        print("Left for next trip          : " + (", ".join(p.parcel_id for p in result.left_behind) or "none"))
    g_val, g_sel = greedy_by_ratio(reachable, args.capacity)
    print(f"Greedy (value/weight) value : {g_val}  -> DP is better by {result.best_value - g_val}")

    # ---------------- Phase 3 -------------------------------------------
    section("PHASE 3a  |  DIJKSTRA SHORTEST DISTANCES (km) between depot and stops")
    pts = [args.depot] + [s for s in result.stops if s != args.depot]
    if len(pts) <= 12:
        w = max(len(p) for p in pts) + 1
        print(" " * w + "".join(p[:9].rjust(10) for p in pts))
        for a in pts:
            print(a.ljust(w) + "".join(f"{result.dist_matrix[a][b]:>10g}" for b in pts))
    else:
        print(f"{len(pts)} x {len(pts)} matrix computed (too large to print)")

    section("PHASE 3b  |  NEAREST-NEIGHBOUR TSP ROUTE")
    print("NN stop order : " + " -> ".join(result.nn_tour[:30]) + (" ..." if len(result.nn_tour) > 30 else ""))
    print(f"NN length     : {result.nn_length:g} km")
    if args.two_opt:
        print("2-opt order   : " + " -> ".join(result.final_tour[:30]) + (" ..." if len(result.final_tour) > 30 else ""))
        print(f"2-opt length  : {result.final_length:g} km  "
              f"(saved {result.nn_length - result.final_length:g} km)")
    if len(result.stops) <= 8:
        _, opt = brute_force_tour(args.depot, result.stops, result.dist_matrix)
        ratio = result.final_length / opt if opt else 1
        print(f"Exact optimum : {opt:g} km (brute force)  -> route is {ratio:.3f}x optimal")
    if len(result.full_path) <= 40:
        print("\nFull road path (expanded with Dijkstra paths):")
        print("  " + " -> ".join(result.full_path))

    # ---------------- Packing / schedule --------------------------------
    section("DELIVERY SCHEDULE  (30 km/h, 6 min per stop, start 09:00)")
    print(f"{'Seq':>3}  {'Parcel':<7}{'Stop':<13}{'ETA':>6}{'Deadline':>10}  Status")
    late = 0
    for i, s in enumerate(result.delivery_schedule[:40], 1):
        p = s["parcel"]
        status = "on time" if s["on_time"] else "LATE"
        late += not s["on_time"]
        print(f"{i:>3}  {p.parcel_id:<7}{s['stop']:<13}{format_hour(s['eta']):>6}"
              f"{p.deadline:>7}:00  {status}")
    if len(result.delivery_schedule) > 40:
        late = sum(not s["on_time"] for s in result.delivery_schedule)
        print(f"  ... {len(result.delivery_schedule) - 40} more")
    print(f"\nOn time: {len(result.delivery_schedule) - late}/{len(result.delivery_schedule)}")

    section("PACKING PLAN  (Last-In-First-Out: first delivery loaded last, near the door)")
    print("Load order: " + " , ".join(p.parcel_id for p in result.loading_order[:30])
          + (" ..." if len(result.loading_order) > 30 else ""))

    section("RUNTIME OF MAJOR STEPS")
    total = sum(result.timings.values())
    for k, v in result.timings.items():
        pct = 100 * v / total if total else 0
        print(f"{k:<16}{v * 1000:>10.3f} ms   {pct:5.1f}%")
    print(f"{'TOTAL':<16}{total * 1000:>10.3f} ms")
    print()
    return result


if __name__ == "__main__":
    main()
