"""
Arboles implementados desde cero:
- Modulo A: PostalBST (BST iterativo para consultas por rango)
- Booster 1: PostalAVL (Arbol AVL auto-balanceado con rotaciones LL, RR, LR y RL)
- Modulo A: NeighborhoodTrie (Trie sin usar dict de Python para autocompletado)
"""

from src.structures import DynamicArray, Stack, Queue


def normalize_text(text):
    """Convierte a minusculas y elimina acentos comunes para facilitar busquedas."""
    accents = (("á", "a"), ("é", "e"), ("í", "i"), ("ó", "o"), ("ú", "u"), ("ü", "u"))
    out = DynamicArray(len(text) + 1)
    for ch in text.strip().lower():
        for old_c, new_c in accents:
            if ch == old_c:
                ch = new_c
                break
        out.append(ch)
    return "".join(out.to_list())


class _BSTNode:
    def __init__(self, key, record):
        self.key = key
        self.records = DynamicArray(4)
        self.records.append(record)
        self.left = None
        self.right = None


class PostalBST:
    """
    BST plano (iterativo usando nuestra pila Stack).
    Al ser iterativo no falla con RecursionError cuando los codigos postales
    vienen ordenados, lo que permite compararlo justamente contra el AVL.
    """

    def __init__(self):
        self.root = None
        self.node_count = 0

    def insert(self, key, record):
        if self.root is None:
            self.root = _BSTNode(key, record)
            self.node_count = 1
            return
        cur = self.root
        while True:
            if key == cur.key:
                cur.records.append(record)
                return
            elif key < cur.key:
                if cur.left is None:
                    cur.left = _BSTNode(key, record)
                    self.node_count += 1
                    return
                cur = cur.left
            else:
                if cur.right is None:
                    cur.right = _BSTNode(key, record)
                    self.node_count += 1
                    return
                cur = cur.right

    def search(self, key):
        cur = self.root
        while cur is not None:
            if key == cur.key:
                return cur.records
            cur = cur.left if key < cur.key else cur.right
        return None

    def range_query(self, low, high):
        res = DynamicArray(32)
        if self.root is None or low > high:
            return res
        st = Stack()
        cur = self.root
        while cur is not None or not st.is_empty():
            while cur is not None:
                st.push(cur)
                cur = cur.left if cur.key > low else None
            cur = st.pop()
            if low <= cur.key <= high:
                for i in range(cur.records.size):
                    res.append(cur.records.get(i))
            cur = cur.right if cur.key < high else None
        return res

    def get_height(self):
        if self.root is None:
            return 0
        best = 0
        st = Stack()
        st.push((self.root, 1))
        while not st.is_empty():
            node, depth = st.pop()
            if depth > best:
                best = depth
            if node.left is not None:
                st.push((node.left, depth + 1))
            if node.right is not None:
                st.push((node.right, depth + 1))
        return best


class _AVLNode:
    def __init__(self, key, record):
        self.key = key
        self.records = DynamicArray(4)
        self.records.append(record)
        self.left = None
        self.right = None
        self.height = 1


class PostalAVL:
    """Strategic Booster 1: Arbol AVL auto-balanceado con rotaciones LL, RR, LR y RL."""

    def __init__(self):
        self.root = None
        self.node_count = 0
        self.rotation_count = 0

    def _h(self, node):
        return 0 if node is None else node.height

    def _update(self, node):
        lh = self._h(node.left)
        rh = self._h(node.right)
        node.height = 1 + (lh if lh > rh else rh)

    def _balance_factor(self, node):
        return 0 if node is None else self._h(node.left) - self._h(node.right)

    def _rotate_right(self, y):
        x = y.left
        y.left = x.right
        x.right = y
        self._update(y)
        self._update(x)
        self.rotation_count += 1
        return x

    def _rotate_left(self, x):
        y = x.right
        x.right = y.left
        y.left = x
        self._update(x)
        self._update(y)
        self.rotation_count += 1
        return y

    def insert(self, key, record):
        self.root = self._insert_rec(self.root, key, record)

    def _insert_rec(self, node, key, record):
        if node is None:
            self.node_count += 1
            return _AVLNode(key, record)
        if key == node.key:
            node.records.append(record)
            return node
        if key < node.key:
            node.left = self._insert_rec(node.left, key, record)
        else:
            node.right = self._insert_rec(node.right, key, record)

        self._update(node)
        bf = self._balance_factor(node)

        if bf > 1 and key < node.left.key:      # Caso LL
            return self._rotate_right(node)
        if bf < -1 and key > node.right.key:    # Caso RR
            return self._rotate_left(node)
        if bf > 1 and key > node.left.key:      # Caso LR
            node.left = self._rotate_left(node.left)
            return self._rotate_right(node)
        if bf < -1 and key < node.right.key:    # Caso RL
            node.right = self._rotate_right(node.right)
            return self._rotate_left(node)
        return node

    def search(self, key):
        cur = self.root
        while cur is not None:
            if key == cur.key:
                return cur.records
            cur = cur.left if key < cur.key else cur.right
        return None

    def range_query(self, low, high):
        res = DynamicArray(32)
        if low <= high:
            self._range_rec(self.root, low, high, res)
        return res

    def _range_rec(self, node, low, high, res):
        if node is None:
            return
        if node.key > low:
            self._range_rec(node.left, low, high, res)
        if low <= node.key <= high:
            for i in range(node.records.size):
                res.append(node.records.get(i))
        if node.key < high:
            self._range_rec(node.right, low, high, res)

    def get_height(self):
        return self._h(self.root)


class _TrieEdge:
    def __init__(self, char, child):
        self.char = char
        self.child = child
        self.next = None


class _TrieNode:
    def __init__(self):
        self.children_head = None
        self.is_end = False
        self.records = None

    def get_child(self, ch):
        cur = self.children_head
        while cur is not None:
            if cur.char == ch:
                return cur.child
            cur = cur.next
        return None

    def add_child(self, ch):
        child = _TrieNode()
        edge = _TrieEdge(ch, child)
        edge.next = self.children_head
        self.children_head = edge
        return child


class NeighborhoodTrie:
    """Modulo A: Arbol de prefijos (Trie) sin dict de Python para autocompletar colonias."""

    def __init__(self):
        self.root = _TrieNode()
        self.word_count = 0

    def insert(self, neighborhood_name, record):
        clean = normalize_text(neighborhood_name)
        if not clean:
            return
        cur = self.root
        for ch in clean:
            nxt = cur.get_child(ch)
            cur = cur.add_child(ch) if nxt is None else nxt
        if not cur.is_end:
            cur.is_end = True
            cur.records = DynamicArray(2)
            self.word_count += 1
        cur.records.append(record)

    def autocomplete(self, prefix, limit=20):
        res = DynamicArray(min(limit, 32))
        clean = normalize_text(prefix)
        if not clean or limit <= 0:
            return res

        cur = self.root
        for ch in clean:
            cur = cur.get_child(ch)
            if cur is None:
                return res

        q = Queue()
        q.enqueue(cur)
        while not q.is_empty() and res.size < limit:
            node = q.dequeue()
            if node.is_end and node.records is not None:
                for i in range(node.records.size):
                    if res.size >= limit:
                        break
                    res.append(node.records.get(i))
            edge = node.children_head
            while edge is not None:
                q.enqueue(edge.child)
                edge = edge.next
        return res
