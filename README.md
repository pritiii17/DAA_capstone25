# Mini-Courier Planner

**Capstone Assignment – Design & Analysis of Algorithms (ETCCDA302)**
B.Tech CSE, K.R. Mangalam University

A Python prototype that takes a list of parcels and a road map, then produces:

1. a **priority order** for the parcels (merge sort by deadline and priority),
2. an **optimal packing plan** for one van trip (0/1 knapsack, dynamic programming),
3. **shortest road distances** between the depot and every delivery point (Dijkstra),
4. an **overall delivery route** (nearest-neighbour TSP approximation, improved with 2-opt),
5. a **delivery schedule** with ETAs and deadline checks, plus a van loading order,
6. **runtime measurements** of every step on small, medium and large datasets.

The full design and results are in [`docs/REPORT.md`](docs/REPORT.md).

---

## Project structure

```
mini-courier-planner/
├── main.py                  # run the planner and print a full trace
├── benchmark.py             # Phase 4: runtime tests + charts
├── draw_map.py              # draws the small map with the final route
├── requirements.txt         # matplotlib (only for charts)
├── courier/                 # the algorithms
│   ├── models.py            #   Parcel and Graph (adjacency list)
│   ├── sorting.py           #   merge sort, quick sort, insertion sort
│   ├── knapsack.py          #   0/1 knapsack DP (2-D and 1-D), greedy for comparison
│   ├── shortest_path.py     #   Dijkstra (heap and array versions), path rebuild
│   ├── route_planner.py     #   nearest-neighbour TSP, 2-opt, brute force
│   ├── planner.py           #   integrated pipeline with per-step timing
│   └── data_io.py           #   CSV loading, random data generation
├── data/
│   ├── parcels_small.csv    # 12 parcels  (hand-made, Gurugram locations)
│   ├── edges_small.csv      # 11 locations, 16 roads
│   ├── parcels_medium.csv   # 150 parcels
│   ├── edges_medium.csv     # 60 locations, 179 roads
│   ├── parcels_large.csv    # 1500 parcels
│   ├── edges_large.csv      # 400 locations, 1199 roads
│   └── generate_data.py     # recreates the medium / large files (fixed seed)
├── tests/
│   └── test_algorithms.py   # 16 correctness tests
├── output/                  # traces, test results, benchmark CSV and charts
└── docs/
    ├── REPORT.md            # Phase 1-5 report
    └── VIVA_NOTES.md        # hand traces, complexities, likely viva questions
```

## Requirements

* Python 3.8 or newer
* `matplotlib` – only for `benchmark.py` charts. The planner itself uses the standard library only.

```bash
pip install -r requirements.txt
```

## How to run

All commands are run from the project folder.

```bash
# 1. Planner on the small dataset (prints DP table, distances, route, schedule)
python main.py

# 2. Same, with the 2-opt route improvement switched on
python main.py --two-opt

# 3. Try a different van capacity or sorting algorithm
python main.py --capacity 20
python main.py --sort quick_sort

# 4. Larger datasets
python main.py --dataset medium --capacity 120 --two-opt
python main.py --dataset large  --capacity 300 --two-opt

# 5. Your own (unseen) data
python main.py --parcels path/to/parcels.csv --edges path/to/roads.csv --depot Depot --capacity 25

# 6. Correctness tests
python -m unittest -v

# 7. Performance tests and charts (about 5 seconds; --quick for a smaller run)
python benchmark.py

# 8. Draw the map with the route (output/map_small_route.png)
python draw_map.py

# 9. Recreate the medium / large datasets
python data/generate_data.py
```

### Input file formats

`parcels.csv`

| column | meaning |
|---|---|
| parcel_id | unique id, e.g. P01 |
| weight | kg (whole number – used as a DP table index) |
| value | delivery value / revenue |
| deadline | latest delivery hour (e.g. 13 = 13:00) |
| priority | 1 normal, 2 express, 3 critical |
| destination | node name that appears in the roads file |

`roads.csv` – `from,to,distance_km` (roads are two-way, distances must be non-negative).

## Results at a glance (small dataset, capacity 30 kg)

| Step | Result |
|---|---|
| Sorting | P06 (10:00) first … P10 (17:00) last |
| Knapsack DP | 6 parcels, value **315**, weight 30/30 kg (greedy only gets 310) |
| NN route | Depot → MGRoad → Sector29 → CyberHub → DLFPhase3 → SohnaRoad → Depot = **33 km** |
| After 2-opt | Depot → Sector29 → MGRoad → CyberHub → DLFPhase3 → SohnaRoad → Depot = **32 km** (equal to the brute-force optimum) |
| Deadlines | 6 / 6 on time |

Charts from `benchmark.py` are in `output/` (`chart_sorting.png`, `chart_knapsack.png`,
`chart_dijkstra.png`, `chart_tsp_runtime.png`, `chart_tsp_quality.png`,
`chart_pipeline_breakdown.png`).

## Screenshots

Run the commands above and capture your terminal for the submission. Suggested screenshots:
`python main.py --two-opt` (DP table + route), `python -m unittest -v`, and `python benchmark.py`.
Save them in a `screenshots/` folder.
