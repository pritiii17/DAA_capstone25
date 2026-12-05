# Viva / Demonstration Notes

Study these until you can explain every line yourself. The viva may ask you to trace by hand,
change the code, run unseen data or find a bug.

---

## 1. Hand traces

### 1.1 Merge sort (keys are deadlines only, for a short example)

Input `[13, 11, 12, 10]`

```
split      [13, 11]            [12, 10]
split      [13] [11]           [12] [10]
merge      [11, 13]            [10, 12]
merge      compare 11 vs 10 -> 10;  11 vs 12 -> 11;  13 vs 12 -> 12;  copy 13
result     [10, 11, 12, 13]
```
Levels = log₂ n, each level does O(n) work → O(n log n).
**Stable** because `_merge` uses `<=` – on a tie the left element (which came first) is taken first.

### 1.2 0/1 knapsack (textbook example used in the tests)

Items (w, v): A(1,1), B(3,4), C(4,5), D(5,7). Capacity W = 7.

| i \ c | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
|---|---|---|---|---|---|---|---|---|
| 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 | 0 |
| A(1,1) | 0 | 1 | 1 | 1 | 1 | 1 | 1 | 1 |
| B(3,4) | 0 | 1 | 1 | 4 | 5 | 5 | 5 | 5 |
| C(4,5) | 0 | 1 | 1 | 4 | 5 | 6 | 6 | 9 |
| D(5,7) | 0 | 1 | 1 | 4 | 5 | 7 | 8 | 9 |

Example cell: dp[C][7] = max(dp[B][7] = 5, 5 + dp[B][7−4 = 3] = 5 + 4 = 9) = 9.

Backtrack from dp[D][7] = 9:
* dp[D][7] = 9 = dp[C][7] → D **not** taken.
* dp[C][7] = 9 ≠ dp[B][7] = 5 → **C taken**, c = 7 − 4 = 3.
* dp[B][3] = 4 ≠ dp[A][3] = 1 → **B taken**, c = 0.
* Answer: {B, C}, value 9, weight 7.

### 1.3 Dijkstra from Depot on the small map

| Step | Node popped (dist) | Relaxed / updated |
|---|---|---|
| 1 | Depot (0) | Sector14 = 4, SohnaRoad = 7, Udyog = 5 |
| 2 | Sector14 (4) | MGRoad = 7, Sector29 = 8 |
| 3 | Udyog (5) | CyberHub = 7, Palam = 11 |
| 4 | CyberHub (7) | DLFPhase3 = 9 |
| 5 | MGRoad (7) | – (no improvement) |
| 6 | SohnaRoad (7) | GolfCourse = 13, Badshahpur = 11 |
| 7 | Sector29 (8) | – |
| 8 | DLFPhase3 (9) | – |
| 9 | Badshahpur (11) | – |
| 10 | Palam (11) | – |
| 11 | GolfCourse (13) | – |

Path to DLFPhase3: prev = CyberHub → Udyog → Depot, so **Depot → Udyog → CyberHub → DLFPhase3 = 9 km**.
(When distances tie, the heap pops the node whose name comes first alphabetically, because tuples `(dist, name)` are compared.)

### 1.4 Nearest neighbour + 2-opt (small dataset)

See `docs/REPORT.md` §3.3. NN gives 33 km. 2-opt swaps MGRoad and Sector29:
edges (Depot–MGRoad 7) + (Sector29–CyberHub 5) = 12 are replaced by (Depot–Sector29 8) + (MGRoad–CyberHub 3) = 11 → saves 1 km → 32 km (optimal).

---

## 2. Complexity cheat sheet

