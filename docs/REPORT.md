# Mini-Courier Planner – Capstone Report

**Course:** Design & Analysis of Algorithms (ETCCDA302)
**Programme:** B.Tech CSE & Specializations, K.R. Mangalam University
**Faculty:** Dr. Shweta Agarwal
**Student name / Roll no.:** ____________________

---

## Phase 1 – Courier Problem Design and Planning

### 1.1 Problem statement

A courier depot has a set of parcels waiting for delivery and one van with a weight limit.
For one trip we must decide:

1. **which parcels are most urgent** (order of importance),
2. **which parcels go into the van** so that the delivered value is as large as possible without exceeding the weight limit,
3. **the shortest road distance** between any two places the van needs to visit,
4. **in what order to visit the delivery points** so the total distance driven is small, starting and ending at the depot.

### 1.2 Data design

**Parcel attributes** (`courier/models.py → Parcel`)

| Attribute | Type | Why it is needed |
|---|---|---|
| `parcel_id` | string | identify the parcel in outputs |
| `weight` | int (kg) | knapsack constraint; must be an integer because it indexes the DP table columns |
| `value` | int | knapsack objective (revenue / importance score) |
| `deadline` | int (hour) | sorting key 1 and on-time check |
| `priority` | 1–3 | sorting key 2 (tie-breaker) |
| `destination` | node name | links the parcel to the road graph |

**Delivery points and graph format** (`courier/models.py → Graph`)

* Locations are graph **vertices** (`Depot`, `CyberHub`, `Sector29`, …).
* Roads are **undirected weighted edges**; the weight is the distance in km (must be ≥ 0 for Dijkstra).
* Stored as an **adjacency list** `{node: [(neighbour, distance), …]}` → space O(V + E).
  Road networks are sparse (each junction connects to only a few roads), so an adjacency
  matrix (O(V²) space) would mostly hold "no road" entries.
* Input files are plain CSV (`parcels_*.csv`, `edges_*.csv`) so new or unseen data can be added easily.

The small dataset (`data/edges_small.csv`) is a hand-made map of 11 Gurugram locations and 16 roads
(drawn by `python draw_map.py`; the blue roads are the final route found in Phase 3):

![map](../output/map_small_route.png)

### 1.3 Algorithm selection

| Sub-problem | Algorithm | Paradigm | Why this algorithm |
|---|---|---|---|
| Prioritise parcels | **Merge sort** on key (deadline ↑, priority ↓) | Divide & conquer | Guaranteed O(n log n) in every case and **stable** (equal parcels keep arrival order – first come, first served). Quick sort and insertion sort are implemented for comparison. |
| Fill the van | **0/1 Knapsack DP** | Dynamic programming | Parcels can’t be split, so fractional greedy is wrong. DP gives the exact optimum in O(n·W). |
| Point-to-point distances | **Dijkstra (binary heap)** | Greedy | All road lengths are non-negative; O((V+E) log V) per source. Run only from the depot and each delivery stop (k runs, not V). |
| Overall route | **Nearest-neighbour TSP** | Greedy approximation | Exact TSP is NP-hard (O(n!) brute force). NN gives a good tour in O(k²). |
| Route improvement | **2-opt** local search | Local search / optimisation | Removes crossing edges left by NN; added in Phase 4. |

### 1.4 How the algorithms work together

```
 parcels.csv ─┐
              ▼
     [1] MERGE SORT  (deadline asc, priority desc)
              │  prioritised list
              ▼
     [2] 0/1 KNAPSACK DP  (capacity W)
              │  parcels for this trip  +  parcels left for next trip
              ▼
 roads.csv ─► [3] DIJKSTRA from depot and from every delivery stop
              │  k × k shortest-distance matrix  +  prev[] maps for real paths
              ▼
     [4] NEAREST-NEIGHBOUR TSP  ──►  [4b] 2-OPT (optional)
              │  stop order and total km
              ▼
     [5] OUTPUT: full road path, ETA per parcel, deadline check,
                 LIFO loading order, runtime of every step
```

* The **sorted list is fed to the DP**, so the selected parcels come out already in priority order.
* The **knapsack output decides the stops**: only destinations of loaded parcels are visited.
* **Dijkstra converts the road map into a complete distance table** between the stops – the TSP step
  needs “distance from any stop to any stop”, which the raw road map doesn’t give directly.
* After the route is fixed, each hop is **expanded with Dijkstra’s `prev[]` pointers** into the actual roads driven.
* The **loading plan is Last-In-First-Out**: the parcel delivered last is loaded first, so the next parcel
  to deliver is always nearest the van door.

---

## Phase 2 – Package Prioritization and Box Filling

### 2.1 Sorting

Sort key = `(deadline, -priority)`. Output on the small dataset (from `output/trace_small.txt`):

