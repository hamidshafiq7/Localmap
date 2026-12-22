#!/usr/bin/env python3
"""Command line access to the map.

  python cli.py search hospital
  python cli.py route "33.77,72.75" "33.75,72.73" --mode walk
  python cli.py nearest "33.77,72.75" -k 5
  python cli.py --demo search school
"""
import argparse
import json
from pathlib import Path

from wahmap.algorithms import Graph, haversine, shortest_path
from wahmap.demo import demo_data
from wahmap.search import PlaceIndex
from wahmap.structures import KDTree

DATA = Path(__file__).parent / "data" / "wah_cantt.json"


def main():
    ap = argparse.ArgumentParser(description="Wah Cantt offline maps")
    ap.add_argument("--demo", action="store_true", help="use fictional data")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("search").add_argument("text")
    near = sub.add_parser("nearest")
    near.add_argument("point")
    near.add_argument("-k", type=int, default=5)
    route = sub.add_parser("route")
    route.add_argument("start")
    route.add_argument("end")
    route.add_argument("--mode", choices=["drive", "walk", "bike"], default="drive")
    route.add_argument("--algorithm", choices=["astar", "dijkstra", "bfs", "dfs"],
                       default="astar")
    route.add_argument("--weight", choices=["time", "distance"], default="time")
    args = ap.parse_args()

    if args.demo:
        data = demo_data()
    elif DATA.exists():
        data = json.loads(DATA.read_text(encoding="utf-8"))
    else:
        ap.error("no map data yet: run `python build.py --fetch` (or use --demo)")

    point = lambda s: tuple(float(x) for x in s.split(","))
    if args.cmd == "search":
        for p in PlaceIndex(data["pois"]).search(args.text):
            print(f"{p['n']:40} {p['c']:20} {p['la']},{p['lo']}")
    elif args.cmd == "nearest":
        here = point(args.point)
        tree = KDTree((p["la"], p["lo"], p) for p in data["pois"])
        for p in tree.nearest(*here, k=args.k):
            print(f"{haversine(here, (p['la'], p['lo'])):7.0f} m  {p['n']} ({p['c']})")
    else:
        graph = Graph(data, args.mode)
        nodes = graph.main_component()
        if not nodes:
            ap.error("no roads for this mode")
        tree = KDTree((*data["nodes"][i], i) for i in nodes)
        a = tree.nearest(*point(args.start))[0]
        b = tree.nearest(*point(args.end))[0]
        path, _, seen = shortest_path(graph, a, b, args.algorithm, args.weight)
        if path is None:
            print("No route found.")
            return
        metres = secs = 0
        for u, v in zip(path, path[1:]):
            edge = min((e for e in graph.adj[u] if e[0] == v), key=lambda e: e[2])
            metres += edge[1]
            secs += edge[2]
        print(f"{metres / 1000:.2f} km, about {secs / 60:.0f} min, "
              f"{seen} nodes explored ({args.algorithm})")


if __name__ == "__main__":
    main()
