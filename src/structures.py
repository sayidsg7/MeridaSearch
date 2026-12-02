"""
Estructuras de datos base implementadas desde cero (sin dict, set, deque ni list.append nativo):
- Modulo A: DynamicArray (estructura lineal propia) y HashTable (Separate Chaining)
- Modulo D: Stack (Undo/Redo) y Queue (lote de consultas pendientes)
- Booster 2: LRUCache (HashTable propia + Lista Doblemente Enlazada)
"""


class DynamicArray:
    """Arreglo dinamico propio con arreglo fijo interno que duplica su capacidad al llenarse."""

    def __init__(self, initial_capacity=16):
        self.capacity = max(1, initial_capacity)
        self.size = 0
        self._data = [None] * self.capacity

    def _resize(self, new_capacity):
        new_data = [None] * new_capacity
        for i in range(self.size):
            new_data[i] = self._data[i]
        self._data = new_data
        self.capacity = new_capacity

    def append(self, item):
        if self.size == self.capacity:
            self._resize(self.capacity * 2)
        self._data[self.size] = item
        self.size += 1

    def get(self, index):
        if index < 0:
            index += self.size
        if index < 0 or index >= self.size:
            raise IndexError("DynamicArray: indice fuera de rango")
        return self._data[index]

    def set(self, index, value):
        if index < 0:
            index += self.size
        if index < 0 or index >= self.size:
            raise IndexError("DynamicArray: indice fuera de rango")
        self._data[index] = value

    def pop_last(self):
        if self.size == 0:
            raise IndexError("DynamicArray: arreglo vacio")
        item = self._data[self.size - 1]
        self._data[self.size - 1] = None
        self.size -= 1
        return item

    def copy(self):
        out = DynamicArray(max(16, self.size))
        for i in range(self.size):
            out.append(self._data[i])
        return out

    def slice(self, start, end):
        start = max(0, start)
        end = min(self.size, end)
        out = DynamicArray(max(16, end - start))
        for i in range(start, end):
            out.append(self._data[i])
        return out

    def is_empty(self):
        return self.size == 0

    def to_list(self):
        """Solo para imprimir o comparar contra la libreria estandar en benchmarks."""
        return [self._data[i] for i in range(self.size)]

    def __len__(self):
        return self.size

    def __iter__(self):
        for i in range(self.size):
            yield self._data[i]


class _Node:
    """Nodo enlazado simple para Stack y Queue."""

    def __init__(self, data):
        self.data = data
        self.next = None


class Stack:
    """Pila LIFO propia (O(1) en push y pop)."""

    def __init__(self):
        self.top = None
        self.size = 0

    def push(self, item):
        node = _Node(item)
        node.next = self.top
        self.top = node
        self.size += 1

    def pop(self):
        if self.top is None:
            return None
        val = self.top.data
        self.top = self.top.next
        self.size -= 1
        return val

    def peek(self):
        return None if self.top is None else self.top.data

    def is_empty(self):
        return self.size == 0

    def clear(self):
        self.top = None
        self.size = 0

    def __len__(self):
        return self.size


class Queue:
    """Cola FIFO propia con punteros front y rear (O(1) en enqueue y dequeue)."""

    def __init__(self):
        self.front = None
        self.rear = None
        self.size = 0

    def enqueue(self, item):
        node = _Node(item)
        if self.rear is None:
            self.front = node
            self.rear = node
        else:
            self.rear.next = node
            self.rear = node
        self.size += 1

    def dequeue(self):
        if self.front is None:
            return None
        val = self.front.data
        self.front = self.front.next
        if self.front is None:
            self.rear = None
        self.size -= 1
        return val

    def peek(self):
        return None if self.front is None else self.front.data

    def is_empty(self):
        return self.size == 0

    def __len__(self):
        return self.size


class QueryHistory:
    """Modulo D: Historial de consultas con Undo / Redo usando dos Stacks propios."""

    def __init__(self):
        self.undo_stack = Stack()
        self.redo_stack = Stack()

    def record(self, query_info):
        self.undo_stack.push(query_info)
        self.redo_stack.clear()

    def undo(self):
        if self.undo_stack.is_empty():
            return None
        item = self.undo_stack.pop()
        self.redo_stack.push(item)
        return item

    def redo(self):
        if self.redo_stack.is_empty():
            return None
        item = self.redo_stack.pop()
        self.undo_stack.push(item)
        return item

    def current(self):
        return self.undo_stack.peek()


class QueryBatchQueue:
    """Modulo D: Cola FIFO para encolar y ejecutar un lote de consultas pendientes."""

    def __init__(self):
        self.pending = Queue()

    def add(self, query_type, arg):
        self.pending.enqueue((query_type, arg))

    def pending_count(self):
        return self.pending.size

    def process_all(self, engine):
        results = DynamicArray()
        while not self.pending.is_empty():
            qtype, arg = self.pending.dequeue()
            if qtype == "exact":
                out = engine.search_postal_code(arg)
            elif qtype == "range":
                out = engine.search_range(arg[0], arg[1])
            elif qtype == "autocomplete":
                out = engine.autocomplete_neighborhood(arg)
            else:
                raise ValueError(f"Tipo de consulta desconocido: {qtype}")
            results.append((qtype, arg, out))
        return results


