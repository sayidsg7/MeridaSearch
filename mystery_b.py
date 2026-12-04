import csv, time, sys
sys.setrecursionlimit(10000)

def load_values(path):
    with open(path, newline="") as f:
        return [int(row["value"]) for row in csv.DictReader(f)]

# ---------- Sorting algorithm 1: Merge sort ----------
def merge_sort(a):
    cmp = [0]
    def ms(x):
        if len(x) <= 1:
            return x
        m = len(x) // 2
        l, r = ms(x[:m]), ms(x[m:])
        out, i, j = [], 0, 0
        while i < len(l) and j < len(r):
            cmp[0] += 1
            if l[i] <= r[j]:
                out.append(l[i]); i += 1
            else:
                out.append(r[j]); j += 1
        out.extend(l[i:]); out.extend(r[j:])
        return out
    return ms(a), cmp[0]

# ---------- Sorting algorithm 2: Insertion sort ----------
def insertion_sort(a):
    a = a[:]; cmp = 0
    for i in range(1, len(a)):
        key = a[i]; j = i - 1
        while j >= 0:
            cmp += 1
            if a[j] > key:
                a[j + 1] = a[j]; j -= 1
            else:
                break
        a[j + 1] = key
    return a, cmp

# ---------- Binary search: first position + count ----------
def first_index(a, t):
    lo, hi, c = 0, len(a), 0
    while lo < hi:
        mid = (lo + hi) // 2; c += 1
        if a[mid] < t: lo = mid + 1
        else: hi = mid
    return (lo if lo < len(a) and a[lo] == t else -1), c

def count_of(a, t):
    lo, hi = 0, len(a)
    while lo < hi:
        mid = (lo + hi) // 2
        if a[mid] <= t: lo = mid + 1
        else: hi = mid
    f, _ = first_index(a, t)
    return 0 if f == -1 else lo - f

if __name__ == "__main__":
    data = load_values("mystery_set_B.csv")
    print("n =", len(data), "| distinct:", sorted(set(data)))
    for name, fn in [("Merge sort", merge_sort), ("Insertion sort", insertion_sort)]:
        t = time.perf_counter(); s, c = fn(data); dt = time.perf_counter() - t
        print(f"{name}: {dt*1000:.1f} ms, {c} comparisons, sorted ok: {s == sorted(data)}")
    s, _ = merge_sort(data)
    for t in (60, 35):
        i, c = first_index(s, t)
        print(f"{t}: first position = {i if i != -1 else 'not found'}, count = {count_of(s, t)}, binary-search steps = {c}")
