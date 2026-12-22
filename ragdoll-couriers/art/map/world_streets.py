"""Street life for the 6,000-stud world, district by district: street furniture, traffic loops and pedestrian walks,
all on the same road geometry as art/map/world_roads.py (so lamps stand on the pavement and cars drive in lane).

Run:  python art/map/world_streets.py downtown [more sheets...]
Writes src/shared/WorldStreets.luau (world-local studs, Roblox frame): WorldBuilder places the props from the city kit
(ServerStorage.CityAssets), Traffic.client drives the loops and Pedestrians.client walks the walks.

- props: lamps and trees along every town road, benches, bins, hydrants and bus stops on the pavement, traffic
  lights at junction mouths. Never on another road, in a building or over water.
- loops: closed routes in the right-hand lane, built on the junction graph: mostly straight on, sometimes a turn,
  until the route repeats; corners are smoothed through the junction.
- walks: the pavement on each side of each town road, cut wherever another road crosses it.
"""

import json
import math
import os
import random
import sys
import types

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.modules.setdefault("lib", types.ModuleType("lib"))  # world_roads' geometry helpers don't need Blender
from shapely.geometry import Point, Polygon  # noqa: E402

import world_roads  # noqa: E402
from world_roads import Index, Road, load_plan, load_terrain, runs  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
OUT = os.path.join(ROOT, "src", "shared", "WorldStreets.luau")
LAYOUT = os.path.join(ROOT, "src", "map", "Layout.luau")
DRIVE = {"motorway", "avenue", "street", "quay", "lane", "cobble"}
PAVED = {"avenue", "street", "lane", "cobble"}  # town roads with kerbed pavements
KINDS = [("Traffic_Car", 0.62, 22), ("Traffic_Taxi", 0.2, 23), ("Traffic_Van", 0.12, 20), ("Traffic_Bus", 0.06, 17)]
SPACING = 1100  # studs of loop per vehicle; loops share streets (500 was still far too many for the owner)
PAVE = 0.4  # pavement top above the road


def yaw_facing(dx, dz):
    """Roblox yaw (degrees about Y) that turns a kit asset's front (-Z) to face (dx, dz)."""
    return round(math.degrees(math.atan2(-dx, -dz)) % 360, 1)


def in_quad(x, z, c, pad):
    """Point inside a building footprint (4 corners) grown by pad."""
    cx, cz = sum(c[0::2]) / 4, sum(c[1::2]) / 4
    for k in range(4):
        ax, az, bx, bz = c[k * 2], c[k * 2 + 1], c[(k * 2 + 2) % 8], c[(k * 2 + 3) % 8]
        ex, ez = bx - ax, bz - az
        ln = math.hypot(ex, ez) or 1
        nx, nz = -ez / ln, ex / ln
        if (cx - ax) * nx + (cz - az) * nz < 0:
            nx, nz = -nx, -nz  # normal pointing inwards
        if (x - ax) * nx + (z - az) * nz < -pad:
            return False
    return True


