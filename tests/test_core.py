import json
import random
import shutil
import subprocess
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from wahmap.algorithms import Graph, haversine, optimise_stops, shortest_path
from wahmap.demo import demo_data
from wahmap.osm import convert
from wahmap.search import PlaceIndex
from wahmap.structures import KDTree, MinHeap, Trie, UnionFind

SAMPLE = {"elements": [
    {"type": "way", "nodes": [1, 2], "tags": {"highway": "primary", "oneway": "yes", "name": "A"},
     "geometry": [{"lat": 1, "lon": 1}, {"lat": 1, "lon": 1.001}]},
    {"type": "way", "nodes": [2, 3], "tags": {"highway": "footway"},
     "geometry": [{"lat": 1, "lon": 1.001}, {"lat": 1.001, "lon": 1.001}]},
    {"type": "node", "lat": 1, "lon": 1, "tags": {"amenity": "bank", "name": "B <x>"}},
]}


def run_js(body, payload):
    html = (ROOT / "web" / "template.html").read_text(encoding="utf-8")
    core = html.split("/*CORE-START*/")[1].split("/*CORE-END*/")[0]
    script = core + "\nconst IN=JSON.parse(require('fs').readFileSync(0,'utf8'));\n" + body
    out = subprocess.run(["node", "-e", script], input=json.dumps(payload),
                         capture_output=True, text=True, check=True)
    return json.loads(out.stdout)


class Structures(unittest.TestCase):
    def test_heap_sorts(self):
        values = [random.random() for _ in range(500)]
        heap = MinHeap()
        for v in values:
            heap.push(v, None)
        self.assertEqual([heap.pop()[0] for _ in values], sorted(values))

    def test_trie(self):
        t = Trie()
        t.insert("Hospital", 1)
        t.insert("Hostel", 2)
        self.assertEqual(t.starts_with("hos"), {1, 2})
        self.assertEqual(t.starts_with("x"), set())

    def test_kdtree_matches_brute_force(self):
        rng = random.Random(1)
        pts = [(rng.random(), rng.random(), i) for i in range(400)]
        tree = KDTree(pts)
        for _ in range(100):
            q = (rng.random(), rng.random())
            brute = min(pts, key=lambda p: ((p[1] - q[1]) * tree.k) ** 2 + (p[0] - q[0]) ** 2)
            self.assertEqual(tree.nearest(*q)[0], brute[2])

    def test_union_find(self):
        uf = UnionFind(4)
        uf.union(0, 1)
        self.assertEqual(uf.find(0), uf.find(1))
        self.assertNotEqual(uf.find(0), uf.find(2))


class Routing(unittest.TestCase):
    def setUp(self):
        self.data = demo_data()

    def test_astar_equals_dijkstra(self):
        rng = random.Random(2)
        for mode in ("drive", "walk", "bike"):
            g = Graph(self.data, mode)
            nodes = g.main_component()
            for _ in range(60):
                a, b = rng.sample(nodes, 2)
                for weight in ("time", "distance"):
                    d = shortest_path(g, a, b, "dijkstra", weight)
                    s = shortest_path(g, a, b, "astar", weight)
                    if d[0] is not None:
                        self.assertAlmostEqual(d[1], s[1], places=6)
                        self.assertLessEqual(d[1], shortest_path(g, a, b, "bfs", weight)[1] + 1e-6)

    def test_oneway_and_footway(self):
        data = convert(SAMPLE)
        self.assertIsNotNone(shortest_path(Graph(data, "drive"), 0, 1)[0])
        self.assertIsNone(shortest_path(Graph(data, "drive"), 1, 0)[0])
        self.assertIsNone(shortest_path(Graph(data, "drive"), 1, 2)[0])
        self.assertIsNotNone(shortest_path(Graph(data, "walk"), 2, 0)[0])

    def test_optimise_stops(self):
        self.assertEqual(optimise_stops(0, [3, 1, 2], 4, lambda a, b: abs(a - b)), [0, 1, 2, 3, 4])

    def test_search(self):
        self.assertTrue(PlaceIndex(self.data["pois"]).search("demo hosp"))
        self.assertEqual(PlaceIndex(self.data["pois"]).search("zzz"), [])

    def test_haversine(self):
        self.assertAlmostEqual(haversine((0, 0), (1, 0)), 111195, delta=5)


@unittest.skipUnless(shutil.which("node"), "node not installed")
class BrowserMatchesPython(unittest.TestCase):
    def test_convert(self):
        js = run_js("console.log(JSON.stringify(convert(IN)))", SAMPLE)
        self.assertEqual(js, convert(SAMPLE))

    def test_routes(self):
        data, rng, cases = demo_data(), random.Random(3), []
        for _ in range(80):
            a, b = rng.sample(range(len(data["nodes"])), 2)
            cases.append([a, b, rng.choice(["drive", "walk", "bike"]),
                          rng.choice(["astar", "dijkstra", "bfs", "dfs"]),
                          rng.choice(["time", "distance"])])
        js = run_js("console.log(JSON.stringify(IN.cases.map(([a,b,m,al,w])=>"
                    "shortestPath(buildGraph(IN.data,m),a,b,al,w).path)))",
                    {"data": data, "cases": cases})
        for (a, b, mode, algo, weight), path in zip(cases, js):
            self.assertEqual(shortest_path(Graph(data, mode), a, b, algo, weight)[0], path)


if __name__ == "__main__":
    unittest.main()