class _HashNode:
    def __init__(self, key, value):
        self.key = key
        self.value = value
        self.next = None


class HashTable:
    """
    Modulo A: Tabla Hash propia con resolucion de colisiones por Separate Chaining.
    Usa funcion hash polinomial propia (base 31) y rehashing automatico (> 0.75).
    """

    def __init__(self, initial_capacity=64, max_load_factor=0.75):
        self.capacity = max(8, initial_capacity)
        self.max_load_factor = max_load_factor
        self.size = 0
        self.collisions = 0
        self._buckets = [None] * self.capacity

    def _hash(self, key):
        h = 0
        for ch in str(key):
            h = (h * 31 + ord(ch)) % self.capacity
        return h

    def _rehash(self, new_capacity):
        old_buckets = self._buckets
        self.capacity = new_capacity
        self._buckets = [None] * new_capacity
        self.size = 0
        self.collisions = 0
        for head in old_buckets:
            cur = head
            while cur is not None:
                self.put(cur.key, cur.value)
                cur = cur.next

    def put(self, key, value):
        if (self.size + 1) / self.capacity > self.max_load_factor:
            self._rehash(self.capacity * 2 + 1)

        idx = self._hash(key)
        cur = self._buckets[idx]
        while cur is not None:
            if cur.key == key:
                cur.value = value
                return
            cur = cur.next

        if self._buckets[idx] is not None:
            self.collisions += 1

        node = _HashNode(key, value)
        node.next = self._buckets[idx]
        self._buckets[idx] = node
        self.size += 1

    def get(self, key, default=None):
        cur = self._buckets[self._hash(key)]
        while cur is not None:
            if cur.key == key:
                return cur.value
            cur = cur.next
        return default

    def contains(self, key):
        cur = self._buckets[self._hash(key)]
        while cur is not None:
            if cur.key == key:
                return True
            cur = cur.next
        return False

    def remove(self, key):
        idx = self._hash(key)
        cur = self._buckets[idx]
        prev = None
        while cur is not None:
            if cur.key == key:
                if prev is None:
                    self._buckets[idx] = cur.next
                else:
                    prev.next = cur.next
                self.size -= 1
                return True
            prev = cur
            cur = cur.next
        return False

    def append_record(self, key, record):
        """Agrupa varias colonias que comparten el mismo codigo postal."""
        arr = self.get(key)
        if arr is None:
            arr = DynamicArray(4)
            arr.append(record)
            self.put(key, arr)
        else:
            arr.append(record)

    def items(self):
        out = DynamicArray(max(16, self.size))
        for head in self._buckets:
            cur = head
            while cur is not None:
                out.append((cur.key, cur.value))
                cur = cur.next
        return out

    def load_factor(self):
        return self.size / self.capacity

    def __len__(self):
        return self.size


class _DLLNode:
    def __init__(self, key, value):
        self.key = key
        self.value = value
        self.prev = None
        self.next = None


class LRUCache:
    """
    Strategic Booster 2: Cache LRU en O(1) usando nuestra HashTable
    + una Lista Doblemente Enlazada propia. Mide hits, misses y hit_rate.
    """

    def __init__(self, capacity=128):
        self.capacity = max(1, capacity)
        self.map = HashTable(initial_capacity=max(32, capacity * 2))
        self.head = _DLLNode(None, None)
        self.tail = _DLLNode(None, None)
        self.head.next = self.tail
        self.tail.prev = self.head
        self.hits = 0
        self.misses = 0

    def _unlink(self, node):
        node.prev.next = node.next
        node.next.prev = node.prev

    def _add_front(self, node):
        node.prev = self.head
        node.next = self.head.next
        self.head.next.prev = node
        self.head.next = node

    def get(self, key):
        node = self.map.get(key)
        if node is None:
            self.misses += 1
            return False, None
        self.hits += 1
        self._unlink(node)
        self._add_front(node)
        return True, node.value

    def put(self, key, value):
        existing = self.map.get(key)
        if existing is not None:
            existing.value = value
            self._unlink(existing)
            self._add_front(existing)
            return

        if len(self.map) >= self.capacity:
            lru = self.tail.prev
            if lru is not self.head:
                self._unlink(lru)
                self.map.remove(lru.key)

        node = _DLLNode(key, value)
        self._add_front(node)
        self.map.put(key, node)

    def hit_rate(self):
        total = self.hits + self.misses
        return 0.0 if total == 0 else (self.hits / total) * 100.0

    def reset_stats(self):
        self.hits = 0
        self.misses = 0

    def __len__(self):
        return len(self.map)