| # | ID | Wt | Value | Deadline | Priority | Destination |
|---|---|---|---|---|---|---|
| 1 | P06 | 5 | 65 | 10:00 | 3 | MGRoad |
| 2 | P01 | 6 | 60 | 11:00 | 3 | CyberHub |
| 3 | P12 | 6 | 55 | 11:00 | 2 | Sector29 |
| 4 | P05 | 7 | 50 | 11:00 | 1 | Palam |
| 5 | P03 | 9 | 75 | 12:00 | 2 | GolfCourse |
| 6 | P11 | 3 | 35 | 12:00 | 2 | CyberHub |
| 7 | P09 | 10 | 90 | 13:00 | 3 | SohnaRoad |
| 8 | P02 | 4 | 40 | 13:00 | 2 | Sector29 |
| 9 | P08 | 2 | 25 | 14:00 | 2 | DLFPhase3 |
| 10 | P04 | 3 | 30 | 15:00 | 1 | Sector14 |
| 11 | P07 | 8 | 45 | 16:00 | 1 | Badshahpur |
| 12 | P10 | 4 | 20 | 17:00 | 1 | Udyog |

Note the tie at 11:00 – P01, P12, P05 are ordered by priority 3 → 2 → 1. P03 and P11 have the same key and keep their input order (stability).

### 2.2 0/1 Knapsack DP

```
dp[i][c] = dp[i-1][c]                                  if w_i > c
         = max( dp[i-1][c],  v_i + dp[i-1][c - w_i] )  otherwise
```

The full 13 × 31 DP table for capacity 30 kg is printed by `python main.py` (see `output/trace_small.txt`).
Backtracking from `dp[12][30] = 315`: whenever `dp[i][c] ≠ dp[i-1][c]` parcel *i* was taken and `c` is reduced by its weight.

**Packing plan (capacity 30 kg)**

| Selected (priority order) | Weight | Value |
|---|---|---|
| P06, P01, P11, P09, P02, P08 | 5+6+3+10+4+2 = **30 kg** | 65+60+35+90+40+25 = **315** |

Left for the next trip: P12, P05, P03, P04, P07, P10.

**Why DP and not greedy?** Greedy by value/weight ratio reaches only **310** on the same data. The unit test
`test_greedy_can_be_wrong` shows the textbook case (W = 50, items (10,60),(20,100),(30,120)): greedy = 160, DP = 220.

With capacity 20 kg (`python main.py --capacity 20`) the optimum becomes 225 with 5 parcels – this shows the program handles changed input.

---

## Phase 3 – Route Maker and Graph Processing

### 3.1 Graph representation

Adjacency list printed by the program:

```
Depot      -> Sector14(4), SohnaRoad(7), Udyog(5)
Sector14   -> Depot(4), MGRoad(3), Sector29(4)
SohnaRoad  -> Depot(7), GolfCourse(6), Badshahpur(4)
Udyog      -> Depot(5), CyberHub(2), Palam(6)
MGRoad     -> Sector14(3), Sector29(2), CyberHub(3)
Sector29   -> Sector14(4), MGRoad(2), GolfCourse(5), Badshahpur(9)
GolfCourse -> Sector29(5), DLFPhase3(4), SohnaRoad(6)
CyberHub   -> MGRoad(3), Udyog(2), DLFPhase3(2)
DLFPhase3  -> CyberHub(2), GolfCourse(4), Palam(7)
Badshahpur -> SohnaRoad(4), Sector29(9)
Palam      -> Udyog(6), DLFPhase3(7)
```

### 3.2 Dijkstra shortest paths

Shortest distances (km) between the depot and the 5 delivery stops:

|  | Depot | MGRoad | CyberHub | SohnaRoad | Sector29 | DLFPhase3 |
|---|---|---|---|---|---|---|
| **Depot** | 0 | 7 | 7 | 7 | 8 | 9 |
| **MGRoad** | 7 | 0 | 3 | 13 | 2 | 5 |
| **CyberHub** | 7 | 3 | 0 | 12 | 5 | 2 |
| **SohnaRoad** | 7 | 13 | 12 | 0 | 11 | 10 |
| **Sector29** | 8 | 2 | 5 | 11 | 0 | 7 |
| **DLFPhase3** | 9 | 5 | 2 | 10 | 7 | 0 |

Example: Depot → CyberHub = 7 km via Depot → Udyog → CyberHub (5 + 2); the other option through Sector14 and MGRoad is 4 + 3 + 3 = 10.

### 3.3 Nearest-neighbour route

| Step | At | Closest unvisited | km |
|---|---|---|---|
| 1 | Depot | MGRoad (7; tie with CyberHub, SohnaRoad – first in list wins) | 7 |
| 2 | MGRoad | Sector29 | 2 |
| 3 | Sector29 | CyberHub | 5 |
| 4 | CyberHub | DLFPhase3 | 2 |
| 5 | DLFPhase3 | SohnaRoad | 10 |
| 6 | SohnaRoad | back to Depot | 7 |
| | | **Total** | **33 km** |

