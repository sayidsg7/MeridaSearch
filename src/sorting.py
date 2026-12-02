"""
Modulo B - Ordenamiento y Ranking:
1. Insertion Sort (cuadratico O(n^2))
2. Merge Sort (divide y venceras O(n log n))
3. Heap Sort (basado en heap O(n log n))
4. Comparadores multi-llave (municipio -> colonia, o tipo -> colonia)
5. MinHeap propio + consultas Top-K (municipios o codigos postales con mas asentamientos)
"""

from src.structures import DynamicArray, HashTable


def compare_muni_then_neighborhood(a, b):
    """Multi-llave: 1) municipio, 2) colonia/asentamiento, 3) codigo postal."""
    m1, m2 = a.municipality.lower(), b.municipality.lower()
    if m1 != m2:
        return -1 if m1 < m2 else 1
    n1, n2 = a.neighborhood.lower(), b.neighborhood.lower()
    if n1 != n2:
        return -1 if n1 < n2 else 1
    if a.postal_code_int != b.postal_code_int:
        return -1 if a.postal_code_int < b.postal_code_int else 1
    return 0


def compare_type_then_neighborhood(a, b):
    """Multi-llave alternativa: 1) tipo de asentamiento, 2) colonia, 3) codigo postal."""
    t1, t2 = a.settlement_type.lower(), b.settlement_type.lower()
    if t1 != t2:
        return -1 if t1 < t2 else 1
    n1, n2 = a.neighborhood.lower(), b.neighborhood.lower()
    if n1 != n2:
        return -1 if n1 < n2 else 1
    if a.postal_code_int != b.postal_code_int:
        return -1 if a.postal_code_int < b.postal_code_int else 1
    return 0


def insertion_sort(records, cmp_fn=compare_muni_then_neighborhood):
    """Familia cuadratica O(n^2)."""
    arr = records.copy()
    for i in range(1, arr.size):
        key_item = arr.get(i)
        j = i - 1
        while j >= 0 and cmp_fn(arr.get(j), key_item) > 0:
            arr.set(j + 1, arr.get(j))
            j -= 1
        arr.set(j + 1, key_item)
    return arr


def merge_sort(records, cmp_fn=compare_muni_then_neighborhood):
    """Familia divide y venceras O(n log n)."""
    n = records.size
    if n <= 1:
        return records.copy()
    mid = n // 2
    left = merge_sort(records.slice(0, mid), cmp_fn)
    right = merge_sort(records.slice(mid, n), cmp_fn)

    merged = DynamicArray(left.size + right.size)
    i = j = 0
    while i < left.size and j < right.size:
        if cmp_fn(left.get(i), right.get(j)) <= 0:
            merged.append(left.get(i))
            i += 1
        else:
            merged.append(right.get(j))
            j += 1
    while i < left.size:
        merged.append(left.get(i))
        i += 1
    while j < right.size:
        merged.append(right.get(j))
        j += 1
    return merged


def heap_sort(records, cmp_fn=compare_muni_then_neighborhood):
    """Familia basada en heap O(n log n)."""
    arr = records.copy()
    n = arr.size
    for i in range(n // 2 - 1, -1, -1):
        _sift_down_max(arr, n, i, cmp_fn)
    for end in range(n - 1, 0, -1):
        top = arr.get(0)
        arr.set(0, arr.get(end))
        arr.set(end, top)
        _sift_down_max(arr, end, 0, cmp_fn)
    return arr


def _sift_down_max(arr, heap_size, idx, cmp_fn):
    while True:
        largest = idx
        left = 2 * idx + 1
        right = 2 * idx + 2
        if left < heap_size and cmp_fn(arr.get(left), arr.get(largest)) > 0:
            largest = left
        if right < heap_size and cmp_fn(arr.get(right), arr.get(largest)) > 0:
            largest = right
        if largest == idx:
            break
        tmp = arr.get(idx)
        arr.set(idx, arr.get(largest))
        arr.set(largest, tmp)
        idx = largest


class MinHeap:
    """Min-Heap binario propio usado en Top-K y Dijkstra."""

    def __init__(self):
        self.data = DynamicArray(32)

    def push(self, priority, value):
        self.data.append((priority, value))
        idx = self.data.size - 1
        while idx > 0:
            parent = (idx - 1) // 2
            if self.data.get(idx)[0] < self.data.get(parent)[0]:
                tmp = self.data.get(idx)
                self.data.set(idx, self.data.get(parent))
                self.data.set(parent, tmp)
                idx = parent
            else:
                break

    def pop(self):
        if self.data.size == 0:
            return None
        smallest = self.data.get(0)
        last = self.data.pop_last()
        if self.data.size > 0:
            self.data.set(0, last)
            idx, n = 0, self.data.size
            while True:
                s = idx
                l = 2 * idx + 1
                r = 2 * idx + 2
                if l < n and self.data.get(l)[0] < self.data.get(s)[0]:
                    s = l
                if r < n and self.data.get(r)[0] < self.data.get(s)[0]:
                    s = r
                if s == idx:
                    break
                tmp = self.data.get(idx)
                self.data.set(idx, self.data.get(s))
                self.data.set(s, tmp)
                idx = s
        return smallest

    def peek(self):
        return None if self.data.size == 0 else self.data.get(0)

    def is_empty(self):
        return self.data.size == 0

    def __len__(self):
        return self.data.size


def _extract_top_k(counts_table, k):
    heap = MinHeap()
    items = counts_table.items()
    for i in range(items.size):
        label, cnt = items.get(i)
        if len(heap) < k:
            heap.push(cnt, label)
        elif cnt > heap.peek()[0]:
            heap.pop()
            heap.push(cnt, label)

    temp = DynamicArray(len(heap))
    while not heap.is_empty():
        cnt, label = heap.pop()
        temp.append((label, cnt))

    ranked = DynamicArray(temp.size)
    for i in range(temp.size - 1, -1, -1):
        ranked.append(temp.get(i))
    return ranked


def top_k_municipalities(records, k=10):
    """Top-K municipios con mas asentamientos en O(n + M log K)."""
    if k <= 0 or records.size == 0:
        return DynamicArray()
    counts = HashTable(initial_capacity=256)
    for i in range(records.size):
        label = records.get(i).municipality_label()
        counts.put(label, counts.get(label, 0) + 1)
    return _extract_top_k(counts, k)


def top_k_postal_codes(records, k=10):
    """Top-K codigos postales con mas asentamientos en O(n + C log K)."""
    if k <= 0 or records.size == 0:
        return DynamicArray()
    counts = HashTable(initial_capacity=512)
    for i in range(records.size):
        cp = records.get(i).postal_code
        counts.put(cp, counts.get(cp, 0) + 1)
    return _extract_top_k(counts, k)
