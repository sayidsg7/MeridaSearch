"""
MeridaSearch - Suite de Benchmarks (Corazon del Proyecto)

Mide tiempo (ms) y memoria pico (MB con tracemalloc) con n = 1,000 / 10,000 / 50,000 / full dataset:
1. Busqueda exacta por CP:  Fuerza Bruta vs HashTable propia vs Python dict (baseline)
2. Consulta por rango:      Fuerza Bruta vs AVL propio
3. Autocompletado colonia:  Fuerza Bruta vs Trie propio
4. Ordenamiento multi-llave: Insertion Sort vs Merge Sort vs Heap Sort vs Python sorted()
5. Booster 1:               BST plano vs AVL con datos ordenados (altura, tiempo, rotaciones)
6. Booster 2:               LRU Cache (hit rate en trafico repetido 80/20)

Guarda tablas CSV y graficas PNG (si matplotlib esta instalado) dentro de results/
para usarlas directamente en el Technical Report.

En PyCharm: Clic derecho -> Run 'benchmark'
"""

import argparse
import csv
import os
import random
import time
import tracemalloc

from src.engine import load_postal_dataset, MeridaSearchEngine
from src.trees import PostalBST, PostalAVL
from src.sorting import (
    insertion_sort,
    merge_sort,
    heap_sort,
    compare_muni_then_neighborhood,
)


def save_csv(path, rows):
    if not rows:
        return
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def export_charts(out_dir, query_rows, bst_avl_rows, sort_rows):
    try:
        import matplotlib.pyplot as plt
    except ImportError:
        print("Nota: matplotlib no esta instalado; se guardaron los CSV en", out_dir)
        return

    os.makedirs(out_dir, exist_ok=True)

    # Grafica 1: Fuerza Bruta vs Indices (3 tipos de consulta)
    if len(query_rows) >= 2:
        ns = [r["n"] for r in query_rows]
        fig, axes = plt.subplots(1, 3, figsize=(15, 4.5))

        axes[0].plot(ns, [r["bf_exact_ms"] for r in query_rows], "o-", label="Fuerza Bruta O(n)")
        axes[0].plot(ns, [r["hash_exact_ms"] for r in query_rows], "s-", label="HashTable propia O(1)")
        axes[0].plot(ns, [r["pydict_exact_ms"] for r in query_rows], "^--", label="Python dict (baseline)")
        axes[0].set_title("Busqueda Exacta por CP")
        axes[0].set_xlabel("Tamano del dataset (n)")
        axes[0].set_ylabel("Tiempo promedio (ms)")
        axes[0].legend()
        axes[0].grid(True, alpha=0.3)

        axes[1].plot(ns, [r["bf_range_ms"] for r in query_rows], "o-", label="Fuerza Bruta O(n)")
        axes[1].plot(ns, [r["avl_range_ms"] for r in query_rows], "s-", label="AVL propio O(log n + k)")
        axes[1].set_title("Consulta por Rango (97000-97299)")
        axes[1].set_xlabel("Tamano del dataset (n)")
        axes[1].set_ylabel("Tiempo promedio (ms)")
        axes[1].legend()
        axes[1].grid(True, alpha=0.3)

        axes[2].plot(ns, [r["bf_autocomplete_ms"] for r in query_rows], "o-", label="Fuerza Bruta O(n)")
        axes[2].plot(ns, [r["trie_autocomplete_ms"] for r in query_rows], "s-", label="Trie propio O(L + k)")
        axes[2].set_title("Autocompletado de Colonias")
        axes[2].set_xlabel("Tamano del dataset (n)")
        axes[2].set_ylabel("Tiempo promedio (ms)")
        axes[2].legend()
        axes[2].grid(True, alpha=0.3)

        plt.tight_layout()
        plt.savefig(os.path.join(out_dir, "query_benchmarks.png"), dpi=150)
        plt.close()

    # Grafica 2: Altura BST normal vs AVL en datos ordenados
    if bst_avl_rows:
        bn = [r["n"] for r in bst_avl_rows]
        plt.figure(figsize=(7, 4.5))
        plt.plot(bn, [r["bst_height"] for r in bst_avl_rows], "o-", label="BST plano (degenerado)")
        plt.plot(bn, [r["avl_height"] for r in bst_avl_rows], "s-", label="AVL auto-balanceado")
        plt.title("Booster 1: Altura BST vs AVL con Entrada Ordenada")
        plt.xlabel("Registros insertados (ordenados por CP)")
        plt.ylabel("Altura del arbol")
        plt.legend()
        plt.grid(True, alpha=0.3)
        plt.tight_layout()
        plt.savefig(os.path.join(out_dir, "bst_vs_avl_height.png"), dpi=150)
        plt.close()

    # Grafica 3: Comparacion de algoritmos de ordenamiento
    if len(sort_rows) >= 2:
        sn = [r["n"] for r in sort_rows]
        ins_n = [r["n"] for r in sort_rows if r["insertion_ms"] != ""]
        ins_v = [r["insertion_ms"] for r in sort_rows if r["insertion_ms"] != ""]
        plt.figure(figsize=(7, 4.5))
        if ins_n:
            plt.plot(ins_n, ins_v, "o-", label="Insertion Sort O(n^2)")
        plt.plot(sn, [r["merge_ms"] for r in sort_rows], "s-", label="Merge Sort O(n log n)")
        plt.plot(sn, [r["heap_ms"] for r in sort_rows], "d-", label="Heap Sort O(n log n)")
        plt.plot(sn, [r["python_sorted_ms"] for r in sort_rows], "^--", label="Python sorted() (baseline)")
        plt.title("Modulo B: Comparacion de Ordenamiento Multi-llave")
        plt.xlabel("Registros ordenados (n)")
        plt.ylabel("Tiempo (ms)")
        plt.legend()
        plt.grid(True, alpha=0.3)
        plt.tight_layout()
        plt.savefig(os.path.join(out_dir, "sorting_benchmarks.png"), dpi=150)
        plt.close()

    print(f"Graficas PNG guardadas en {out_dir}/")


