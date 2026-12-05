"""
knapsack.py - Phase 2 (part 2): Box filling with 0/1 Knapsack (Dynamic Programming).

Problem: the delivery van can carry at most W kg. Each parcel i has a
weight w[i] and a value v[i]. A parcel is either taken whole or left
behind (0/1). Choose the set of parcels with the maximum total value
whose total weight is <= W.

DP definition
    dp[i][c] = best value using only the first i parcels with capacity c

Recurrence
    dp[0][c] = 0                                   (no parcels -> no value)
    dp[i][c] = dp[i-1][c]                          if w[i] > c   (cannot take)
             = max(dp[i-1][c],                     (skip parcel i)
                   v[i] + dp[i-1][c - w[i]])       (take parcel i)

Answer = dp[n][W]. Chosen parcels are found by walking the table backwards:
if dp[i][c] != dp[i-1][c] then parcel i was taken.

Time  : O(n * W)      (pseudo-polynomial: depends on the numeric value of W)
Space : O(n * W) for the full table (needed to recover the chosen items),
        O(W) for the space-optimised value-only version below.

A greedy "best value/weight ratio first" method is also provided only for
comparison - it is fast (O(n log n)) but NOT always optimal for 0/1 knapsack.
"""


def knapsack_01(parcels, capacity):
    """Solve 0/1 knapsack exactly.

    Returns (best_value, selected_parcels, dp_table).
    `selected_parcels` keeps the same relative order as `parcels`
    (so if the input is priority-sorted, the output is too).
    """
    n = len(parcels)
    W = int(capacity)
    # (n+1) x (W+1) table filled with 0
    dp = [[0] * (W + 1) for _ in range(n + 1)]

    for i in range(1, n + 1):
        w = parcels[i - 1].weight
        v = parcels[i - 1].value
        prev_row = dp[i - 1]
        row = dp[i]
        for c in range(W + 1):
            row[c] = prev_row[c]                    # option 1: skip parcel
            if w <= c and v + prev_row[c - w] > row[c]:
                row[c] = v + prev_row[c - w]        # option 2: take parcel

    # ---- backtrack to find which parcels were taken ----
    selected = []
    c = W
    for i in range(n, 0, -1):
        if dp[i][c] != dp[i - 1][c]:       # value changed -> parcel i taken
            selected.append(parcels[i - 1])
            c -= parcels[i - 1].weight
    selected.reverse()                      # restore input order

    return dp[n][W], selected, dp


def knapsack_01_value_only(parcels, capacity):
    """Space-optimised DP using a single 1-D array, O(W) memory.

    Capacity is scanned from high to low so that each parcel is used at
    most once (scanning low to high would turn it into unbounded knapsack).
    Gives the optimal VALUE only (the item list cannot be rebuilt).
    """
    W = int(capacity)
    dp = [0] * (W + 1)
    for p in parcels:
        for c in range(W, p.weight - 1, -1):
            if dp[c - p.weight] + p.value > dp[c]:
                dp[c] = dp[c - p.weight] + p.value
    return dp[W]


def greedy_by_ratio(parcels, capacity):
    """Greedy heuristic: take parcels with the highest value/weight first.

    Used only to show why DP is needed: greedy can miss the optimum.
    Returns (total_value, selected_parcels).
    """
    order = sorted(parcels, key=lambda p: p.value / p.weight, reverse=True)
    remaining = capacity
    total = 0
    chosen = []
    for p in order:
        if p.weight <= remaining:
            chosen.append(p)
            remaining -= p.weight
            total += p.value
    return total, chosen


def format_dp_table(parcels, dp, capacity, max_cols=None):
    """Return the DP table as a printable string (for small inputs)."""
    W = int(capacity)
    cols = range(W + 1) if max_cols is None else range(min(W, max_cols) + 1)
    width = max(4, len(str(dp[-1][-1])) + 1)
    header = "item(w,v)".ljust(14) + "".join(str(c).rjust(width) for c in cols)
    lines = [header, "-" * len(header)]
    lines.append("0 (none)".ljust(14) + "".join(str(dp[0][c]).rjust(width) for c in cols))
    for i, p in enumerate(parcels, start=1):
        label = f"{p.parcel_id}({p.weight},{p.value})"
        lines.append(label.ljust(14) + "".join(str(dp[i][c]).rjust(width) for c in cols))
    return "\n".join(lines)
