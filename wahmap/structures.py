"""Hand-written data structures used by the map."""
import math


class MinHeap:
    """Binary min-heap of (priority, item). push/pop are O(log n)."""

    def __init__(self):
        self._a = []

    def __len__(self):
        return len(self._a)

    def push(self, priority, item):
        a = self._a
        a.append((priority, item))
        i = len(a) - 1
        while i:
            parent = (i - 1) // 2
            if a[parent][0] <= a[i][0]:
                break
            a[parent], a[i] = a[i], a[parent]
            i = parent

    def pop(self):
        a = self._a
        top, last = a[0], a.pop()
        if a:
            a[0] = last
            i, n = 0, len(a)
            while True:
                child = 2 * i + 1
                if child >= n:
                    break
                if child + 1 < n and a[child + 1][0] < a[child][0]:
                    child += 1
                if a[i][0] <= a[child][0]:
                    break
                a[i], a[child] = a[child], a[i]
                i = child
        return top


class Trie:
    """Prefix tree over the words of place names (autocomplete)."""

    def __init__(self):
        self.root = {}

    def insert(self, word, value):
        node = self.root
        for ch in word.lower():
            node = node.setdefault(ch, {})
        node.setdefault("$", set()).add(value)

    def starts_with(self, prefix):
        node = self.root
        for ch in prefix.lower():
            if ch not in node:
                return set()
            node = node[ch]
        found, stack = set(), [node]
        while stack:
            cur = stack.pop()
            for key, child in cur.items():
                if key == "$":
                    found |= child
                else:
                    stack.append(child)
        return found


class KDTree:
    """2-d tree for nearest-neighbour queries on (lat, lon) points."""

    def __init__(self, points):
        """points: iterable of (lat, lon, value)."""
        points = list(points)
        lat0 = sum(p[0] for p in points) / len(points) if points else 0.0
        self.k = math.cos(math.radians(lat0))
        items = [((p[1] * self.k, p[0]), p[2]) for p in points]
        self.root = self._build(items, 0)

    def _build(self, items, axis):
        if not items:
            return None
        items.sort(key=lambda it: it[0][axis])
        mid = len(items) // 2
        return (items[mid], self._build(items[:mid], 1 - axis),
                self._build(items[mid + 1:], 1 - axis), axis)

    def nearest(self, lat, lon, k=1):
        """Return the values of the k closest points, closest first."""
        target = (lon * self.k, lat)
        best = []  # sorted list of (squared distance, order, value)
        count = 0

        def visit(node):
            nonlocal count
            if node is None:
                return
            (pt, value), left, right, axis = node
            d = (pt[0] - target[0]) ** 2 + (pt[1] - target[1]) ** 2
            if len(best) < k or d < best[-1][0]:
                count += 1
                best.append((d, count, value))
                best.sort()
                del best[k:]
            diff = target[axis] - pt[axis]
            near, far = (left, right) if diff < 0 else (right, left)
            visit(near)
            if len(best) < k or diff * diff < best[-1][0]:
                visit(far)

        visit(self.root)
        return [v for _, _, v in best]


class UnionFind:
    """Disjoint sets with path halving and union by size."""

    def __init__(self, n):
        self.parent = list(range(n))
        self.size = [1] * n

    def find(self, x):
        p = self.parent
        while p[x] != x:
            p[x] = p[p[x]]
            x = p[x]
        return x

    def union(self, a, b):
        a, b = self.find(a), self.find(b)
        if a == b:
            return
        if self.size[a] < self.size[b]:
            a, b = b, a
        self.parent[b] = a
        self.size[a] += self.size[b]
