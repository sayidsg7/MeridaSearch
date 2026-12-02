# AI Usage Log (Apéndice)

**Equipo:** Group 5 (Sayid Israel Saadi Gutiérrez, Jordana de Jesús Trujeque López, Manuel Martín Osalde Ortiz)  
**Proyecto:** MéridaSearch

| Área | Herramienta | Cómo se utilizó | Verificación |
|---|---|---|---|
| Estructuras de datos y módulos | Gemini | Apoyo en el diseño e implementación modular desde cero (`DynamicArray`, `HashTable`, `PostalBST`, `PostalAVL`, `NeighborhoodTrie`, `MinHeap`, `PostalGraph`, `Stack`, `Queue`, `LRUCache`) sin contenedores nativos de Python. | Revisión manual de cada archivo en `src/` confirmando que no se utilizan `dict`, `set`, `deque`, `heapq` ni `.sort()`. |
| Lectura de `CodigosPostales.xls` | Gemini | Identificación del formato HTML interno del archivo `.xls` de Correos de México e implementación del parser con `html.parser`. | Validación mediante pruebas unitarias sobre los 661 registros cargados. |
| Benchmarks y pruebas unitarias | Gemini | Apoyo para estructurar `benchmark.py` (`time.perf_counter`, `tracemalloc`, exportación CSV/PNG) y los casos de prueba en `tests/test_meridasearch.py`. | Ejecución local de las 12 pruebas unitarias (100% aprobadas) y verificación de resultados en `results/`. |
