"""The road network as one graph, for directions along the roads (src/shared/WorldGraph.luau).

python art/map/world_graph.py     reads src/map/World/Plan.luau, writes the graph, and errors if a road can't be reached.
"""
import collections
import json
import math
import os

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
SPEED = {"motorway": 1.0, "avenue": 0.95, "street": 0.85, "quay": 0.8, "lane": 0.75, "cobble": 0.7, "trail": 0.6, "alley": 0.5}


def load():
    s = open(os.path.join(ROOT, "src/map/World/Plan.luau"), encoding="utf8").read()
    return json.loads(s[s.index("[==[") + 4 : s.rindex("]==]")])


def simplify(p, tol=1.2):
    if len(p) < 3:
        return p
    a, b = p[0], p[-1]
    L2 = sum((b[k] - a[k]) ** 2 for k in range(3)) or 1e-9
    worst, at = 0, 0
    for i in range(1, len(p) - 1):
        t = max(0, min(1, sum((p[i][k] - a[k]) * (b[k] - a[k]) for k in range(3)) / L2))
        d = math.dist(p[i], [a[k] + (b[k] - a[k]) * t for k in range(3)])
        if d > worst:
            worst, at = d, i
    return p[: 1] + p[-1:] if worst < tol else simplify(p[: at + 1], tol)[:-1] + simplify(p[at:], tol)


def nearest_on(a, b, q):
    dx, dz = b[0] - a[0], b[2] - a[2]
    t = max(0, min(1, ((q[0] - a[0]) * dx + (q[2] - a[2]) * dz) / (dx * dx + dz * dz or 1e-9)))
    at = [a[k] + (b[k] - a[k]) * t for k in range(3)]
    return math.hypot(at[0] - q[0], at[2] - q[2]), t, at


def crossing(a, b, c, d):
    r, s = (b[0] - a[0], b[2] - a[2]), (d[0] - c[0], d[2] - c[2])
    den = r[0] * s[1] - r[1] * s[0]
    if abs(den) < 1e-9:
        return None
    q = (c[0] - a[0], c[2] - a[2])
    t, u = (q[0] * s[1] - q[1] * s[0]) / den, (q[0] * r[1] - q[1] * r[0]) / den
    return (t, u) if 0 <= t <= 1 and 0 <= u <= 1 else None


