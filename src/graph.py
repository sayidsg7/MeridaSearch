"""
Modulo C - Grafo, BFS (N saltos) y Camino mas corto (Dijkstra)

Modelo y justificacion de aristas y pesos:
- Si el dataset tiene multiples municipios (ej. CPdescarga.txt nacional):
  * Nodos: municipios ("Municipio, Estado").
  * Aristas: dos municipios se conectan si tienen codigos postales consecutivos
    dentro del mismo estado (Correos de Mexico asigna bloques contiguos por zona geografica).
- Si el dataset tiene un solo municipio (ej. CodigosPostales.xls solo de Merida):
  * Nodos: colonias / asentamientos de Merida.
  * Aristas: dos colonias se conectan si comparten codigo postal o tienen CPs consecutivos.
- Peso de cada arista: weight = max(1, |CP_B - CP_A|).
  Siempre es positivo (>= 1), por lo que el algoritmo de Dijkstra es 100% valido.
"""

from src.structures import DynamicArray, HashTable, Queue
from src.sorting import MinHeap, merge_sort


class GraphEdge:
    def __init__(self, neighbor, weight):
        self.neighbor = neighbor
        self.weight = weight


def _cmp_pair(a, b):
    if a[0] != b[0]:
        return -1 if a[0] < b[0] else 1
    if a[1] != b[1]:
        return -1 if a[1] < b[1] else 1
    return 0


class PostalGraph:
    """Grafo no dirigido ponderado implementado con HashTable + DynamicArray."""

    def __init__(self):
        self.adj = HashTable(initial_capacity=256)
        self.edge_count = 0
        self.mode = "municipalities"

    def add_node(self, name):
        if not self.adj.contains(name):
            self.adj.put(name, DynamicArray(4))

    def add_edge(self, u, v, weight):
        if u == v:
            return
        weight = max(1, weight)
        self.add_node(u)
        self.add_node(v)
        if self._add_directed(u, v, weight):
            self.edge_count += 1
        self._add_directed(v, u, weight)

    def _add_directed(self, src, dst, weight):
        edges = self.adj.get(src)
        for i in range(edges.size):
            e = edges.get(i)
            if e.neighbor == dst:
                if weight < e.weight:
                    e.weight = weight
                return False
        edges.append(GraphEdge(dst, weight))
        return True

    def get_neighbors(self, name):
        edges = self.adj.get(name)
        return edges if edges is not None else DynamicArray()

    def node_count(self):
        return len(self.adj)

    def build_from_records(self, records, connect_states=True):
        unique_munis = HashTable(initial_capacity=64)
        for i in range(records.size):
            unique_munis.put(records.get(i).municipality_label(), True)

        # Modo 1: un solo municipio -> grafo de colonias (ideal para CodigosPostales.xls)
        if len(unique_munis) <= 1:
            self.mode = "neighborhoods"
            pairs = DynamicArray(records.size)
            for i in range(records.size):
                r = records.get(i)
                self.add_node(r.neighborhood)
                pairs.append((r.postal_code_int, r.neighborhood))
            sp = merge_sort(pairs, _cmp_pair)
            for i in range(sp.size - 1):
                cp1, n1 = sp.get(i)
                cp2, n2 = sp.get(i + 1)
                if n1 != n2:
                    self.add_edge(n1, n2, max(1, cp2 - cp1))
            return

        # Modo 2: varios municipios -> grafo de municipios
        self.mode = "municipalities"
        state_pairs = HashTable(initial_capacity=64)
        seen = HashTable(initial_capacity=1024)
        for i in range(records.size):
            r = records.get(i)
            muni = r.municipality_label()
            self.add_node(muni)
            pk = f"{r.postal_code_int}|{muni}"
            if not seen.contains(pk):
                seen.put(pk, True)
                arr = state_pairs.get(r.state)
                if arr is None:
                    arr = DynamicArray(32)
                    state_pairs.put(r.state, arr)
                arr.append((r.postal_code_int, muni))

        bounds = DynamicArray(64)
        states = state_pairs.items()
        for s in range(states.size):
            _, pairs = states.get(s)
            sp = merge_sort(pairs, _cmp_pair)
            if sp.size > 0:
                bounds.append((sp.get(0)[0], sp.get(0)[1], sp.get(sp.size - 1)[0], sp.get(sp.size - 1)[1]))
            for i in range(sp.size - 1):
                cp1, m1 = sp.get(i)
                cp2, m2 = sp.get(i + 1)
                if m1 != m2:
                    self.add_edge(m1, m2, max(1, cp2 - cp1))

        if connect_states and bounds.size > 1:
            sb = merge_sort(bounds, _cmp_pair)
            for i in range(sb.size - 1):
                _, _, lcp, lm = sb.get(i)
                fcp, fm, _, _ = sb.get(i + 1)
                self.add_edge(lm, fm, max(1, abs(fcp - lcp)))

    def bfs_within_hops(self, start, max_hops):
        """BFS: todo lo alcanzable desde `start` en maximo `max_hops` saltos."""
        res = DynamicArray(16)
        if not self.adj.contains(start) or max_hops < 0:
            return res
        visited = HashTable(initial_capacity=64)
        q = Queue()
        visited.put(start, True)
        q.enqueue((start, 0))

        while not q.is_empty():
            cur, hops = q.dequeue()
            res.append((cur, hops))
            if hops < max_hops:
                nbrs = self.get_neighbors(cur)
                for i in range(nbrs.size):
                    nxt = nbrs.get(i).neighbor
                    if not visited.contains(nxt):
                        visited.put(nxt, True)
                        q.enqueue((nxt, hops + 1))
        return res

    def dijkstra_shortest_path(self, start, end):
        """Camino mas corto ponderado con Dijkstra usando MinHeap y HashTable propios."""
        if not self.adj.contains(start) or not self.adj.contains(end):
            return None, DynamicArray()
        dist = HashTable(initial_capacity=128)
        prev = HashTable(initial_capacity=128)
        visited = HashTable(initial_capacity=128)
        pq = MinHeap()
        dist.put(start, 0)
        pq.push(0, start)

        while not pq.is_empty():
            d, cur = pq.pop()
            if visited.contains(cur):
                continue
            visited.put(cur, True)
            if cur == end:
                break
            nbrs = self.get_neighbors(cur)
            for i in range(nbrs.size):
                edge = nbrs.get(i)
                if visited.contains(edge.neighbor):
                    continue
                nd = d + edge.weight
                old = dist.get(edge.neighbor)
                if old is None or nd < old:
                    dist.put(edge.neighbor, nd)
                    prev.put(edge.neighbor, cur)
                    pq.push(nd, edge.neighbor)

        final_d = dist.get(end)
        if final_d is None:
            return None, DynamicArray()
        rev = DynamicArray(16)
        node = end
        while node is not None:
            rev.append(node)
            node = prev.get(node)
        path = DynamicArray(rev.size)
        for i in range(rev.size - 1, -1, -1):
            path.append(rev.get(i))
        return final_d, path
