"""
Modelo PostalRecord, Cargador Universal (soporta CodigosPostales.xls HTML y CPdescarga.txt/csv)
y Motor Principal MeridaSearchEngine.
"""

from html.parser import HTMLParser
from src.structures import DynamicArray, HashTable, QueryHistory, QueryBatchQueue, LRUCache
from src.trees import PostalBST, PostalAVL, NeighborhoodTrie, normalize_text
from src.sorting import (
    insertion_sort,
    merge_sort,
    heap_sort,
    compare_muni_then_neighborhood,
    compare_type_then_neighborhood,
    top_k_municipalities,
    top_k_postal_codes,
)
from src.graph import PostalGraph


class PostalRecord:
    def __init__(self, cp, neighborhood, stype, municipality, state):
        self.postal_code = cp.strip().zfill(5)
        self.postal_code_int = int(self.postal_code)
        self.neighborhood = neighborhood.strip()
        self.settlement_type = stype.strip()
        self.municipality = municipality.strip()
        self.state = state.strip()

    def municipality_label(self):
        return f"{self.municipality}, {self.state}"


class _HTMLTableParser(HTMLParser):
    """Lee archivos .xls exportados como tabla HTML por la pagina de Correos de Mexico."""

    def __init__(self):
        super().__init__()
        self.in_cell = False
        self.rows = []
        self._row = []
        self._cell = []

    def handle_starttag(self, tag, attrs):
        t = tag.lower()
        if t == "tr":
            self._row = []
        elif t in ("td", "th"):
            self.in_cell = True
            self._cell = []

    def handle_endtag(self, tag):
        t = tag.lower()
        if t in ("td", "th"):
            self.in_cell = False
            text = "".join(self._cell).replace("\xa0", " ").strip()
            self._row.append(text)
        elif t == "tr":
            if self._row:
                self.rows.append(self._row)

    def handle_data(self, data):
        if self.in_cell:
            self._cell.append(data)


def _find_col(headers, candidates, default_idx):
    for i, h in enumerate(headers):
        clean = normalize_text(h)
        for c in candidates:
            if clean == c:
                return i
    return default_idx


def load_postal_dataset(filepath, max_rows=None):
    """
    Carga el catalogo de Correos de Mexico en nuestro DynamicArray.
    Soporta:
      1. CodigosPostales.xls (formato HTML de Correos de Mexico)
      2. CPdescarga.txt / .csv (separado por '|', ',' o ';', UTF-8 o Latin-1)
    """
    records = DynamicArray(1024)
    raw_text = None
    for enc in ("utf-8-sig", "utf-8", "latin-1"):
        try:
            with open(filepath, "r", encoding=enc) as f:
                raw_text = f.read()
            break
        except UnicodeDecodeError:
            continue
    if not raw_text:
        return records

    # Caso 1: tabla HTML guardada como .xls
    if "<table" in raw_text[:500].lower():
        parser = _HTMLTableParser()
        parser.feed(raw_text)
        raw_rows = parser.rows
        start_idx = 0
        headers = None
        for i in range(min(5, len(raw_rows))):
            if len(raw_rows[i]) >= 5:
                joined = normalize_text(" ".join(raw_rows[i]))
                if "codigo postal" in joined or "asentamiento" in joined or "d_codigo" in joined:
                    headers = raw_rows[i]
                    start_idx = i + 1
                    break
        if headers is not None:
            i_cp = _find_col(headers, ("codigo postal", "d_codigo", "cp"), 0)
            i_st = _find_col(headers, ("estado", "d_estado"), 1)
            i_mu = _find_col(headers, ("municipio", "d_mnpio"), 2)
            i_ty = _find_col(headers, ("tipo de asentamiento", "d_tipo_asenta", "tipo"), 4)
            i_nb = _find_col(headers, ("asentamiento", "d_asenta", "colonia"), 5)
        else:
            i_cp, i_st, i_mu, i_ty, i_nb = 0, 1, 2, 4, 5

        for r_idx in range(start_idx, len(raw_rows)):
            if max_rows is not None and records.size >= max_rows:
                break
            parts = raw_rows[r_idx]
            if len(parts) <= max(i_cp, i_st, i_mu, i_ty, i_nb):
                continue
            cp_digits = "".join(ch for ch in parts[i_cp] if "0" <= ch <= "9")
            if not cp_digits or len(cp_digits) > 5:
                continue
            col = parts[i_nb].strip()
            stype = parts[i_ty].strip()
            muni = parts[i_mu].strip()
            state = parts[i_st].strip()
            if col and muni:
                records.append(PostalRecord(cp_digits, col, stype, muni, state))
        return records

    # Caso 2: texto plano .txt / .csv
    lines = raw_text.splitlines()
    start_idx, delim = 0, "|"
    for i in range(min(5, len(lines))):
        low = lines[i].strip().lower()
        if "d_codigo" in low or "postal_code" in low or "codigo" in low:
            delim = "|" if "|" in low else ("," if "," in low else ";")
            start_idx = i + 1
            break

    for i in range(start_idx, len(lines)):
        if max_rows is not None and records.size >= max_rows:
            break
        line = lines[i].strip()
        if not line:
            continue
        parts = line.split(delim)
        if len(parts) < 5:
            continue
        cp_digits = "".join(ch for ch in parts[0] if "0" <= ch <= "9")
        if not cp_digits or len(cp_digits) > 5:
            continue
        col = parts[1].strip()
        stype = parts[2].strip()
        muni = parts[3].strip()
        state = parts[4].strip()
        if col and muni:
            records.append(PostalRecord(cp_digits, col, stype, muni, state))
    return records


