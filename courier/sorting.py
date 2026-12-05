"""
sorting.py - Phase 2 (part 1): Package prioritisation.

Three sorting algorithms are implemented so they can be compared:

    Algorithm       Best        Average     Worst       Space   Stable
    ------------    --------    --------    --------    -----   ------
    Insertion sort  O(n)        O(n^2)      O(n^2)      O(1)    yes
    Quick sort      O(n log n)  O(n log n)  O(n^2)      O(log n) no
    Merge sort      O(n log n)  O(n log n)  O(n log n)  O(n)    yes

Merge sort is selected as the "best" sorting algorithm for parcels because
  * its O(n log n) bound is guaranteed (no bad pivot case like quick sort);
  * it is stable, so parcels with the same (deadline, priority) keep the
    order in which they arrived at the depot (first come, first served).

All functions take a `key` function and return a NEW sorted list; the
input list is never modified.
"""

import random


def identity(x):
    return x


# --------------------------------------------------------------------------
# Merge sort  (divide and conquer)
# --------------------------------------------------------------------------
def merge_sort(items, key=identity):
    """Sort `items` by key(item) using top-down merge sort."""
    items = list(items)
    if len(items) <= 1:
        return items

    mid = len(items) // 2
    left = merge_sort(items[:mid], key)     # T(n/2)
    right = merge_sort(items[mid:], key)    # T(n/2)
    return _merge(left, right, key)         # O(n)
    # Recurrence: T(n) = 2T(n/2) + O(n)  =>  T(n) = O(n log n)


def _merge(left, right, key):
    """Merge two already-sorted lists into one sorted list."""
    result = []
    i = j = 0
    while i < len(left) and j < len(right):
        # '<=' (not '<') keeps equal keys in original order -> stable
        if key(left[i]) <= key(right[j]):
            result.append(left[i])
            i += 1
        else:
            result.append(right[j])
            j += 1
    # one of the two lists may still have elements left
    result.extend(left[i:])
    result.extend(right[j:])
    return result


# --------------------------------------------------------------------------
# Quick sort  (divide and conquer, randomised pivot)
# --------------------------------------------------------------------------
def quick_sort(items, key=identity):
    """Sort using quick sort with a random pivot and 3-way partition.

    The random pivot makes the O(n^2) worst case very unlikely, and the
    3-way partition (less / equal / greater) handles many equal keys well.
    """
    items = list(items)
    if len(items) <= 1:
        return items

    pivot_key = key(random.choice(items))
    less = [x for x in items if key(x) < pivot_key]
    equal = [x for x in items if key(x) == pivot_key]
    greater = [x for x in items if key(x) > pivot_key]
    return quick_sort(less, key) + equal + quick_sort(greater, key)


# --------------------------------------------------------------------------
# Insertion sort  (incremental)
# --------------------------------------------------------------------------
def insertion_sort(items, key=identity):
    """Simple insertion sort. Fast for tiny or nearly-sorted lists only."""
    items = list(items)
    for i in range(1, len(items)):
        current = items[i]
        current_key = key(current)
        j = i - 1
        # shift bigger elements one place to the right
        while j >= 0 and key(items[j]) > current_key:
            items[j + 1] = items[j]
            j -= 1
        items[j + 1] = current
    return items


SORTING_ALGORITHMS = {
    "merge_sort": merge_sort,
    "quick_sort": quick_sort,
    "insertion_sort": insertion_sort,
}


def prioritize_parcels(parcels, algorithm="merge_sort"):
    """Return parcels ordered by (earliest deadline, highest priority)."""
    sort_fn = SORTING_ALGORITHMS[algorithm]
    return sort_fn(parcels, key=lambda p: p.sort_key())
