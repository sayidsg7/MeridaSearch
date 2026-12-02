# MéridaSearch — Postal Code Search & Analytics Engine

**Group 5 — Data Structures Project**  
Integrantes:
- Sayid Israel Saadi Gutiérrez
- Jordana de Jesús Trujeque López
- Manuel Martín Osalde Ortiz

Motor de búsqueda y análisis implementado desde cero en Python para el catálogo nacional de códigos postales de **Correos de México (SEPOMEX)** (`159,591` registros).

> **Cumplimiento de librería estándar:** Ninguna estructura propia en `src/` utiliza `dict`, `set`, `deque`, `heapq` ni `.sort()`. La librería estándar de Python solo se usa como *baseline* de comparación en `benchmark.py`, para lectura de archivos (`html.parser`, `csv`), medición de tiempo/memoria (`time`, `tracemalloc`) y pruebas unitarias (`unittest`).

---

## Estructura del Repositorio

```text
MeridaSearch/
├── main.py                      # Interfaz de consola para demo en vivo
├── benchmark.py                 # Suite de benchmarks (tiempo, memoria, CSV y gráficas)
├── README.md                    # Documentación e instrucciones de ejecución
├── AI_LOG.md                    # Apéndice de uso de herramientas de IA
├── data/
│   ├── CPdescarga.txt           # Catálogo nacional oficial de Correos de México (159,591 filas)
│   └── CodigosPostales.xls      # Subconjunto oficial de Mérida, Yucatán (661 filas)
├── src/
│   ├── structures.py            # DynamicArray, HashTable, Stack, Queue, History, BatchQueue, LRUCache
│   ├── trees.py                 # PostalBST (iterativo), PostalAVL (Booster), NeighborhoodTrie
│   ├── sorting.py               # Insertion Sort, Merge Sort, Heap Sort, Multi-key, MinHeap Top-K
│   ├── graph.py                 # PostalGraph (BFS N saltos + Dijkstra)
│   └── engine.py                # Cargador (.txt/.csv y .xls HTML) + MeridaSearchEngine
├── tests/
│   └── test_meridasearch.py     # Pruebas unitarias (12 casos de prueba)
└── results/                     # Tablas CSV y gráficas PNG generadas por benchmark.py
```

---

## Módulos Implementados

- **Módulo A — Almacenamiento e índices:** `DynamicArray`, `HashTable` (*Separate Chaining* + hash polinomial + *rehashing*), `PostalBST` iterativo para rangos y `NeighborhoodTrie` (sin `dict`) para autocompletado.
- **Módulo B — Ordenamiento y ranking:** `insertion_sort` (cuadrático), `merge_sort` (divide y vencerás), `heap_sort` (basado en heap), ordenamiento multi-llave y consulta **Top-K** con `MinHeap`.
- **Módulo C — Grafo:** `PostalGraph` ponderado por proximidad de códigos postales consecutivos (`weight = max(1, |CP_B - CP_A|)`), con `bfs_within_hops` y `dijkstra_shortest_path`.
- **Módulo D — Historial:** `QueryHistory` (Undo/Redo con dos `Stack`) y `QueryBatchQueue` (cola FIFO con `Queue`).
- **Strategic Boosters:**
  1. **Árbol AVL (`PostalAVL`)** con rotaciones LL, RR, LR y RL comparado contra el BST plano en datos ordenados.
  2. **LRU Cache (`LRUCache`)** construido con `HashTable` propia + Lista Doblemente Enlazada y medición de *hit rate*.

---

## Instrucciones de Ejecución

### Requisitos
- Python 3.9 o superior.
- *(Opcional, solo para exportar gráficas PNG en `benchmark.py`)*: `pip install matplotlib`

### 1. Ejecutar pruebas unitarias
```bash
python -m unittest discover -s tests -v
```

### 2. Ejecutar la demo interactiva
```bash
python main.py
```
*(Carga automáticamente `data/CPdescarga.txt`. Para probar con otro archivo, usa `python main.py --data ruta/al/archivo`.)*

### 3. Ejecutar benchmarks
```bash
python benchmark.py
```
Los resultados en formato `.csv` y las gráficas `.png` (`n = 1,000 / 10,000 / 50,000 / 159,591`) se guardan en `results/`.

---

## Tabla de Complejidad

| Estructura / Algoritmo | Operación | Promedio | Peor Caso | Espacio |
|---|---|---|---|---|
| `DynamicArray` (Fuerza Bruta) | Escaneo lineal (Exacto / Rango / Prefijo) | O(n) | O(n) | O(n) |
| `HashTable` (Separate Chaining) | Búsqueda exacta por CP | O(1) | O(n) | O(n) |
| `PostalBST` (BST plano iterativo) | Consulta por rango `[low, high]` | O(log n + k) | O(n) (entrada ordenada) | O(n) |
| `PostalAVL` (Booster 1) | Inserción / Búsqueda / Rango | O(log n) / O(log n + k) | O(log n) / O(log n + k) | O(n) |
| `NeighborhoodTrie` | Autocompletado (prefijo L, k resultados) | O(L + k) | O(L + subárbol) | O(Σ · N) |
| `insertion_sort` | Ordenamiento multi-llave | O(n²) | O(n²) | O(n) copia |
| `merge_sort` | Ordenamiento multi-llave | O(n log n) | O(n log n) | O(n) |
| `heap_sort` | Ordenamiento multi-llave | O(n log n) | O(n log n) | O(n) copia |
| `MinHeap` Top-K | Top-K CPs o Municipios (M únicos) | O(n + M log K) | O(n + M log K) | O(M + K) |
| `PostalGraph` BFS | Alcanzables en N saltos | O(V + E) | O(V + E) | O(V + E) |
| `PostalGraph` Dijkstra | Camino más corto ponderado | O((V + E) log V) | O((V + E) log V) | O(V + E) |
| `Stack` / `Queue` | Push / Pop / Enqueue / Dequeue | O(1) | O(1) | O(q) |
| `LRUCache` (Booster 2) | Get / Put | O(1) | O(1) | O(C) |
