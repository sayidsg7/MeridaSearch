# AI Usage Log (Apéndice)

**Equipo:** Group 5 (Sayid Israel Saadi Gutiérrez, Jordana de Jesús Trujeque López, Manuel Martín Osalde Ortiz)  
**Proyecto:** MéridaSearch

| Área | Herramienta | Cómo se utilizó | Verificación |
|---|---|---|---|
| Estructuras de datos y módulos | Gemini | Apoyo en el diseño e implementación modular desde cero (`DynamicArray`, `HashTable`, `PostalBST`, `PostalAVL`, `NeighborhoodTrie`, `MinHeap`, `PostalGraph`, `Stack`, `Queue`, `LRUCache`) sin contenedores nativos de Python. | Revisión manual de cada archivo en `src/` confirmando que no se utilizan `dict`, `set`, `deque`, `heapq` ni `.sort()`. |
| Cargador de archivos SEPOMEX | Gemini | Apoyo para soportar tanto el catálogo nacional `CPdescarga.txt` (159,591 filas, `latin-1`, separado por `|`) como archivos `.xls` en formato HTML (`CodigosPostales.xls`). | Validación mediante pruebas unitarias y ejecución del motor completo sobre los 159,591 registros oficiales. |
| Benchmarks y pruebas unitarias | Gemini | Apoyo para estructurar `benchmark.py` (`time.perf_counter`, `tracemalloc`, exportación CSV/PNG) y los casos de prueba en `tests/test_meridasearch.py`. | Ejecución local de las 12 pruebas unitarias (100% aprobadas) y generación de resultados oficiales en `results/`. |
