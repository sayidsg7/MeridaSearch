"""
MeridaSearch - Demo Interactiva para PyCharm y Presentacion en Vivo (3 minutos)

En PyCharm: Clic derecho en este archivo -> Run 'main'
"""

import argparse
import os
import time
from src.engine import load_postal_dataset, MeridaSearchEngine


def find_dataset():
    candidates = (
        "data/CPdescarga.txt",
        "data/CPdescarga.csv",
        "data/CodigosPostales.xls",
    )
    for path in candidates:
        if os.path.exists(path):
            return path
    raise FileNotFoundError("No se encontro ningun archivo de datos dentro de la carpeta data/.")


def show_records(arr, max_show=12):
    if arr.size == 0:
        print("  No se encontraron resultados.")
        return
    print(f"  Encontrados: {arr.size} registro(s). Mostrando hasta {min(arr.size, max_show)}:")
    for i in range(min(arr.size, max_show)):
        r = arr.get(i)
        print(f"    [{r.postal_code}] {r.neighborhood} ({r.settlement_type}) - {r.municipality}, {r.state}")


def main():
    parser = argparse.ArgumentParser(description="MeridaSearch CLI")
    parser.add_argument("--data", type=str, default=None, help="Ruta opcional del dataset")
    args = parser.parse_args()

    data_path = args.data if args.data else find_dataset()
    print("=" * 64)
    print("     MERIDASEARCH - Yucatan Data Labs Postal Search Engine")
    print("=" * 64)
    print(f"Cargando dataset: {data_path} ...")

    t0 = time.perf_counter()
    records = load_postal_dataset(data_path)
    engine = MeridaSearchEngine(cache_capacity=128)
    engine.load_records(records, build_graph=True)
    elapsed = time.perf_counter() - t0

    print(f"Cargados {records.size:,} registros en {elapsed:.3f} s.")
    print(
        f"Indices listos -> HashTable: {len(engine.hash_index):,} CPs | "
        f"AVL: altura={engine.avl_index.get_height()} (rotaciones={engine.avl_index.rotation_count:,}) | "
        f"Trie: {engine.trie_index.word_count:,} colonias | "
        f"Grafo ({engine.graph.mode}): {engine.graph.node_count():,} nodos, {engine.graph.edge_count:,} aristas."
    )

    while True:
        print("\n--- MENU PRINCIPAL ---")
        print("1. Busqueda exacta por Codigo Postal (HashTable + LRU Cache)")
        print("2. Consulta por rango de CPs (AVL Tree)")
        print("3. Autocompletado por nombre de colonia (Trie)")
        print("4. Ordenar registros multi-llave (Insertion / Merge / Heap)")
        print("5. Top-K (Codigos Postales o Municipios con mas colonias - MinHeap)")
        print("6. Grafo: BFS alcanzables en N saltos")
        print("7. Grafo: Camino mas corto (Dijkstra)")
        print("8. Historial: Undo / Redo (Stack)")
        print("9. Cola de lote de consultas pendientes (Queue)")
        print("10. Ver estadisticas del LRU Cache")
        print("0. Salir")

        op = input("Elige una opcion: ").strip()

        if op == "1":
            cp = input("Codigo Postal (ej. 97000): ").strip()
            t0 = time.perf_counter()
            res = engine.search_postal_code(cp)
            t_idx = (time.perf_counter() - t0) * 1000

            t0 = time.perf_counter()
            engine.brute_force_exact(cp)
            t_bf = (time.perf_counter() - t0) * 1000

            show_records(res)
            print(f"  Tiempo indice: {t_idx:.4f} ms | Tiempo fuerza bruta: {t_bf:.4f} ms")

        elif op == "2":
            lo = input("CP inicio (ej. 97000): ").strip()
            hi = input("CP fin (ej. 97100): ").strip()
            t0 = time.perf_counter()
            res = engine.search_range(lo, hi)
            t_idx = (time.perf_counter() - t0) * 1000

            t0 = time.perf_counter()
            engine.brute_force_range(lo, hi)
            t_bf = (time.perf_counter() - t0) * 1000

            show_records(res)
            print(f"  Tiempo AVL: {t_idx:.4f} ms | Tiempo fuerza bruta: {t_bf:.4f} ms")

        elif op == "3":
            pref = input("Prefijo de colonia (ej. Mont): ").strip()
            t0 = time.perf_counter()
            res = engine.autocomplete_neighborhood(pref, limit=15)
            t_idx = (time.perf_counter() - t0) * 1000

            t0 = time.perf_counter()
            engine.brute_force_autocomplete(pref, limit=15)
            t_bf = (time.perf_counter() - t0) * 1000

            show_records(res)
            print(f"  Tiempo Trie: {t_idx:.4f} ms | Tiempo fuerza bruta: {t_bf:.4f} ms")

        elif op == "4":
            algo = input("Algoritmo (insertion / merge / heap) [merge]: ").strip().lower() or "merge"
            lim = int(input("Cuantos registros ordenar? [500]: ").strip() or "500")
            key_mode = input("Multi-llave: (1) Municipio->Colonia  (2) Tipo->Colonia [1]: ").strip() or "1"
            t0 = time.perf_counter()
            res = engine.sort_records(algo=algo, limit=min(lim, engine.records.size), by_type=(key_mode == "2"))
            ms = (time.perf_counter() - t0) * 1000
            print(f"  Ordenados {res.size} registros con {algo}_sort en {ms:.2f} ms.")
            show_records(res, max_show=10)

        elif op == "5":
            mode = input("Top-K por: (1) Codigos Postales  (2) Municipios [1]: ").strip() or "1"
            k = int(input("Valor de K [5]: ").strip() or "5")
            top = engine.top_k_postal_codes(k) if mode == "1" else engine.top_k_municipalities(k)
            for i in range(top.size):
                label, cnt = top.get(i)
                print(f"    #{i + 1}: {label} ({cnt:,} asentamientos)")

        elif op == "6":
            example = "Mérida Centro" if engine.graph.mode == "neighborhoods" else "Mérida, Yucatán"
            start = input(f"Nodo inicio (ej. {example}): ").strip()
            hops = int(input("Maximo de saltos N [2]: ").strip() or "2")
            reached = engine.graph.bfs_within_hops(start, hops)
            if reached.size == 0:
                print("  Nodo no encontrado en el grafo (verifica mayusculas y acentos).")
            else:
                print(f"  Alcanzables desde '{start}' en maximo {hops} salto(s):")
                for i in range(reached.size):
                    name, dist = reached.get(i)
                    print(f"    [{dist} salto(s)] {name}")

        elif op == "7":
            ex1 = "Mérida Centro" if engine.graph.mode == "neighborhoods" else "Mérida, Yucatán"
            ex2 = "Altabrisa" if engine.graph.mode == "neighborhoods" else "Progreso, Yucatán"
            a = input(f"Origen (ej. {ex1}): ").strip()
            b = input(f"Destino (ej. {ex2}): ").strip()
            dist, path = engine.graph.dijkstra_shortest_path(a, b)
            if dist is None:
                print("  No se encontro ruta entre esos nodos.")
            else:
                steps = path.to_list()
                preview = " -> ".join(steps[:8]) + (f" -> ... ({len(steps)} nodos) -> {steps[-1]}" if len(steps) > 8 else "")
                print(f"  Peso total minimo: {dist} | Saltos: {len(steps) - 1}")
                print(f"  Ruta: {preview}")

        elif op == "8":
            act = input("Escribe 'undo' o 'redo': ").strip().lower()
            item = engine.history.undo() if act == "undo" else engine.history.redo()
            print(f"  Ejecutado {act}: {item}" if item else f"  No hay nada para hacer {act}.")
            print(f"  Consulta activa actual: {engine.history.current()}")

        elif op == "9":
            print("  Encolando 3 consultas de ejemplo en FIFO...")
            engine.batch_queue.add("exact", "97000")
            engine.batch_queue.add("range", (97000, 97100))
            engine.batch_queue.add("autocomplete", "Mont")
            print(f"  Pendientes en cola: {engine.batch_queue.pending_count()}")
            outs = engine.batch_queue.process_all(engine)
            for i in range(outs.size):
                qt, arg, out = outs.get(i)
                print(f"    Procesada ({qt}, {arg}) -> {out.size} resultado(s)")

        elif op == "10":
            print(f"  Entradas en cache: {len(engine.cache)}/{engine.cache.capacity}")
            print(f"  Hits: {engine.cache.hits} | Misses: {engine.cache.misses} | Hit Rate: {engine.cache.hit_rate():.2f}%")

        elif op == "0":
            print("Hasta luego!")
            break
        else:
            print("Opcion no valida.")


if __name__ == "__main__":
    main()
