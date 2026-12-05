"""
planner.py - Puts all the algorithms together (the integrated pipeline).

    parcels ──► [1] Merge sort by (deadline, priority)
                       │  prioritised parcel list
                       ▼
                [2] 0/1 Knapsack DP with van capacity
                       │  parcels loaded for this trip
                       ▼
                [3] Dijkstra from depot + each delivery point
                       │  shortest-distance matrix + real paths
                       ▼
                [4] Nearest-neighbour TSP (+ optional 2-opt)
                       │  stop order and total route length
                       ▼
                [5] Packing plan + ETA / deadline check

Every step is timed with time.perf_counter() so the runtime of the major
steps can be reported and compared (Phase 4).
"""

import time
from dataclasses import dataclass, field

from .sorting import prioritize_parcels
from .knapsack import knapsack_01
from .shortest_path import all_pairs_between, INF
from .route_planner import nearest_neighbor_tour, two_opt, expand_tour


@dataclass
class PlanResult:
    sorted_parcels: list
    selected: list
    left_behind: list
    best_value: int
    total_weight: int
    dp_table: list
    stops: list
    dist_matrix: dict
    nn_tour: list
    nn_length: float
    final_tour: list
    final_length: float
    full_path: list
    delivery_schedule: list          # list of dicts: parcel, stop, eta, on_time
    loading_order: list              # parcels in the order they go into the van
    timings: dict = field(default_factory=dict)   # step name -> seconds


def plan_delivery(parcels, graph, depot, capacity, sort_algorithm="merge_sort",
                  use_two_opt=False, speed_kmph=30.0, start_hour=9.0,
                  service_minutes=6):
    timings = {}

    # ---- 1. sort parcels by urgency --------------------------------------
    t0 = time.perf_counter()
    sorted_parcels = prioritize_parcels(parcels, sort_algorithm)
    timings["1_sorting"] = time.perf_counter() - t0

    # parcels whose destination is not on the map cannot be delivered
    reachable = [p for p in sorted_parcels if p.destination in graph]

    # ---- 2. knapsack: choose parcels for this trip ------------------------
    t0 = time.perf_counter()
    best_value, selected, dp = knapsack_01(reachable, capacity)
    timings["2_knapsack_dp"] = time.perf_counter() - t0
    selected_ids = {p.parcel_id for p in selected}
    left_behind = [p for p in sorted_parcels if p.parcel_id not in selected_ids]

    # ---- 3. Dijkstra between depot and every delivery point --------------
    stops = list(dict.fromkeys(p.destination for p in selected))   # unique, keep priority order
    points = [depot] + [s for s in stops if s != depot]
    t0 = time.perf_counter()
    dist_matrix, prev_maps = all_pairs_between(graph, points)
    timings["3_dijkstra"] = time.perf_counter() - t0

    unreachable = [s for s in stops if dist_matrix[depot][s] == INF]
    if unreachable:
        raise ValueError(f"no road from depot to: {unreachable}")

    # ---- 4. route: nearest neighbour (+ 2-opt) ----------------------------
    t0 = time.perf_counter()
    nn_tour, nn_length = nearest_neighbor_tour(depot, stops, dist_matrix)
    timings["4_nn_tsp"] = time.perf_counter() - t0

    final_tour, final_length = nn_tour, nn_length
    if use_two_opt:
        t0 = time.perf_counter()
        final_tour, final_length = two_opt(nn_tour, dist_matrix)
        timings["5_two_opt"] = time.perf_counter() - t0

    full_path = expand_tour(final_tour, prev_maps)

    # ---- 5. schedule, deadline check and packing plan ---------------------
    schedule = []
    clock = start_hour
    by_stop = {}
    for p in selected:
        by_stop.setdefault(p.destination, []).append(p)
    for a, b in zip(final_tour, final_tour[1:]):
        clock += dist_matrix[a][b] / speed_kmph
        if b == depot:
            continue
        for p in by_stop.get(b, []):
            schedule.append({"parcel": p, "stop": b, "eta": clock,
                             "on_time": clock <= p.deadline})
        clock += service_minutes / 60.0

    # Last-In-First-Out loading: the parcel delivered LAST is loaded FIRST,
    # so the next parcel to deliver is always nearest the van door.
    loading_order = [s["parcel"] for s in reversed(schedule)]

    return PlanResult(
        sorted_parcels=sorted_parcels, selected=selected, left_behind=left_behind,
        best_value=best_value, total_weight=sum(p.weight for p in selected),
        dp_table=dp, stops=stops, dist_matrix=dist_matrix,
        nn_tour=nn_tour, nn_length=nn_length,
        final_tour=final_tour, final_length=final_length, full_path=full_path,
        delivery_schedule=schedule, loading_order=loading_order, timings=timings,
    )


def format_hour(h):
    """9.5 -> '09:30'"""
    total_min = int(round(h * 60))
    return f"{total_min // 60:02d}:{total_min % 60:02d}"
