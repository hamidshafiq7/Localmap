"""Graph building and path finding."""
import math
from collections import deque

from .structures import MinHeap, UnionFind

SPEED = {  # km/h for driving
    "motorway": 90, "trunk": 70, "primary": 55, "secondary": 45,
    "tertiary": 40, "unclassified": 30, "residential": 25,
    "living_street": 15, "service": 15, "track": 15,
}
MAX_SPEED = 90
NOT_DRIVABLE = {"footway", "path", "steps", "pedestrian", "cycleway",
                "bridleway", "corridor", "construction", "proposed", "platform"}


def haversine(a, b):
    """Distance in metres between two (lat, lon) points."""
    p1, p2 = math.radians(a[0]), math.radians(b[0])
    h = (math.sin((p2 - p1) / 2) ** 2 + math.cos(p1) * math.cos(p2)
         * math.sin(math.radians(b[1] - a[1]) / 2) ** 2)
    return 12742000 * math.asin(math.sqrt(h))


class Graph:
    """Adjacency list: adj[u] = [(v, metres, seconds, road_index), ...]."""

    def __init__(self, data, mode="drive"):
        self.mode = mode
        self.coords = data["nodes"]
        self.adj = [[] for _ in self.coords]
        for ri, road in enumerate(data["roads"]):
            kind = road["t"].replace("_link", "")
            if mode == "drive" and (kind in NOT_DRIVABLE or road.get("x")):
                continue
            if mode == "walk" and kind in ("motorway", "construction", "proposed"):
                continue
            if mode == "bike" and (kind in ("motorway", "steps", "construction",
                                            "proposed") or road.get("x")):
                continue
            speed = {"walk": 4.8, "bike": 14}.get(mode) or SPEED.get(kind, 25)
            oneway = 0 if mode == "walk" else road.get("o", 0)
            for u, v in zip(road["p"], road["p"][1:]):
                m = haversine(self.coords[u], self.coords[v])
                s = m / (speed / 3.6)
                if oneway >= 0:
                    self.adj[u].append((v, m, s, ri))
                if oneway <= 0:
                    self.adj[v].append((u, m, s, ri))
        self.top_speed = {"walk": 4.8, "bike": 14}.get(mode, MAX_SPEED) / 3.6

    def main_component(self):
        """Nodes of the largest connected road network (ignores one-way)."""
        uf = UnionFind(len(self.adj))
        linked = set()
        for u, edges in enumerate(self.adj):
            for v, *_ in edges:
                uf.union(u, v)
                linked.update((u, v))
        if not linked:
            return []
        groups = {}
        for u in sorted(linked):
            groups.setdefault(uf.find(u), []).append(u)
        return max(groups.values(), key=len)


def _rebuild(prev, start, goal):
    path = [goal]
    while path[-1] != start:
        path.append(prev[path[-1]])
    return path[::-1]


def shortest_path(graph, start, goal, algorithm="astar", weight="time"):
    """Return (path, cost, visited_count); path is None if unreachable.

    dijkstra / astar minimise `weight` ("time" or "distance");
    bfs / dfs ignore weights and are included for comparison.
    """
    idx = 2 if weight == "time" else 1
    prev, visited = {}, 0

    def path_cost(path):
        total = 0.0
        for u, v in zip(path, path[1:]):
            total += min(e[idx] for e in graph.adj[u] if e[0] == v)
        return total

    if algorithm in ("bfs", "dfs"):
        frontier, seen = deque([start]), {start}
        while frontier:
            u = frontier.popleft() if algorithm == "bfs" else frontier.pop()
            visited += 1
            if u == goal:
                path = _rebuild(prev, start, goal)
                return path, path_cost(path), visited
            for v, *_ in graph.adj[u]:
                if v not in seen:
                    seen.add(v)
                    prev[v] = u
                    frontier.append(v)
        return None, math.inf, visited

    def heuristic(u):
        if algorithm != "astar":
            return 0.0
        d = haversine(graph.coords[u], graph.coords[goal])
        return d / graph.top_speed if weight == "time" else d

    best, done, heap = {start: 0.0}, set(), MinHeap()
    heap.push(heuristic(start), start)
    while len(heap):
        _, u = heap.pop()
        if u in done:
            continue
        done.add(u)
        visited += 1
        if u == goal:
            return _rebuild(prev, start, goal), best[goal], visited
        for edge in graph.adj[u]:
            v, cost = edge[0], best[u] + edge[idx]
            if cost < best.get(v, math.inf):
                best[v], prev[v] = cost, u
                heap.push(cost + heuristic(v), v)
    return None, math.inf, visited


def optimise_stops(start, stops, end, dist):
    """Order intermediate stops: nearest neighbour, then 2-opt."""
    left, order = list(stops), [start]
    while left:
        nxt = min(left, key=lambda s: dist(order[-1], s))
        left.remove(nxt)
        order.append(nxt)
    order.append(end)
    length = lambda r: sum(dist(a, b) for a, b in zip(r, r[1:]))
    improved = True
    while improved:
        improved = False
        for i in range(1, len(order) - 2):
            for j in range(i + 1, len(order) - 1):
                new = order[:i] + order[i:j + 1][::-1] + order[j + 1:]
                if length(new) < length(order) - 1e-9:
                    order, improved = new, True
    return order