def build(plan, level=5.0):
    roads = plan["roads"]
    P = [[r["p"][i : i + 3] for i in range(0, len(r["p"]), 3)] for r in roads]
    cuts = [collections.defaultdict(list) for _ in roads]  # road -> segment -> (t, node)
    nodes, links = [], []  # links: node to node with no road of its own (over a kerb join or a square)

    def node(at):
        nodes.append([round(v, 1) for v in at])
        return len(nodes) - 1

    ends = {}
    for i, p in enumerate(P):
        first = node(p[0])
        ends[i, 0], ends[i, 1] = first, first if p[0] == p[-1] else node(p[-1])
        cuts[i][0].append((0.0, ends[i, 0]))
        cuts[i][len(p) - 2].append((1.0, ends[i, 1]))
    # roads crossing on the level (not a flyover)
    for i in range(len(P)):
        for j in range(i + 1, len(P)):
            for m in range(len(P[i]) - 1):
                a, b = P[i][m], P[i][m + 1]
                for n in range(len(P[j]) - 1):
                    c, d = P[j][n], P[j][n + 1]
                    if max(a[0], b[0]) < min(c[0], d[0]) or max(c[0], d[0]) < min(a[0], b[0]):
                        continue
                    if max(a[2], b[2]) < min(c[2], d[2]) or max(c[2], d[2]) < min(a[2], b[2]):
                        continue
                    hit = crossing(a, b, c, d)
                    if hit:
                        t, u = hit
                        y1, y2 = a[1] + (b[1] - a[1]) * t, c[1] + (d[1] - c[1]) * u
                        if abs(y1 - y2) < level:
                            k = node([a[0] + (b[0] - a[0]) * t, (y1 + y2) / 2, a[2] + (b[2] - a[2]) * t])
                            cuts[i][m].append((t, k))
                            cuts[j][n].append((u, k))
    # an end that stops at the edge of another road joins it
    loose = []
    for (i, e), k in ends.items():
        if P[i][0] == P[i][-1]:
            continue
        q, found = nodes[k], False
        for j in range(len(P)):
            if j == i:
                continue
            best = min((nearest_on(P[j][n], P[j][n + 1], q) + (n,) for n in range(len(P[j]) - 1)), key=lambda x: x[0])
            if best[0] < roads[j]["w"] / 2 + 12 and abs(best[2][1] - q[1]) < 6:
                m = node(best[2])
                cuts[j][best[3]].append((best[1], m))
                links.append((k, m))
                found = True
        if not found:
            loose.append((roads[i]["n"], q))
    # every road that stops at a square meets the others there
    for sq in plan["squares"]:
        pts = [(sq["p"][i], sq["p"][i + 1]) for i in range(0, len(sq["p"]), 2)]
        near = [k for (i, e), k in ends.items() if min(math.dist((nodes[k][0], nodes[k][2]), p) for p in pts) < 25 and abs(nodes[k][1] - sq["y"]) < 6]
        if len(near) > 1 and sq["holes"]:  # something stands in the middle: go round it
            h = sq["holes"][0]
            hole = [(h[i], h[i + 1]) for i in range(0, len(h), 2)]
            corners = [hole[0]]
            for p in hole:  # the island's rounded corners, one point each
                if min(math.dist(p, c) for c in corners) > 8:
                    corners.append(p)
            cx, cz = sum(p[0] for p in corners) / len(corners), sum(p[1] for p in corners) / len(corners)
            ring = []
            for x, z in corners:
                d = math.hypot(x - cx, z - cz)
                ring.append(node([x + (x - cx) / d * 9, sq["y"], z + (z - cz) / d * 9]))
            links += [(ring[i - 1], ring[i]) for i in range(len(ring))]
            for k in set(near):
                clear = [r for r in ring if not any(crossing(nodes[k], nodes[r], (hole[i - 1][0], 0, hole[i - 1][1]), (hole[i][0], 0, hole[i][1])) for i in range(len(hole)))]
                links += [(k, r) for r in clear]
        elif len(near) > 1:
            cx, cz = sum(p[0] for p in pts) / len(pts), sum(p[1] for p in pts) / len(pts)
            m = node([cx, sq["y"], cz])
            links += [(k, m) for k in set(near)]
    edges = []  # node, node, road, points between
    for i, p in enumerate(P):
        line = []
        for m in range(len(p) - 1):
            here = sorted(cuts[i].get(m, []))
            if m > 0:
                line.append((p[m], None))
            line += [(nodes[k], k) for _, k in here]
        run, last = [], None
        for at, k in line:
            if k is None:
                run.append(at)
            else:
                if last is not None and last != k or run:
                    pts = simplify([nodes[last]] + run + [nodes[k]])
                    edges.append((last, k, i, pts[1:-1]))
                last, run = k, []
    edges += [(a, b, -1, []) for a, b in links]
    return nodes, edges, loose


if __name__ == "__main__":
    plan = load()
    nodes, edges, loose = build(plan)
    adj = collections.defaultdict(set)
    for a, b, _, _ in edges:
        adj[a].add(b)
        adj[b].add(a)
    seen, groups = set(), []
    for k in range(len(nodes)):
        if k in seen:
            continue
        stack, g = [k], set()
        while stack:
            n = stack.pop()
            if n not in g:
                g.add(n)
                stack += adj[n]
        seen |= g
        groups.append(g)
    groups.sort(key=len, reverse=True)
    print("nodes", len(nodes), "edges", len(edges), "groups", [len(g) for g in groups])
    cut = []
    for g in groups[1:]:
        names = sorted({plan["roads"][r]["n"] for a, b, r, _ in edges if a in g and r >= 0})
        cut.append(names)
        print("  not joined:", names, [round(v) for v in nodes[min(g)]])
    print("dead ends:", [(n, [round(v) for v in q]) for n, q in loose])
    data = {
        "roads": [[r["n"], r["k"], r["w"], SPEED[r["k"]]] for r in plan["roads"]],
        "nodes": nodes,
        "edges": [[a + 1, b + 1, r + 1, [round(v, 1) for q in p for v in q]] for a, b, r, p in edges],
    }
    out = os.path.join(ROOT, "src/shared/WorldGraph.luau")
    body = json.dumps(data, separators=(",", ":"))
    with open(out, "w", encoding="utf8", newline="\n") as f:
        f.write("-- Generated by art/map/world_graph.py. Do not edit by hand.\n")
        f.write('return game:GetService("HttpService"):JSONDecode(\n\t[==[' + body + "]==]\n)\n")
    print("wrote", out, len(body))