| Algorithm | Time | Space | Note |
|---|---|---|---|
| Merge sort | O(n log n) all cases | O(n) | stable |
| Quick sort | O(n log n) avg, O(n²) worst | O(log n) stack (this version builds new lists: O(n)) | not stable |
| Insertion sort | O(n²), O(n) if already sorted | O(1) | stable |
| 0/1 knapsack DP | O(n·W) | O(n·W) / O(W) | pseudo-polynomial |
| Greedy ratio | O(n log n) | O(n) | not optimal for 0/1 |
| Dijkstra (heap) | O((V+E) log V) | O(V) | no negative weights |
| Dijkstra (array) | O(V²) | O(V) | good only for dense graphs |
| Nearest neighbour | O(k²) | O(k) | approximation |
| 2-opt | O(k²) per pass | O(k) | local search |
| Brute-force TSP | O(k!) | O(k) | only k ≤ ~9 |

---

## 3. Likely questions and short answers

**Why merge sort and not quick sort, when quick sort was faster in the benchmark?**
Merge sort is guaranteed O(n log n) and stable. Quick sort can degrade to O(n²) with bad pivots and is not stable, so two parcels with the same deadline and priority could swap order. Quick sort’s speed in Python comes from list comprehensions running in C, not a better complexity.

**Why is knapsack called pseudo-polynomial?**
O(n·W) is polynomial in the *value* of W, but W needs only log W bits to write down, so it is exponential in the input size. Changing kg to grams multiplies the work by 1000.

**Why not fractional (greedy) knapsack?**
A parcel can’t be cut in half. Greedy by value/weight is optimal only for the fractional version. Counter-example: W = 50, items (10,60),(20,100),(30,120): greedy = 160, optimal = 220.

**Why does Dijkstra fail with negative edges?**
It finalises the closest node assuming no later path can be shorter. A negative edge found later could make it shorter. Use Bellman-Ford instead (O(VE)).

**Why run Dijkstra from each stop instead of Floyd-Warshall?**
Floyd-Warshall is O(V³) for all pairs of the whole map. We need only k + 1 sources: O(k (V+E) log V), much less when k ≪ V.

**Why is TSP solved approximately?**
TSP is NP-hard; exact methods are O(k!) (brute force) or O(k²·2ᵏ) (Held-Karp DP). NN is O(k²) and here stays within ~5 % of optimal; with 2-opt within ~1 %.

**Why did some parcels arrive late on the medium/large datasets?**
The knapsack maximises value only and NN minimises distance only; neither looks at deadlines. With one van and 40+ stops the trip simply takes too long. Fixes: multiple trips/vans, an urgency bonus in the value, or a time-window-aware route.

**Why an adjacency list?**
Space O(V+E) instead of O(V²), and Dijkstra visits only real neighbours of each node.

---

## 4. "Modify the code" practice

| Asked change | Where / how |
|---|---|
| Sort by priority first, then deadline | `Parcel.sort_key` in `models.py`: `return (-self.priority, self.deadline)` |
| Use quick sort in the pipeline | `python main.py --sort quick_sort` |
| Different capacity | `python main.py --capacity 25` |
| Prefer urgent parcels in the knapsack | in `knapsack_01`, use `v = parcels[i-1].value * parcels[i-1].priority` |
| One-way roads | in `Graph.add_edge`, remove the line `self.adj[v].append((u, w))` |
| Different depot | `python main.py --depot CyberHub` |
| Unseen dataset | `python main.py --parcels new.csv --edges new_roads.csv --capacity 40` |
| Show DP table for medium data | `python main.py --dataset medium --capacity 40 --show-table` (wide!) |

## 5. Typical bugs to be able to spot

* Knapsack 1-D loop going **upwards** (`for c in range(p.weight, W+1)`) → parcels reused (unbounded knapsack).
* `_merge` using `<` instead of `<=` → still sorted but **not stable**.
* Dijkstra without the `if u in visited: continue` check → still correct but re-processes stale heap entries (slower).
* Forgetting the return leg `dist_matrix[current][depot]` in NN → tour length too short.
* Weight given as a float (e.g. 2.5 kg) → `range()` / list index error in the DP table; weights must be integers.
