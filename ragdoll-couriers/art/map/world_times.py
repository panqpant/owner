"""Drive times between places on the world draft (art/map/world_draft.py), along its roads.

    python art/map/world_times.py

Speeds: today's base 55 studs/s x vehicle multipliers (Moped 0.85, average 1.1, fastest 1.35), driven at 80% of top
speed for corners and traffic. Trails don't count as roads.
"""

import heapq
import math
import os
import sys

sys.path.insert(0, os.path.dirname(__file__))
import world_draft as w  # noqa: E402

SPEEDS = {"moped": 47, "avg": 60, "fast": 74}
PLACES = {
    **w.HUBS,
    "Old Town": (3350, 3450), "Suburbs": (3700, 4900), "Business Park": (5150, 4100), "Countryside": (4300, 5650),
    "Beach": (4300, 7150), "Skyport": (7000, 6830), "Summit": (5600, 1150), "Canyon": (7150, 5100),
    "Gullhaven": (2700, 1400),
}
TRIPS = [
    ("Hubtown Hub", "Suburbs"), ("Hubtown Hub", "Business Park"), ("Hubtown Hub", "Countryside"),
    ("Hubtown Hub", "Harbour Hub"), ("Hubtown Hub", "Ridge Hub"), ("Ridge Hub", "Canyon"), ("Hubtown Hub", "Skyport"),
    ("Hubtown Hub", "Beach"), ("Harbour Hub", "Gullhaven"), ("Ridge Hub", "Summit"), ("Harbour Hub", "Ridge Hub"),
    ("Hubtown Hub", "Summit"), ("Gullhaven", "Skyport"),
]


def graph():
    w.snap_roads()
    edges = {}

    def add(a, b):
        d = math.dist(a, b) * w.UNIT
        edges.setdefault(a, []).append((b, d))
        edges.setdefault(b, []).append((a, d))

    for style, pts in w.ROADS.values():
        if style == "trail":
            continue
        closed = pts[-1] == "closed"
        line = w.catmull([p for p in pts if p != "closed"], closed=closed)
        if closed:
            line.append(line[0])
        for a, b in zip(line, line[1:]):
            add(a, b)
    add(*w.BRIDGES[0][1])
    nodes = list(edges)
    for i, a in enumerate(nodes):  # junctions: snapped ends sit within a few units of the road they meet
        for b in nodes[i + 1 :]:
            if 0 < math.dist(a, b) < 40:
                add(a, b)
    return edges


def road_distance(edges, a, b):
    s = min(edges, key=lambda n: math.dist(n, a))
    t = min(edges, key=lambda n: math.dist(n, b))
    best, queue = {s: 0.0}, [(0.0, s)]
    while queue:
        d, u = heapq.heappop(queue)
        if u == t:
            return d
        if d > best[u]:
            continue
        for v, c in edges[u]:
            if d + c < best.get(v, math.inf):
                best[v] = d + c
                heapq.heappush(queue, (d + c, v))
    raise SystemExit(f"no road from {a} to {b}")


def mmss(t):
    return f"{int(t // 60)}:{int(t % 60):02d}" if t >= 60 else f"{t:.0f} s"


if __name__ == "__main__":
    edges = graph()
    print(f"| Trip | Road (studs) | Moped | Average | Fast |\n|---|---|---|---|---|")
    for a, b in TRIPS:
        d = road_distance(edges, PLACES[a], PLACES[b])
        times = " | ".join(mmss(d / (v * 0.8)) for v in SPEEDS.values())
        print(f"| {a} to {b} | {d:,.0f} | {times} |")