def run_benchmark(data_path, out_dir="results"):
    records = load_postal_dataset(data_path)
    print(f"Dataset: {data_path} ({records.size:,} registros validos)\n")

    # 1. Consultas principales (n = 1,000 / 10,000 / 50,000 / full)
    sizes = []
    for target in (1000, 10000, 50000, records.size):
        actual = min(target, records.size)
        if actual not in sizes:
            sizes.append(actual)

    query_rows = []
    print("=== 1. CONSULTAS: FUERZA BRUTA vs INDICES PROPIOS vs PYTHON DICT ===")
    print(f"{'n':>8} | {'Build(ms)':>9} | {'PeakMB':>6} | {'BF Exact':>9} | {'Hash':>8} | {'PyDict':>8} | {'BF Range':>9} | {'AVL':>8} | {'BF Auto':>9} | {'Trie':>8}")
    print("-" * 108)

    for n in sizes:
        step = max(1, records.size // n)
        sub = records.slice(0, 0)
        idx = 0
        while sub.size < n and idx < records.size:
            sub.append(records.get(idx))
            idx += step

        tracemalloc.start()
        t0 = time.perf_counter()
        eng = MeridaSearchEngine(cache_capacity=256, build_plain_bst=False)
        eng.load_records(sub, build_graph=False)
        build_ms = (time.perf_counter() - t0) * 1000
        _, peak_bytes = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        peak_mb = peak_bytes / (1024 * 1024)

        # Baseline estandar de Python (SOLO para comparar)
        py_dict = {}
        for i in range(sub.size):
            r = sub.get(i)
            py_dict.setdefault(r.postal_code, []).append(r)

        rng = random.Random(42)
        cps = [sub.get(rng.randrange(sub.size)).postal_code for _ in range(30)]
        prefs = ["mont", "san", "cen", "las", "mer", "alt", "los", "vil", "jar", "fra"]

        t0 = time.perf_counter()
        for cp in cps:
            eng.brute_force_exact(cp)
        bf_ex = ((time.perf_counter() - t0) * 1000) / len(cps)

        t0 = time.perf_counter()
        for cp in cps:
            eng.search_postal_code(cp, use_cache=False, record_history=False)
        ht_ex = ((time.perf_counter() - t0) * 1000) / len(cps)

        t0 = time.perf_counter()
        for cp in cps:
            _ = py_dict.get(cp, [])
        py_ex = ((time.perf_counter() - t0) * 1000) / len(cps)

        t0 = time.perf_counter()
        for _ in range(15):
            eng.brute_force_range(97000, 97299)
        bf_rg = ((time.perf_counter() - t0) * 1000) / 15

        t0 = time.perf_counter()
        for _ in range(15):
            eng.search_range(97000, 97299, use_avl=True, record_history=False)
        av_rg = ((time.perf_counter() - t0) * 1000) / 15

        t0 = time.perf_counter()
        for p in prefs:
            eng.brute_force_autocomplete(p, limit=20)
        bf_au = ((time.perf_counter() - t0) * 1000) / len(prefs)

        t0 = time.perf_counter()
        for p in prefs:
            eng.autocomplete_neighborhood(p, limit=20, record_history=False)
        tr_au = ((time.perf_counter() - t0) * 1000) / len(prefs)

        print(
            f"{sub.size:>8} | {build_ms:>9.1f} | {peak_mb:>6.1f} | "
            f"{bf_ex:>7.3f}ms | {ht_ex:>6.4f}ms | {py_ex:>6.4f}ms | "
            f"{bf_rg:>7.3f}ms | {av_rg:>6.4f}ms | "
            f"{bf_au:>7.3f}ms | {tr_au:>6.4f}ms"
        )
        query_rows.append({
            "n": sub.size,
            "build_ms": round(build_ms, 2),
            "peak_memory_mb": round(peak_mb, 2),
            "bf_exact_ms": round(bf_ex, 5),
            "hash_exact_ms": round(ht_ex, 5),
            "pydict_exact_ms": round(py_ex, 5),
            "bf_range_ms": round(bf_rg, 5),
            "avl_range_ms": round(av_rg, 5),
            "bf_autocomplete_ms": round(bf_au, 5),
            "trie_autocomplete_ms": round(tr_au, 5),
        })

    # 2. Ordenamiento multi-llave
    print("\n=== 2. MODULO B: ORDENAMIENTO MULTI-LLAVE ===")
    sort_rows = []
    for target in (500, 1000, 3000, 10000):
        if target > records.size and sort_rows and sort_rows[-1]["n"] == records.size:
            break
        n = min(target, records.size)
        py_sample = records.slice(0, n).to_list()
        random.Random(7).shuffle(py_sample)
        sub = records.slice(0, 0)
        for item in py_sample:
            sub.append(item)

        if n <= 3000:
            t0 = time.perf_counter()
            insertion_sort(sub, compare_muni_then_neighborhood)
            ins_ms = (time.perf_counter() - t0) * 1000
            ins_txt = f"{ins_ms:8.2f} ms"
        else:
            ins_ms = ""
            ins_txt = " (omitido)"

        t0 = time.perf_counter()
        merge_sort(sub, compare_muni_then_neighborhood)
        mrg_ms = (time.perf_counter() - t0) * 1000

        t0 = time.perf_counter()
        heap_sort(sub, compare_muni_then_neighborhood)
        hp_ms = (time.perf_counter() - t0) * 1000

        t0 = time.perf_counter()
        sorted(py_sample, key=lambda r: (r.municipality.lower(), r.neighborhood.lower(), r.postal_code_int))
        py_ms = (time.perf_counter() - t0) * 1000

        print(f"  n={n:>5} | Insertion={ins_txt} | Merge={mrg_ms:7.2f} ms | Heap={hp_ms:7.2f} ms | PySorted={py_ms:6.2f} ms")
        sort_rows.append({
            "n": n,
            "insertion_ms": round(ins_ms, 3) if ins_ms != "" else "",
            "merge_ms": round(mrg_ms, 3),
            "heap_ms": round(hp_ms, 3),
            "python_sorted_ms": round(py_ms, 3),
        })

    # 3. Booster 1: BST plano vs AVL con datos ordenados
    print("\n=== 3. BOOSTER 1: BST PLANO vs AVL (DATOS ORDENADOS) ===")
    bst_avl_rows = []
    bst_targets = (200, 400, records.size) if records.size < 1000 else (1000, 3000, 6000)
    for target in bst_targets:
        n = min(target, records.size)
        if bst_avl_rows and bst_avl_rows[-1]["n"] == n:
            continue
        sub = records.slice(0, n)
        bst, avl = PostalBST(), PostalAVL()

        t0 = time.perf_counter()
        for i in range(sub.size):
            r = sub.get(i)
            bst.insert(r.postal_code_int, r)
        t_bst = (time.perf_counter() - t0) * 1000

        t0 = time.perf_counter()
        for i in range(sub.size):
            r = sub.get(i)
            avl.insert(r.postal_code_int, r)
        t_avl = (time.perf_counter() - t0) * 1000

        deep_keys = [sub.get(sub.size - 1 - (i % min(50, sub.size))).postal_code_int for i in range(50)]
        t0 = time.perf_counter()
        for k in deep_keys:
            bst.search(k)
        s_bst = ((time.perf_counter() - t0) * 1000) / len(deep_keys)

        t0 = time.perf_counter()
        for k in deep_keys:
            avl.search(k)
        s_avl = ((time.perf_counter() - t0) * 1000) / len(deep_keys)

        print(
            f"  n={n:>5} | BST alt={bst.get_height():>4} ({t_bst:6.1f} ms, busq={s_bst:.4f}ms) | "
            f"AVL alt={avl.get_height():>2} ({t_avl:6.1f} ms, busq={s_avl:.4f}ms, rot={avl.rotation_count})"
        )
        bst_avl_rows.append({
            "n": n,
            "bst_height": bst.get_height(),
            "avl_height": avl.get_height(),
            "bst_build_ms": round(t_bst, 2),
            "avl_build_ms": round(t_avl, 2),
            "bst_search_ms": round(s_bst, 5),
            "avl_search_ms": round(s_avl, 5),
            "avl_rotations": avl.rotation_count,
        })

    # 4. Booster 2: LRU Cache Hit Rate (80/20)
    print("\n=== 4. BOOSTER 2: LRU CACHE (TRAFICO 80/20) ===")
    sub_cache = records.slice(0, min(10000, records.size))
    eng_c = MeridaSearchEngine(cache_capacity=64)
    eng_c.load_records(sub_cache, build_graph=False)
    rng = random.Random(99)
    hot = [sub_cache.get(rng.randrange(sub_cache.size)).postal_code for _ in range(min(20, sub_cache.size))]
    cold = [sub_cache.get(rng.randrange(sub_cache.size)).postal_code for _ in range(min(200, sub_cache.size))]
    queries = [rng.choice(hot) if rng.random() < 0.8 else rng.choice(cold) for _ in range(1000)]

    eng_c.cache.reset_stats()
    t0 = time.perf_counter()
    for cp in queries:
        eng_c.search_postal_code(cp, use_cache=True, record_history=False)
    t_cached = (time.perf_counter() - t0) * 1000

    print(
        f"  1,000 consultas (cap=64) -> Hits={eng_c.cache.hits}, Misses={eng_c.cache.misses}, "
        f"Hit Rate={eng_c.cache.hit_rate():.2f}% (tiempo total={t_cached:.2f} ms)"
    )

    save_csv(os.path.join(out_dir, "query_benchmarks.csv"), query_rows)
    save_csv(os.path.join(out_dir, "sorting_benchmarks.csv"), sort_rows)
    save_csv(os.path.join(out_dir, "bst_vs_avl_benchmarks.csv"), bst_avl_rows)
    save_csv(os.path.join(out_dir, "lru_cache_stats.csv"), [{
        "queries": 1000,
        "capacity": 64,
        "hits": eng_c.cache.hits,
        "misses": eng_c.cache.misses,
        "hit_rate_pct": round(eng_c.cache.hit_rate(), 2),
        "total_ms": round(t_cached, 3),
    }])
    export_charts(out_dir, query_rows, bst_avl_rows, sort_rows)


def main():
    parser = argparse.ArgumentParser(description="MeridaSearch Benchmark Suite")
    parser.add_argument("--data", type=str, default=None, help="Ruta del dataset")
    parser.add_argument("--out", type=str, default="results", help="Carpeta de salida")
    args = parser.parse_args()

    data_path = args.data
    if data_path is None:
        for candidate in ("data/CPdescarga.txt", "data/CPdescarga.csv", "data/CodigosPostales.xls"):
            if os.path.exists(candidate):
                data_path = candidate
                break

    if not data_path or not os.path.exists(data_path):
        print("No se encontro dataset. Coloca CPdescarga.txt o CodigosPostales.xls en data/.")
        return

    run_benchmark(data_path, out_dir=args.out)


if __name__ == "__main__":
    main()
