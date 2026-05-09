"""
queue_ds.py
Implementación propia de la estructura de datos Queue (Cola).
Basada en lista enlazada para O(1) en enqueue y dequeue.
"""


class Node:
    """Nodo de la lista enlazada interna."""

    def __init__(self, data):
        self.data = data
        self.next = None


class Queue:
    """
    Cola FIFO implementada con lista enlazada simple.
    - enqueue: agrega al final  → O(1)
    - dequeue: extrae del frente → O(1)
    """

    def __init__(self):
        self._head = None   # frente de la cola
        self._tail = None   # final de la cola
        self._size = 0

    # ------------------------------------------------------------------
    # Operaciones principales
    # ------------------------------------------------------------------

    def enqueue(self, item):
        """Agrega un elemento al final de la cola."""
        new_node = Node(item)
        if self._tail is None:
            self._head = new_node
            self._tail = new_node
        else:
            self._tail.next = new_node
            self._tail = new_node
        self._size += 1

    def dequeue(self):
        """Elimina y retorna el elemento del frente de la cola."""
        if self.is_empty():
            raise IndexError("dequeue en cola vacía")
        data = self._head.data
        self._head = self._head.next
        if self._head is None:
            self._tail = None
        self._size -= 1
        return data

    def peek(self):
        """Retorna el frente sin eliminarlo."""
        if self.is_empty():
            raise IndexError("peek en cola vacía")
        return self._head.data

    def is_empty(self):
        """Retorna True si la cola está vacía."""
        return self._size == 0

    def size(self):
        """Retorna el número de elementos en la cola."""
        return self._size

    def clear(self):
        """Vacía la cola completamente."""
        self._head = None
        self._tail = None
        self._size = 0

    def __len__(self):
        return self._size

    def __repr__(self):
        items = []
        current = self._head
        while current:
            items.append(repr(current.data))
            current = current.next
        return f"Queue([{' -> '.join(items)}])"