class MeridaSearchEngine:
    """Motor principal que une Modulos A, B, C, D + Boosters (AVL + LRU Cache) + Fuerza Bruta."""

    def __init__(self, cache_capacity=128, build_plain_bst=False):
        self.records = DynamicArray()
        self.hash_index = HashTable(initial_capacity=1024)
        self.avl_index = PostalAVL()
        self.bst_index = PostalBST() if build_plain_bst else None
        self.trie_index = NeighborhoodTrie()
        self.graph = PostalGraph()
        self.history = QueryHistory()
        self.batch_queue = QueryBatchQueue()
        self.cache = LRUCache(capacity=cache_capacity)
        self.build_plain_bst = build_plain_bst

    def load_records(self, records, build_graph=True):
        self.records = records
        self.hash_index = HashTable(initial_capacity=max(64, records.size // 2))
        self.avl_index = PostalAVL()
        self.bst_index = PostalBST() if self.build_plain_bst else None
        self.trie_index = NeighborhoodTrie()
        self.cache = LRUCache(capacity=self.cache.capacity)
        for i in range(records.size):
            r = records.get(i)
            self.hash_index.append_record(r.postal_code, r)
            self.avl_index.insert(r.postal_code_int, r)
            if self.bst_index is not None:
                self.bst_index.insert(r.postal_code_int, r)
            self.trie_index.insert(r.neighborhood, r)
        if build_graph:
            self.graph = PostalGraph()
            self.graph.build_from_records(records)

    # --- Consultas indexadas ---
    def search_postal_code(self, cp, use_cache=True, record_history=True):
        key = str(cp).strip().zfill(5)
        if use_cache:
            hit, val = self.cache.get(key)
            if hit:
                if record_history:
                    self.history.record(("exact", key, val.size))
                return val
        res = self.hash_index.get(key) or DynamicArray()
        if use_cache:
            self.cache.put(key, res)
        if record_history:
            self.history.record(("exact", key, res.size))
        return res

    def search_range(self, low_cp, high_cp, use_avl=True, record_history=True):
        low, high = int(low_cp), int(high_cp)
        if use_avl or self.bst_index is None:
            res = self.avl_index.range_query(low, high)
        else:
            res = self.bst_index.range_query(low, high)
        if record_history:
            self.history.record(("range", (low, high), res.size))
        return res

    def autocomplete_neighborhood(self, prefix, limit=20, record_history=True):
        res = self.trie_index.autocomplete(prefix, limit=limit)
        if record_history:
            self.history.record(("autocomplete", prefix, res.size))
        return res

    # --- Fuerza bruta O(n) (solo para comparar en benchmark) ---
    def brute_force_exact(self, cp):
        key = str(cp).strip().zfill(5)
        res = DynamicArray()
        for i in range(self.records.size):
            r = self.records.get(i)
            if r.postal_code == key:
                res.append(r)
        return res

    def brute_force_range(self, low_cp, high_cp):
        low, high = int(low_cp), int(high_cp)
        res = DynamicArray()
        for i in range(self.records.size):
            r = self.records.get(i)
            if low <= r.postal_code_int <= high:
                res.append(r)
        return res

    def brute_force_autocomplete(self, prefix, limit=20):
        clean = normalize_text(prefix)
        res = DynamicArray()
        if not clean:
            return res
        for i in range(self.records.size):
            r = self.records.get(i)
            if normalize_text(r.neighborhood).startswith(clean):
                res.append(r)
                if res.size >= limit:
                    break
        return res

    # --- Modulo B ---
    def sort_records(self, algo="merge", limit=None, by_type=False):
        data = self.records if limit is None else self.records.slice(0, limit)
        cmp_fn = compare_type_then_neighborhood if by_type else compare_muni_then_neighborhood
        if algo == "insertion":
            return insertion_sort(data, cmp_fn)
        if algo == "heap":
            return heap_sort(data, cmp_fn)
        return merge_sort(data, cmp_fn)

    def top_k_municipalities(self, k=10):
        return top_k_municipalities(self.records, k=k)

    def top_k_postal_codes(self, k=10):
        return top_k_postal_codes(self.records, k=k)