class Spots:
    """Everything a prop must keep off: roads (other than its own), buildings, water, other props."""

    def __init__(self, roads, index, buildings, ground):
        self.roads, self.index, self.ground = roads, index, ground
        self.blds = {}
        for b in buildings:
            for i in range(int(min(b["c"][0::2]) // 40) - 1, int(max(b["c"][0::2]) // 40) + 2):
                for j in range(int(min(b["c"][1::2]) // 40) - 1, int(max(b["c"][1::2]) // 40) + 2):
                    self.blds.setdefault((i, j), []).append(b)
        self.taken = {}

    def free(self, x, z, road, clearance, pad=1.0, y=None):
        if self.index.covering(x, z, road, pad):
            return False
        if y is not None and UNDER_JUNCTION[0](x, z, y, pad):  # the curved corners where kerbs meet are asphalt too
            return False
        if any(in_quad(x, z, b["c"], clearance) for b in self.blds.get((int(x // 40), int(z // 40)), ())):
            return False
        if self.ground(x, z)[1] in (6, 7):
            return False
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                for px, pz, r in self.taken.get((int(x // 20) + i, int(z // 20) + j), ()):
                    if math.hypot(px - x, pz - z) < r + clearance:
                        return False
        return True

    def take(self, x, z, r):
        self.taken.setdefault((int(x // 20), int(z // 20)), []).append((x, z, r))


UNDER_JUNCTION = [lambda x, z, y, pad=0.0: False]  # world_roads.junctions' test, set by main()
CUTS = {}  # road idx: samples inside a junction's surface (world_roads.junctions), filled by main()


def mouths(road, index):
    """Samples just outside each junction on this road: (k, +1 heading into the junction / -1 away). Outside the
    whole junction surface, curved corners included: past only the crossing roads, a light stood on the asphalt."""
    n = len(road.pts)
    cut = CUTS.get(road.idx, ())
    clear = [k not in cut and not index.covering(road.pts[k][0], road.pts[k][2], road, 1.0) for k in range(n)]
    out = []
    for k in range(1, n):
        if clear[k] != clear[k - 1]:
            if clear[k] and k + 1 < n:
                out.append((k + 1, -1))  # leaving a junction going forwards: approach is from the far side
            elif not clear[k] and k - 2 >= 0:
                out.append((k - 2, 1))
    return out, clear


def props_for(road, index, spots, rng, out):
    n = len(road.pts)
    every = 4 if road.kind == "avenue" else 5  # samples are 4 studs: a lamp every 64-80 studs per side
    for side in (1, -1):
        for k in range(2 + (every // 2 if side < 0 else 0), n - 2, every * 3):
            (x, y, z), (lx, lz) = road.frame(k)
            # lamp at the kerb, facing the road
            d = side * (road.hw + 1.1)
            px, pz = x + lx * d, z + lz * d
            if spots.free(px, pz, road, 1.0, y=y):
                out.append({"a": "Street_Lamp", "p": [round(px, 2), round(y + PAVE, 2), round(pz, 2)], "r": yaw_facing(-lx * side, -lz * side)})
                spots.take(px, pz, 1.0)
            # tree half way between lamps (avenues and streets)
            k2 = k + every * 3 // 2
            if k2 < n - 2 and road.kind in ("avenue", "street"):
                (x2, y2, z2), (lx2, lz2) = road.frame(k2)
                d = side * (road.hw + 2.6)
                tx, tz = x2 + lx2 * d, z2 + lz2 * d
                if spots.free(tx, tz, road, 3.0, pad=2.5, y=y2):
                    out.append({"a": "Street_Tree", "p": [round(tx, 2), round(y2 + PAVE, 2), round(tz, 2)], "r": rng.choice((0, 90, 180, 270))})
                    spots.take(tx, tz, 3.0)
        # odds and ends on the back of the pavement
        for k in range(5, n - 5, 9):
            pick = rng.random()
            asset = (
                "Street_BusStop" if road.kind == "avenue" and pick < 0.16 else
                "Street_Bench" if pick < 0.3 else
                "Street_Bin" if pick < 0.45 else
                "Street_Hydrant" if pick < 0.55 else
                "Street_Postbox" if pick < 0.6 else
                "Street_FlowerBed" if pick < 0.72 else None
            )
            if not asset:
                continue
            (x, y, z), (lx, lz) = road.frame(k)
            back = {"Street_BusStop": 3.4, "Street_Hydrant": 1.2}.get(asset, 3.9)
            d = side * (road.hw + back)
            px, pz = x + lx * d, z + lz * d
            r = 5.5 if asset == "Street_BusStop" else 2.0
            if spots.free(px, pz, road, r, pad=r, y=y):
                out.append({"a": asset, "p": [round(px, 2), round(y + PAVE, 2), round(pz, 2)], "r": yaw_facing(-lx * side, -lz * side)})
                spots.take(px, pz, r)
    # traffic lights: at each mouth, on the right of traffic arriving at the junction, facing it
    ms, _ = mouths(road, index)
    for k, way in ms:
        (x, y, z), (lx, lz) = road.frame(k)
        # forward along the road is (lz, -lx) rotated: left normal (lx, lz) means forward = (lz, -lx)
        fx, fz = lz, -lx
        # traffic arriving heading `way` keeps right: right of heading (hx, hz) is (-hz, hx)
        hx, hz = fx * way, fz * way
        rx, rz = -hz, hx
        d = road.hw + 0.9
        px, pz = x + rx * d, z + rz * d
        if spots.free(px, pz, road, 1.0, pad=0.5):
            out.append({"a": "Street_TrafficLight", "p": [round(px, 2), round(y + PAVE, 2), round(pz, 2)], "r": yaw_facing(-hx, -hz)})
            spots.take(px, pz, 1.0)


def walks_for(road, index, spots, ground, out):
    if road.kind not in PAVED:
        return
    n = len(road.pts)
    for side in (1, -1):
        d = side * (road.hw + 2.5)

        def ok(k):
            (x, y, z), (lx, lz) = road.frame(k)
            px, pz = x + lx * d, z + lz * d
            return not index.covering(px, pz, road, 0.5) and not UNDER_JUNCTION[0](px, pz, y, 1.0) and ground(px, pz)[1] not in (6, 7)

        for run in runs(range(n), ok):
            if len(run) < 8:
                continue
            pts = road.off(run[::2] + ([run[-1]] if len(run) % 2 == 0 else []), d, PAVE)
            out.append({"d": "Downtown", "p": [[round(p[0], 2), round(p[1], 2), round(p[2], 2)] for p in pts]})


# ---------------------------------------------------------------------------- traffic graph


def junctions(roads):
    """Where two drivable roads meet: centreline crossings and T ends. Returns [(road, s, x, y, z, node)]."""
    hits = []
    for a in roads:
        for b in roads:
            if b.idx <= a.idx:
                continue
            for i in range(len(a.pts) - 1):
                p, q = a.pts[i], a.pts[i + 1]
                for j in range(len(b.pts) - 1):
                    r, s = b.pts[j], b.pts[j + 1]
                    if max(p[0], q[0]) < min(r[0], s[0]) - 1 or min(p[0], q[0]) > max(r[0], s[0]) + 1:
                        continue
                    if max(p[2], q[2]) < min(r[2], s[2]) - 1 or min(p[2], q[2]) > max(r[2], s[2]) + 1:
                        continue
                    d1x, d1z, d2x, d2z = q[0] - p[0], q[2] - p[2], s[0] - r[0], s[2] - r[2]
                    den = d1x * d2z - d1z * d2x
                    if abs(den) < 1e-9:
                        continue
                    t = ((r[0] - p[0]) * d2z - (r[2] - p[2]) * d2x) / den
                    u = ((r[0] - p[0]) * d1z - (r[2] - p[2]) * d1x) / den
                    if 0 <= t <= 1 and 0 <= u <= 1 and abs((p[1] + (q[1] - p[1]) * t) - (r[1] + (s[1] - r[1]) * u)) < 3:
                        x, z = p[0] + d1x * t, p[2] + d1z * t
                        hits.append((a, a.cum[i] + a.seg[i] * t, b, b.cum[j] + b.seg[j] * u, x, (p[1] + q[1]) / 2, z))
    # T ends: an end of one road inside another's surface
    for a in roads:
        for end, s_a in ((a.pts[0], 0.0), (a.pts[-1], a.cum[-1])):
            for b in roads:
                if b is a:
                    continue
                best = None
                for j, (bx, by, bz) in enumerate(b.pts):
                    d = math.hypot(bx - end[0], bz - end[2])
                    if d < b.hw + 6 and abs(by - end[1]) < 3 and (best is None or d < best[0]):
                        best = (d, j)
                if best and not any(h for h in hits if {h[0], h[2]} == {a, b} and math.hypot(h[4] - end[0], h[6] - end[2]) < 30):
                    j = best[1]
                    hits.append((a, s_a, b, b.cum[j], b.pts[j][0], b.pts[j][1], b.pts[j][2]))
    return hits


def build_graph(roads):
    for r in roads:
        r.seg = [math.dist((p[0], p[2]), (q[0], q[2])) for p, q in zip(r.pts, r.pts[1:])]
        r.cum = [0.0]
        for s in r.seg:
            r.cum.append(r.cum[-1] + s)
    hits = junctions(roads)
    nodes = []  # [x, y, z]

    def node_at(x, y, z):
        for i, nd in enumerate(nodes):
            if math.hypot(nd[0] - x, nd[2] - z) < 14:
                return i
        nodes.append([x, y, z])
        return len(nodes) - 1

    stops = {r.idx: [] for r in roads}  # road -> [(s, node)]
    for a, sa, b, sb, x, y, z in hits:
        nd = node_at(x, y, z)
        stops[a.idx].append((sa, nd))
        stops[b.idx].append((sb, nd))
    edges = []  # (road, s0, s1, n0, n1)
    for r in roads:
        st = sorted(set(stops[r.idx]))
        if not st:
            continue
        if st[0][0] > 20:  # dead end before the first junction
            st.insert(0, (0.0, node_at(*r.pts[0])))
        if r.cum[-1] - st[-1][0] > 20:
            st.append((r.cum[-1], node_at(*r.pts[-1])))
        for (s0, n0), (s1, n1) in zip(st, st[1:]):
            if n0 != n1 and s1 - s0 > 12:
                edges.append((r, s0, s1, n0, n1))
    return nodes, edges


def point_at(road, s):
    s = max(0.0, min(road.cum[-1], s))
    for i in range(len(road.seg)):
        if s <= road.cum[i + 1] or i == len(road.seg) - 1:
            t = (s - road.cum[i]) / (road.seg[i] or 1)
            p, q = road.pts[i], road.pts[i + 1]
            return tuple(p[c] + (q[c] - p[c]) * t for c in range(3)), (q[0] - p[0], q[2] - p[2])


def lane(road, s0, s1, forward, trim0, trim1):
    """Right-hand lane points along an edge, trimmed away from the junctions at each end."""
    off = road.hw / 2 if road.kind != "motorway" else road.hw * 0.62
    room = (s1 - s0) - 6  # a short edge: shrink the trims so the lane never runs backwards
    if trim0 + trim1 > room:
        trim0, trim1 = trim0 * room / (trim0 + trim1), trim1 * room / (trim0 + trim1)
    a, b = (s0 + trim0, s1 - trim1) if forward else (s1 - trim0, s0 + trim1)
    n = max(2, int(abs(b - a) // 12) + 1)
    pts = []
    for i in range(n):
        s = a + (b - a) * i / (n - 1)
        (x, y, z), (dx, dz) = point_at(road, s)
        ln = math.hypot(dx, dz) or 1
        hx, hz = (dx / ln, dz / ln) if forward else (-dx / ln, -dz / ln)
        rx, rz = -hz, hx  # right of heading in (x, z) with z south: right = (-hz, hx)
        pts.append((x + rx * off, y, z + rz * off))
    return pts


def loops(roads, rng, n_loops=60):
    nodes, edges = build_graph(roads)
    at_node = {}
    for e, (r, s0, s1, n0, n1) in enumerate(edges):
        at_node.setdefault(n0, []).append((e, True))
        at_node.setdefault(n1, []).append((e, False))

    def heading(e, forward, at_end):
        r, s0, s1, _, _ = edges[e]
        s = (s1 - 8 if at_end else s0 + 8) if forward else (s0 + 8 if at_end else s1 - 8)
        _, (dx, dz) = point_at(r, s)
        ln = math.hypot(dx, dz) or 1
        return (dx / ln, dz / ln) if forward else (-dx / ln, -dz / ln)

    def choose(e, forward, step, pattern):
        node = edges[e][4] if forward else edges[e][3]
        hx, hz = heading(e, forward, True)
        options = []
        for e2, fwd2 in at_node.get(node, []):
            if e2 == e:
                continue
            ox, oz = heading(e2, fwd2, False)
            cross = hx * oz - hz * ox  # > 0: turning right (z points south)
            dot = hx * ox + hz * oz
            how = "straight" if dot > 0.7 else ("right" if cross > 0 else "left")
            options.append((how, e2, fwd2))
        if not options:
            return e, not forward  # dead end: turn round
        want = pattern[step % len(pattern)]
        for how in (want, "straight", "right", "left"):
            for o in options:
                if o[0] == how:
                    return o[1], o[2]
        return options[0][1], options[0][2]

    found, seen_sets = [], set()
    patterns = [["straight", "straight", "right"], ["straight", "left", "straight", "right"], ["right", "straight"],
                ["straight", "straight", "left", "straight", "right", "right"], ["left", "straight", "straight"]]
    for _ in range(n_loops):
        e, fwd = rng.randrange(len(edges)), rng.random() < 0.5
        pattern = rng.choice(patterns)
        seen, steps, k = {}, [], 0
        while (e, fwd, k % len(pattern)) not in seen and len(steps) < 400:
            seen[(e, fwd, k % len(pattern))] = len(steps)
            steps.append((e, fwd))
            e, fwd = choose(e, fwd, k, pattern)
            k += 1
        if len(steps) >= 400:
            continue
        cyc = steps[seen[(e, fwd, k % len(pattern))]:]
        key = frozenset(cyc)
        if len(cyc) < 3 or key in seen_sets:
            continue
        seen_sets.add(key)
        pts = []
        for i, (e1, f1) in enumerate(cyc):
            r = edges[e1][0]
            trim = 10 + 0.5 * r.hw
            seg = lane(r, edges[e1][1], edges[e1][2], f1, trim, trim)
            if pts:  # smooth corner from the previous lane end through the junction
                p0, p1 = pts[-1], seg[0]
                prev = pts[-2] if len(pts) > 1 else p0
                hx, hz = p0[0] - prev[0], p0[2] - prev[2]
                ln = math.hypot(hx, hz) or 1
                reach = math.dist((p0[0], p0[2]), (p1[0], p1[2])) * 0.5
                c = (p0[0] + hx / ln * reach, (p0[1] + p1[1]) / 2, p0[2] + hz / ln * reach)
                for t in (0.25, 0.5, 0.75):
                    pts.append(tuple((1 - t) ** 2 * p0[q] + 2 * (1 - t) * t * c[q] + t * t * p1[q] for q in range(3)))
            pts.extend(seg)
        length = sum(math.dist(p, q) for p, q in zip(pts, pts[1:] + pts[:1]))
        if length < 400:
            continue
        found.append((pts, length))
    return found, len(nodes), len(edges)


def runs_of(cells):
    """Sorted cell indices as [start, count] runs."""
    out = []
    for c in sorted(set(cells)):
        if out and out[-1][0] + out[-1][1] == c:
            out[-1][1] += 1
        else:
            out.append([c, 1])
    return out


def _pairs(flat):
    return list(zip(flat[0::2], flat[1::2]))


def pave_and_parks(plan, mine, roads, index, spots, ground, rng, props):
    """Plan cells (terrain index j * n + i + 1) to pave: near buildings and roads. The district's other grass is park:
    trees, bushes and the odd bench and flower bed on it."""
    n, cell = plan["n"], plan["cell"]
    near = {}
    for r in mine:
        for x, _, z in r.pts[::4]:
            for i in range(int(x // cell) - 9, int(x // cell) + 10):
                for j in range(int(z // cell) - 9, int(z // cell) + 10):
                    near[(i, j)] = True
    paved, park = [], []
    for (i, j) in near:
        x, z = i * cell, j * cell
        if not (0 <= i < n and 0 <= j < n) or ground(x, z)[1] not in (0, 1, 8, 9):
            continue
        by_road = bool(index.covering(x, z, None, 12))
        by_building = any(in_quad(x, z, b["c"], 10) for b in spots.blds.get((int(x // 40), int(z // 40)), ()))
        if by_road or by_building:
            paved.append(j * n + i + 1)
        else:
            park.append((x, z))
    rng.shuffle(park)
    for x, z in park:
        if rng.random() > 0.35:
            continue
        x, z = x + rng.uniform(-3, 3), z + rng.uniform(-3, 3)
        g, _ = ground(x, z)
        pick = rng.random()
        asset, r = ("Street_Tree", 4.5) if pick < 0.6 else ("Street_Bush", 3.0) if pick < 0.85 else ("Street_Bench", 3.0) if pick < 0.93 else ("Street_FlowerBed", 3.5)
        if spots.free(x, z, None, r + 2, pad=r, y=g):
            props.append({"a": asset, "p": [round(x, 2), round(g, 2), round(z, 2)], "r": rng.choice((0, 90, 180, 270))})
            spots.take(x, z, r)
    return paved


def main():
    sheets = [a for a in sys.argv[1:]] or ["downtown"]
    plan = load_plan()
    ground = load_terrain(plan)
    roads = [Road(i, r) for i, r in enumerate(plan["roads"])]
    index = Index(roads)
    found = world_roads.junctions(roads, index, plan["squares"])
    CUTS.update(found[0])
    under_junction = found[4]
    squares = [(Polygon(_pairs(s["p"]), [_pairs(h) for h in s["holes"]]), s["y"]) for s in plan["squares"]]

    def on_asphalt(x, z, y, pad=0.0):
        # under_junction goes by a junction's average height, which misses the ends of a sloping one: squares also go by their own
        return under_junction(x, z, y, pad) or any(abs(y - sy) < 8 and poly.distance(Point(x, z)) <= pad for poly, sy in squares)

    UNDER_JUNCTION[0] = on_asphalt
    spots = Spots(roads, index, plan["buildings"], ground)
    rng = random.Random("streets")
    props, walks, car_loops, paved = [], [], [], []
    for sheet in sheets:
        mine = [r for r in roads if r.name.startswith(sheet + ":")]
        for r in mine:
            if r.kind in PAVED or r.kind == "quay":
                props_for(r, index, spots, rng, props)
                walks_for(r, index, spots, ground, walks)
        # traffic: the district's roads plus any drivable road that touches them (the ring, the way out)
        box = [min(p[0] for r in mine for p in r.pts) - 80, max(p[0] for r in mine for p in r.pts) + 80,
               min(p[2] for r in mine for p in r.pts) - 80, max(p[2] for r in mine for p in r.pts) + 80]
        drive = [r for r in roads if r.kind in DRIVE and (r in mine or any(box[0] < p[0] < box[1] and box[2] < p[2] < box[3] for p in r.pts))]
        clipped = []
        for r in drive:  # only the part of an outside road that lies in the district's box
            if r in mine:
                clipped.append(r)
                continue
            keep = [k for k, p in enumerate(r.pts) if box[0] < p[0] < box[1] and box[2] < p[2] < box[3]]
            if len(keep) > 3:
                c = Road(r.idx, {"n": r.name, "k": r.kind, "w": r.w, "p": [v for k in range(keep[0], keep[-1] + 1) for v in r.pts[k]]})
                clipped.append(c)
        found, n_nodes, n_edges = loops(clipped, rng)
        paved += pave_and_parks(plan, mine, roads, index, spots, ground, rng, props)
        for pts, length in found:
            cars = []
            for i in range(max(1, int(length // SPACING))):
                pick, acc = rng.random(), 0
                for asset, share, speed in KINDS:
                    acc += share
                    if pick <= acc:
                        break
                cars.append({"a": asset, "o": round(i * length / max(1, int(length // SPACING)), 1), "v": speed})
            car_loops.append({"p": [[round(p[0], 2), round(p[1] + 0.1, 2), round(p[2], 2)] for p in pts], "cars": cars})
        print(f"{sheet}: {len(mine)} roads, graph {n_nodes} junctions / {n_edges} edges, {len(found)} loops")
    # kit asset centres (bounding-box centre from the asset's origin, Roblox frame), from the old city's Layout
    with open(LAYOUT, encoding="utf-8") as f:
        text = f.read()
    assets = json.loads(text[text.index("[==[") + 4 : text.index("]==]")])["assets"]
    used = sorted({p["a"] for p in props})
    centres = {a: assets[a]["centre"] for a in used}
    from collections import Counter
    print("props:", dict(Counter(p["a"] for p in props)), "walks:", len(walks), "loops:", len(car_loops), "cars:", sum(len(l["cars"]) for l in car_loops))
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("-- Generated by art/map/world_streets.py. Do not edit by hand.\n")
        f.write("-- Street life in world-local studs (Roblox frame): props (kit asset, position, yaw), traffic loops, walks.\n")
        f.write("local H = game:GetService(\"HttpService\")\nreturn {\n")
        for name, data in (("centres", centres), ("props", props), ("loops", car_loops), ("walks", walks), ("paved", runs_of(paved))):
            f.write(f"\t{name} = H:JSONDecode([==[{json.dumps(data, separators=(',', ':'))}]==]),\n")
        f.write("}\n")


def extras():
    """`python art/map/world_streets.py extras`: fills the bare stretches of the town streets that props_for left, and lines the
    avenues with parked cars. Works on the written file and marks what it adds (x: 1), so it can be re-run; the traffic loops
    and walks stay as they are. Run it after main() and after world_secrets.py (it keeps clear of road events and ramps)."""
    import re

    plan = load_plan()
    ground = load_terrain(plan)
    roads = [Road(i, r) for i, r in enumerate(plan["roads"])]
    index = Index(roads)
    found = world_roads.junctions(roads, index, plan["squares"])
    CUTS.update(found[0])
    UNDER_JUNCTION[0] = found[4]
    spots = Spots(roads, index, plan["buildings"], ground)
    text = open(OUT, encoding="utf-8").read()
    get = lambda src, key: json.loads(re.search(key + r" = H:JSONDecode\(\s*\[==\[(.*?)\]==\]\s*\)", src, re.S).group(1))
    props = [p for p in get(text, "props") if "x" not in p]
    for p in props:
        spots.take(p["p"][0], p["p"][2], 3.0 if p["a"] == "Street_Tree" else 1.5)
    secrets = open(os.path.join(ROOT, "src", "shared", "WorldSecrets.luau"), encoding="utf-8").read()
    keep = [(e[0], e[2]) for key in ("events", "ramps") for e in get(secrets, key)] + [(t[k][0], t[k][2]) for t in get(secrets, "trials") for k in "ab"]
    doors = [(b["door"][0], b["door"][2]) for b in plan["buildings"] if b.get("door")]
    rng, new = random.Random("street life"), []

    def add(a, x, y, z, r):
        new.append({"a": a, "p": [round(x, 2), round(y, 2), round(z, 2)], "r": r, "x": 1})

    for road in roads:
        if ":" not in road.name or road.kind not in PAVED:
            continue
        n = len(road.pts)
        ms = [k for k, _ in mouths(road, index)[0]]
        for side in (1, -1):
            k = 4
            while k < n - 4:
                (x, y, z), (lx, lz) = road.frame(k)
                pick = rng.random()
                a, back, r = (
                    ("Street_Tree", 2.6, 3.0) if pick < 0.34 and road.kind != "cobble" else
                    ("Street_FlowerBed", 3.9, 2.6) if pick < 0.56 else
                    ("Street_Bench", 3.9, 2.6) if pick < 0.72 else
                    ("Street_Bush", 3.9, 1.8) if pick < 0.84 else
                    ("Street_BikeRack", 3.6, 3.6) if pick < 0.91 else
                    ("Street_PhoneBox", 3.6, 1.8) if pick < 0.95 else ("Street_Bin", 3.9, 1.4))
                d = side * (road.hw + back)
                px, pz = x + lx * d, z + lz * d
                if spots.free(px, pz, road, r, pad=r, y=y):
                    add(a, px, y + PAVE, pz, yaw_facing(-lx * side, -lz * side))
                    spots.take(px, pz, r)
                k += rng.choice((3, 4, 5))
            if road.hw < 20:  # parked cars only where they leave the traffic lane clear
                continue
            k = 6
            while k < n - 6:
                (x, y, z), (lx, lz) = road.frame(k)
                d = side * (road.hw - 3.7)
                px, pz = x + lx * d, z + lz * d
                ok = min((abs(k - m) for m in ms), default=99) > 5 and not UNDER_JUNCTION[0](px, pz, y, 7) and not index.covering(px, pz, road, 7)
                ok = ok and not any(math.dist((px, pz), q) < 15 for q in doors) and not any(math.dist((px, pz), q) < 110 for q in keep)
                if ok and rng.random() < 0.8:
                    s = -side  # keep right: forward along the road on its right (-l) side
                    add(rng.choices(("Traffic_Car", "Traffic_Taxi", "Traffic_Van"), (8, 1.2, 1.5))[0], px, y + 0.1, pz, yaw_facing(lz * s, -lx * s))
                    k += 5
                else:
                    k += rng.choice((3, 5, 9))
    with open(LAYOUT, encoding="utf-8") as f:
        t = f.read()
    assets = json.loads(t[t.index("[==[") + 4 : t.index("]==]")])["assets"]
    centres = {a: assets[a]["centre"] for a in sorted({p["a"] for p in props + new})}
    for key, data in (("centres", centres), ("props", props + new)):
        blob = json.dumps(data, separators=(",", ":"))
        text = re.sub(key + r" = H:JSONDecode\(\s*\[==\[.*?\]==\]\s*\)", lambda _: f"{key} = H:JSONDecode([==[{blob}]==])", text, count=1, flags=re.S)
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(text)
    from collections import Counter
    print("street life:", dict(Counter(p["a"] for p in new)), "on top of", len(props))


if __name__ == "__main__":
    extras() if "extras" in sys.argv else main()
