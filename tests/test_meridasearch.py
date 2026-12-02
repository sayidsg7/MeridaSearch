"""
Pruebas Unitarias de MeridaSearch (unittest)
En PyCharm: Clic derecho -> Run 'Unittests in test_meridasearch.py'
En terminal: python -m unittest discover -s tests -v
"""

import os
import unittest

from src.structures import DynamicArray, HashTable, Stack, Queue, QueryHistory, QueryBatchQueue, LRUCache
from src.trees import PostalBST, PostalAVL
from src.sorting import (
    insertion_sort,
    merge_sort,
    heap_sort,
    MinHeap,
    compare_muni_then_neighborhood,
    compare_type_then_neighborhood,
    top_k_municipalities,
    top_k_postal_codes,
)
from src.graph import PostalGraph
from src.engine import PostalRecord, load_postal_dataset, MeridaSearchEngine

XLS_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "CodigosPostales.xls")


class TestMeridaSearchFull(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.records = load_postal_dataset(XLS_PATH)
        cls.engine = MeridaSearchEngine(cache_capacity=32, build_plain_bst=True)
        cls.engine.load_records(cls.records, build_graph=True)

    def test_01_loads_real_codigos_postales_xls(self):
        self.assertEqual(self.records.size, 661)
        self.assertEqual(self.records.get(0).postal_code, "97000")
        self.assertEqual(self.records.get(0).municipality, "Mérida")

    def test_02_dynamic_array_resize_and_ops(self):
        arr = DynamicArray(initial_capacity=2)
        for i in range(25):
            arr.append(i * 3)
        self.assertEqual(arr.size, 25)
        self.assertEqual(arr.get(0), 0)
        self.assertEqual(arr.get(24), 72)
        arr.set(10, 999)
        self.assertEqual(arr.get(10), 999)
        self.assertEqual(arr.pop_last(), 72)

    def test_03_hash_table_exact_lookup_matches_brute_force(self):
        res = self.engine.search_postal_code("97000", use_cache=False)
        bf = self.engine.brute_force_exact("97000")
        self.assertEqual(res.size, bf.size)
        self.assertEqual(res.size, 8)

    def test_04_hash_table_put_get_remove_rehash(self):
        ht = HashTable(initial_capacity=8)
        for i in range(60):
            ht.put(f"cp_{i}", i)
        self.assertEqual(len(ht), 60)
        self.assertEqual(ht.get("cp_45"), 45)
        self.assertTrue(ht.remove("cp_45"))
        self.assertFalse(ht.contains("cp_45"))

    def test_05_bst_and_avl_range_query_match_brute_force(self):
        bf = self.engine.brute_force_range(97000, 97100)
        avl_res = self.engine.search_range(97000, 97100, use_avl=True)
        bst_res = self.engine.search_range(97000, 97100, use_avl=False)
        self.assertEqual(avl_res.size, bf.size)
        self.assertEqual(bst_res.size, bf.size)
        self.assertEqual(avl_res.size, 26)
        for i in range(avl_res.size - 1):
            self.assertLessEqual(avl_res.get(i).postal_code_int, avl_res.get(i + 1).postal_code_int)

    def test_06_avl_beats_plain_bst_height_on_sorted_data(self):
        self.assertEqual(self.engine.bst_index.get_height(), 136)
        self.assertLessEqual(self.engine.avl_index.get_height(), 9)
        self.assertGreater(self.engine.avl_index.rotation_count, 0)

    def test_07_trie_autocomplete_accent_and_case_insensitive(self):
        res = self.engine.autocomplete_neighborhood("mont", limit=15)
        names = [res.get(i).neighborhood for i in range(res.size)]
        self.assertIn("Montebello", names)
        self.assertIn("Montejo", names)
        res_accent = self.engine.autocomplete_neighborhood("merida", limit=5)
        self.assertGreaterEqual(res_accent.size, 1)

    def test_08_three_sorting_algorithms_identical_multi_key(self):
        sub = self.records.slice(0, 60)
        ins = insertion_sort(sub, compare_type_then_neighborhood)
        mrg = merge_sort(sub, compare_type_then_neighborhood)
        hp = heap_sort(sub, compare_type_then_neighborhood)
        expected = sorted(
            sub.to_list(),
            key=lambda r: (r.settlement_type.lower(), r.neighborhood.lower(), r.postal_code_int),
        )
        for i in range(len(expected)):
            exp = (expected[i].settlement_type, expected[i].neighborhood, expected[i].postal_code)
            self.assertEqual((ins.get(i).settlement_type, ins.get(i).neighborhood, ins.get(i).postal_code), exp)
            self.assertEqual((mrg.get(i).settlement_type, mrg.get(i).neighborhood, mrg.get(i).postal_code), exp)
            self.assertEqual((hp.get(i).settlement_type, hp.get(i).neighborhood, hp.get(i).postal_code), exp)

    def test_09_min_heap_and_top_k_queries(self):
        h = MinHeap()
        for v in (30, 10, 50, 5, 20):
            h.push(v, str(v))
        self.assertEqual([h.pop()[0] for _ in range(5)], [5, 10, 20, 30, 50])

        top_cp = top_k_postal_codes(self.records, k=3)
        self.assertEqual(top_cp.get(0), ("97305", 50))
        top_muni = top_k_municipalities(self.records, k=1)
        self.assertEqual(top_muni.get(0), ("Mérida, Yucatán", 661))

    def test_10_graph_bfs_and_dijkstra_neighborhoods(self):
        self.assertEqual(self.engine.graph.mode, "neighborhoods")
        bfs = self.engine.graph.bfs_within_hops("Mérida Centro", 2)
        self.assertGreater(bfs.size, 1)
        dist, path = self.engine.graph.dijkstra_shortest_path("Mérida Centro", "Altabrisa")
        self.assertIsNotNone(dist)
        self.assertEqual(path.get(0), "Mérida Centro")
        self.assertEqual(path.get(path.size - 1), "Altabrisa")

    def test_11_graph_dijkstra_exact_weight(self):
        g = PostalGraph()
        g.add_edge("A", "B", 2)
        g.add_edge("B", "C", 3)
        g.add_edge("A", "C", 10)
        g.add_edge("C", "D", 1)
        dist, path = g.dijkstra_shortest_path("A", "D")
        self.assertEqual(dist, 6)
        self.assertEqual(path.to_list(), ["A", "B", "C", "D"])

    def test_12_history_stack_batch_queue_and_lru_cache(self):
        hist = QueryHistory()
        hist.record(("exact", "97000"))
        hist.record(("exact", "97305"))
        self.assertEqual(hist.undo(), ("exact", "97305"))
        self.assertEqual(hist.current(), ("exact", "97000"))
        self.assertEqual(hist.redo(), ("exact", "97305"))

        bq = QueryBatchQueue()
        bq.add("exact", "97000")
        bq.add("range", (97000, 97050))
        bq.add("autocomplete", "Mont")
        out = bq.process_all(self.engine)
        self.assertEqual(out.size, 3)
        self.assertEqual(bq.pending_count(), 0)

        cache = LRUCache(capacity=2)
        cache.put("A", 1)
        cache.put("B", 2)
        self.assertEqual(cache.get("A"), (True, 1))
        cache.put("C", 3)  # Expulsa B
        self.assertEqual(cache.get("B"), (False, None))
        self.assertEqual(cache.get("C"), (True, 3))
        self.assertAlmostEqual(cache.hit_rate(), (2 / 3) * 100.0, places=2)


if __name__ == "__main__":
    unittest.main()