**Final route sequence (after 2-opt):** Depot → Sector29 → MGRoad → CyberHub → DLFPhase3 → SohnaRoad → Depot = **32 km**,
which equals the exact optimum found by brute force over all 5! = 120 orders.

**Full road path** (each hop expanded with Dijkstra's `prev[]` pointers):

* NN route: Depot → Sector14 → MGRoad → Sector29 → MGRoad → CyberHub → DLFPhase3 → GolfCourse → SohnaRoad → Depot (33 km – MGRoad is passed twice)
* 2-opt route: Depot → Sector14 → Sector29 → MGRoad → CyberHub → DLFPhase3 → GolfCourse → SohnaRoad → Depot (32 km – no road repeated)

**Route length calculation (2-opt):** 8 + 2 + 3 + 2 + 10 + 7 = **32 km**
(Depot→Sector29 8, Sector29→MGRoad 2, MGRoad→CyberHub 3, CyberHub→DLFPhase3 2, DLFPhase3→SohnaRoad 10, SohnaRoad→Depot 7).

### 3.4 Delivery schedule (30 km/h, 6 min per stop, start 09:00)

| Seq | Parcel | Stop | ETA | Deadline | Status |
|---|---|---|---|---|---|
| 1 | P02 | Sector29 | 09:16 | 13:00 | on time |
| 2 | P06 | MGRoad | 09:26 | 10:00 | on time |
| 3 | P01 | CyberHub | 09:38 | 11:00 | on time |
| 4 | P11 | CyberHub | 09:38 | 12:00 | on time |
| 5 | P08 | DLFPhase3 | 09:48 | 14:00 | on time |
| 6 | P09 | SohnaRoad | 10:14 | 13:00 | on time |

(Schedule for the final 2-opt route, `python main.py --two-opt`.)

Van loading order (LIFO): P09, P08, P11, P01, P06, P02 – P09 is loaded first (deepest in the van) and P02 last (at the door), because P02 is delivered first.

---

## Phase 4 – Performance Testing and Optimization

All numbers come from `python benchmark.py` (median of 3–5 runs, `output/benchmark_results.csv`).
Absolute times depend on the machine; the **growth trend** is what matters.

### 4.1 Test cases and correctness evidence

`python -m unittest -v` → **16 tests, all pass** (`output/test_results.txt`). Each fast algorithm is checked against a slow but obviously correct one:

| Component | Checked against |
|---|---|
| Merge / quick / insertion sort | Python `sorted()`; already-sorted and reversed input; stability; tie-break rule |
| Knapsack DP | brute force over all 2ⁿ subsets (60 random cases), textbook example, “nothing fits” case |
| Dijkstra | Bellman-Ford and the O(V²) array version on 15 random graphs; every rebuilt path has the reported length; unreachable node; negative edge rejected |
| NN / 2-opt | tour starts/ends at depot, visits every stop once; 2-opt never longer than NN; never shorter than brute-force optimum |
| Full pipeline | small dataset gives value 315, 33 km → 32 km; every hop of the full path is a real road |

Datasets used: **small** (12 parcels, 11 locations), **medium** (150 parcels, 60 locations), **large** (1500 parcels, 400 locations), plus random inputs up to 10 000 parcels / 5 000 locations inside the benchmark.

### 4.2 Sorting

![sorting](../output/chart_sorting.png)

| n | Merge | Quick | Insertion | Python sorted() |
|---|---|---|---|---|
| 1 000 | 1.8 ms | 1.0 ms | 41.3 ms | 0.17 ms |
| 2 000 | 6.7 ms | 3.6 ms | 156.8 ms | 0.56 ms |
| 10 000 | 38.4 ms | 17.8 ms | – | 3.4 ms |

* Insertion sort is O(n²): doubling n from 1000 to 2000 makes it ~4× slower.
* Merge and quick sort grow as n log n. In Python, quick sort was faster on these random inputs (its list comprehensions run in C), but merge sort was kept because it is **stable** and has **no O(n²) worst case**.
* Python’s built-in Timsort (a merge/insertion hybrid written in C) is ~10× faster – the best choice for a production version.

### 4.3 Knapsack

![knapsack](../output/chart_knapsack.png)

* Runtime grows **linearly with n** for fixed W = 200 – exactly O(n·W).
* The 1-D version uses O(W) memory instead of O(n·W) and is ~30 % faster, but cannot rebuild the item list.
* Greedy is ~100× faster but not optimal: at n = 200 it loses 13 value points (4849 vs 4862).
* **Pseudo-polynomial warning:** doubling W doubles the time. Weights in grams instead of kg would make the table 1000× bigger.

### 4.4 Dijkstra

![dijkstra](../output/chart_dijkstra.png)

| V | Heap | Array O(V²) |
|---|---|---|
| 500 | 0.45 ms | 5.3 ms |
| 1 000 | 0.97 ms | 21.4 ms |
| 2 000 | 2.4 ms | 123.2 ms |

For sparse road graphs the heap version is ~50× faster at 2 000 nodes. The array version only makes sense for very dense graphs (E ≈ V²).

### 4.5 Route planning

![tsp runtime](../output/chart_tsp_runtime.png)
![tsp quality](../output/chart_tsp_quality.png)

* NN alone is on average **3–6 % longer** than the exact optimum for 4–8 stops; after 2-opt the gap falls to **under 1 %**.
* On bigger instances 2-opt shortened the NN route by **7–12 %** (e.g. 25 stops: 513 → 449 km; medium dataset: 340 → 305 km; large dataset: 1585 → 1394 km).
* 2-opt costs about 10× the time of NN, but is still only a few milliseconds.

### 4.6 Comparison of major steps

![pipeline](../output/chart_pipeline_breakdown.png)

| Dataset | Sorting | Knapsack | Dijkstra | NN | 2-opt | Total |
|---|---|---|---|---|---|---|
| small (12) | 0.013 | 0.023 | 0.040 | 0.004 | 0.007 | ~0.09 ms |
| medium (150) | 0.21 | 0.93 | 1.88 | 0.04 | 0.23 | ~3.3 ms |
| large (1500) | 3.0 | 26.0 | 63.0 | 0.96 | 8.4 | ~101 ms |

**Dijkstra is the most expensive step** (45–65 %) because it runs once per delivery stop (k runs of O((V+E) log V)). Knapsack is second.

### 4.7 Optimization suggestions (future work)

1. **Fewer Dijkstra runs:** stop each run early once all other stops are settled, or precompute and cache distances between frequent locations (the road map rarely changes).
2. **Use Python’s `sorted()`/Timsort** for sorting in production (stable and ~10× faster).
3. **Knapsack size:** divide all weights by their GCD (or round to 0.5 kg units) to keep W small; use the 1-D DP when only the value is needed.
4. **Deadline-aware selection:** the medium/large runs deliver many parcels late (14/43 and 20/166 on time) because one van carries too many stops and neither the knapsack nor NN looks at deadlines. Fixes: add an urgency bonus to `value` (e.g. `value × priority`), split parcels into several trips/vans (repeat the knapsack on the left-over parcels), or use a TSP with time windows.
5. **Better routes:** Or-opt / 3-opt moves, or Christofides (1.5-approximation) on the metric distance matrix; Held-Karp DP O(k²·2ᵏ) is exact for k ≤ ~15 stops.
6. **A\*** with straight-line distance as the heuristic, if GPS coordinates are added, to speed up point-to-point searches.

---

## Phase 5 – Final Result and Demonstration

### 5.1 Result explanation (small dataset)

For a 30 kg van, the planner loads **6 of 12 parcels** worth **315** (the maximum possible – checked by brute force), drives **32 km** (the optimal route – checked by brute force over 120 orders), and delivers **all 6 parcels on time**, with the last drop at 10:14. The six parcels left behind form the next trip.

### 5.2 Complexity summary

| Step | Time | Space |
|---|---|---|
| Merge sort | O(n log n) | O(n) |
| 0/1 Knapsack DP | O(n·W) | O(n·W) (O(W) for 1-D) |
| Dijkstra ×(k+1) | O(k·(V+E) log V) | O(V + E) |
| Nearest neighbour | O(k²) | O(k) |
| 2-opt (one pass) | O(k²) per pass | O(k) |
| **Whole pipeline** | **O(n log n + n·W + k(V+E) log V + k²)** | O(n·W + V + E + k²) |

n = parcels, W = capacity, V/E = locations/roads, k = delivery stops.

### 5.3 Demonstration steps

1. `python main.py --two-opt` – walk through sorting, the DP table, the distance matrix, the route and the schedule.
2. `python main.py --capacity 20` – show a different packing plan.
3. `python main.py --parcels <new>.csv --edges <new>.csv` – unseen dataset.
4. `python -m unittest -v` – correctness evidence.
5. `python benchmark.py` – runtime table and charts.

### 5.4 Conclusion

The project combines four algorithm design techniques into one working system: **divide and conquer** (merge sort), **dynamic programming** (0/1 knapsack), **greedy** (Dijkstra and nearest-neighbour) and **approximation / local search** (NN-TSP with 2-opt). Exact methods are used where they are affordable (sorting, knapsack, shortest paths) and approximation is used where the exact problem is NP-hard (route order). Testing showed that the approximate route stays within about 1 % of the optimum after 2-opt, and that Dijkstra is the main cost to optimize as the map grows.
