"""A small FICTIONAL town for testing and demos. It is not Wah Cantt."""


def demo_data(size=12, step=0.002):
    nodes = [[round(0.01 + r * step, 6), round(0.01 + c * step, 6)]
             for r in range(size) for c in range(size)]
    roads = []
    for r in range(size):
        road = {"t": "primary" if r == size // 2 else "residential",
                "n": f"Demo Street {r + 1}",
                "p": [r * size + c for c in range(size)]}
        if r == 3:
            road["o"] = 1
        roads.append(road)
    for c in range(size):
        rows = range(size)
        if c % 4 == 2:  # leave a gap so routes have to detour
            roads.append({"t": "residential", "n": f"Demo Avenue {c + 1}",
                          "p": [r * size + c for r in range(5)]})
            rows = range(6, size)
        roads.append({"t": "secondary" if c == 4 else "residential",
                      "n": f"Demo Avenue {c + 1}",
                      "p": [r * size + c for r in rows]})
    kinds = ["school", "hospital", "bank", "restaurant", "mosque",
             "pharmacy", "fuel", "park"]
    pois = []
    for i, kind in enumerate(kinds * 2):
        lat, lon = nodes[(i * 37 + 5) % len(nodes)]
        pois.append({"n": f"Demo {kind.title()} {i // 8 + 1}", "c": kind,
                     "g": "amenity", "la": lat, "lo": lon})
    park = [[0.0122, 0.0122], [0.0122, 0.0158], [0.0158, 0.0158],
            [0.0158, 0.0122], [0.0122, 0.0122]]
    return {"meta": {"name": "Demo Town (fictional)", "demo": True, "date": ""},
            "nodes": nodes, "roads": roads,
            "areas": [{"k": "green", "p": park}], "pois": pois}
