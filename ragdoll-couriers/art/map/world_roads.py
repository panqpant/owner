"""Road art for the 6,000-stud world: every road from src/map/World/Plan.luau as a real mesh.

Run (Blender 5.3):  blender -b -P art/map/world_roads.py
Writes art/export/world_roads.fbx (+ .json) and src/map/World/RoadMeshes.luau (where each chunk sits, for WorldBuilder).

What each road gets:
- asphalt (cobble in Old Town, dirt on trails, concrete on quays), markings by kind;
- town streets: kerbed pavements; world roads: gravel shoulders, motorways crash barriers;
- a verge on every outer edge that slopes down 6 studs into the terrain, so a road never looks sunk or perched;
- junctions: the lesser road tucks 0.08 under the greater one (no coplanar faces), its markings stop at the
  edge, and kerbs open at every mouth;
- over water: a deck, railings and pillars.
Chunks of 500 x 500 studs, each split into surface and edge meshes to stay under Roblox's triangle limit.

Coordinates: Plan studs are Roblox local (x east, y up, z south, 0..6000); Blender is (x, -z, y).
"""

import bisect
import json
import math
import os
import sys

from shapely import LineString, Point, Polygon, STRtree, constrained_delaunay_triangles, make_valid, unary_union  # Blender: python -m pip install shapely

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.dirname(HERE)
ROOT = os.path.dirname(ART)
sys.path.insert(0, ART)

import lib  # noqa: E402  (imports bpy)

WORLD = os.path.join(ROOT, "src", "map", "World")
CHUNK = 500
STEP = 4.0
RANK = {"motorway": 0, "avenue": 1, "street": 2, "quay": 2, "cobble": 3, "lane": 3, "alley": 4, "trail": 5}
SURFACE = {"cobble": "stone", "trail": "tan"}  # quays are asphalt: pale concrete read as pavement with cars on it
ALPHA = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
VERGE = {0: "grass", 1: "darkgreen", 2: "sand", 3: "tan", 4: "stone", 5: "white", 6: "sand", 7: "sand", 8: "grass", 9: "grass", 10: "stone", 11: "stone", 12: "grass", 13: "grass"}  # riverbanks: sand, not mud
LIMIT = 19000  # Roblox imports up to 20k triangles per mesh
DRAWBRIDGE = ("coast road", (1725.2, 3576.0), 22.0)  # road, middle (x, z), half the lifting span: WorldBuilder builds the leaves
GAP = {}  # filled by build(): the drawbridge's road ends, for Drawbridge.luau


def load_plan():
    with open(os.path.join(WORLD, "Plan.luau"), encoding="utf-8") as f:
        text = f.read()
    return json.loads(text.split("[==[", 1)[1].rsplit("]==]", 1)[0])


def load_terrain(plan):
    n = plan["n"]
    look = {c: i for i, c in enumerate(ALPHA)}
    H, M = [], []
    for part in range(1, 7):
        with open(os.path.join(WORLD, f"Terrain{part}.luau"), encoding="utf-8") as f:
            for line in f:
                line = line.strip()
                if not line.startswith('"'):
                    continue
                row = line.strip('",')
                hs, ms = [], []
                for i in range(n):
                    a, b, c = row[i * 3 : i * 3 + 3]
                    v = look[a] * 4096 + look[b] * 64 + look[c]
                    ms.append(v % 16)
                    hs.append((v // 16) / 2 - 100)
                H.append(hs)
                M.append(ms)
    assert len(H) == n, len(H)
    cell = plan["cell"]

    def at(x, z):
        i = min(n - 1, max(0, round(x / cell)))
        j = min(n - 1, max(0, round(z / cell)))
        return H[j][i], M[j][i]

    return at


def resample(flat):
    pts = [tuple(flat[i : i + 3]) for i in range(0, len(flat), 3)]
    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        d = math.dist((a[0], a[2]), (b[0], b[2]))
        steps = max(1, math.ceil(d / STEP))
        for s in range(1, steps + 1):
            t = s / steps
            out.append(tuple(a[i] + (b[i] - a[i]) * t for i in range(3)))
    return out


class Road:
    def __init__(self, idx, r):
        self.idx, self.name, self.kind, self.w = idx, r["n"], r["k"], r["w"]
        self.hw = self.w / 2
        self.pts = resample(r["p"])
        self.closed = len(self.pts) > 3 and math.dist(self.pts[0], self.pts[-1]) < 1
        self.town = ":" in self.name
        self.rank = (RANK.get(self.kind, 3), -self.w, -len(self.pts), idx)  # ties: the wider, longer road is the through road
        self.cum = [0.0]
        for a, b in zip(self.pts, self.pts[1:]):
            self.cum.append(self.cum[-1] + math.dist((a[0], a[2]), (b[0], b[2])))
        # signed turn radius per sample (left turns positive), over a few samples so it isn't noisy
        n = len(self.pts)
        self.radius = []
        for k in range(n):
            a, b = max(k - 3, 0), min(k + 3, n - 1)
            if b - a < 2:
                self.radius.append(1e9)
                continue
            p, m, q = self.pts[a], self.pts[k], self.pts[b]
            h1 = math.atan2(m[2] - p[2], m[0] - p[0])
            h2 = math.atan2(q[2] - m[2], q[0] - m[0])
            turn = (h2 - h1 + math.pi) % (2 * math.pi) - math.pi
            length = self.cum[b] - self.cum[a]
            self.radius.append(length / turn if abs(turn) > 1e-6 else 1e9)

    def frame(self, k):
        n = len(self.pts)
        a = self.pts[max(k - 1, 0)]
        b = self.pts[min(k + 1, n - 1)]
        dx, dz = b[0] - a[0], b[2] - a[2]
        ln = math.hypot(dx, dz) or 1
        return self.pts[k], (-dz / ln, dx / ln)  # left normal in plan (x, z)

    def off(self, ks, d, dy=0.0, lower=None):
        out = []
        for k in ks:
            (x, y, z), (lx, lz) = self.frame(k)
            low = lower[k] if lower else 0.0
            # on the inside of a hairpin tighter than the road is wide, stop short of the turn's centre (no fold)
            dd = d
            r = self.radius[k]
            if (d > 0) == (r < 0) and abs(d) > 0.9 * abs(r):
                dd = math.copysign(0.9 * abs(r), d)
            out.append((x + lx * dd, y + dy - low, z + lz * dd))
        return out


def to_blender(p):
    x, y, z = p
    return (x, -z, y)


class Index:
    """Every road sample in a 24-stud hash, to ask 'which roads cover this spot'."""

    def __init__(self, roads):
        self.cells = {}
        for r in roads:
            for k, (x, _, z) in enumerate(r.pts):
                self.cells.setdefault((int(x // 24), int(z // 24)), []).append((r, k))

    def near(self, x, z, reach=3):
        ci, cj = int(x // 24), int(z // 24)
        for i in range(ci - reach, ci + reach + 1):
            for j in range(cj - reach, cj + reach + 1):
                yield from self.cells.get((i, j), ())

    def covering(self, x, z, skip, pad=0.0, y=None):
        """The roads (not `skip`) whose surface, widened by `pad`, contains this point: {road: (distance, y)}.
        Measured square to the centreline, so not past a road's open ends; with y, only roads at that level."""
        out = {}
        for r, k in self.near(x, z):
            if r is skip or k + 1 >= len(r.pts):
                continue
            p, q = r.pts[k], r.pts[k + 1]
            dx, dz = q[0] - p[0], q[2] - p[2]
            t = ((x - p[0]) * dx + (z - p[2]) * dz) / (dx * dx + dz * dz or 1e-9)
            if not r.closed and ((t < 0 and k == 0) or (t > 1 and k + 2 == len(r.pts))):
                continue
            t = max(0.0, min(1.0, t))
            py = p[1] + (q[1] - p[1]) * t
            if y is not None and abs(py - y) > 3:
                continue
            d = math.hypot(x - p[0] - dx * t, z - p[2] - dz * t)
            if d < r.hw + pad and d < out.get(r, (1e9,))[0]:
                out[r] = (d, py)
        return out


def runs(ks, keep):
    out, cur = [], []
    for k in ks:
        if keep(k):
            cur.append(k)
        else:
            if len(cur) > 1:
                out.append(cur)
            cur = []
    if len(cur) > 1:
        out.append(cur)
    return out


# verge meshes cut in four: as one, Roblox's collision for it bulged 4.7 studs up over Upper Lane, between the hillside roads
QUARTERED = {(9, 5, "c")}


class Chunks:
    def __init__(self):
        self.meshes = {}

    def mesh(self, x, z, layer):
        key = (int(x // CHUNK), int(z // CHUNK), layer)
        if key in QUARTERED:
            key = (*key[:2], f"{layer}{int(x % CHUNK * 2 // CHUNK)}{int(z % CHUNK * 2 // CHUNK)}")
        if key not in self.meshes:
            self.meshes[key] = lib.Mesh("WorldRoad_{}_{}_{}".format(*key))
        return self.meshes[key]

    def strip(self, road, run, layer, left_fn, right_fn, colour, thickness):
        """Split a run of samples at chunk borders (sharing the border sample) and strip each piece."""
        piece = [run[0]]
        for k in run[1:]:
            piece.append(k)
            a, b = road.pts[piece[0]], road.pts[k]
            ka = (int(a[0] // CHUNK), int(a[2] // CHUNK))
            kb = (int(b[0] // CHUNK), int(b[2] // CHUNK))
            if ka != kb or len(piece) > 60:
                self._emit(road, piece, layer, left_fn, right_fn, colour, thickness)
                piece = [k]
        if len(piece) > 1:
            self._emit(road, piece, layer, left_fn, right_fn, colour, thickness)

    def _emit(self, road, piece, layer, left_fn, right_fn, colour, thickness):
        mid = road.pts[piece[len(piece) // 2]]
        m = self.mesh(mid[0], mid[2], layer)
        m.strip([to_blender(p) for p in left_fn(piece)], [to_blender(p) for p in right_fn(piece)], colour, thickness)

    def box(self, x, z, layer, size, loc, colour, yaw):
        self.mesh(x, z, layer).box(size, to_blender(loc), colour, rot=(0, 0, yaw), bevel=0)

    def cyl(self, x, z, layer, r, h, loc, colour):
        self.mesh(x, z, layer).cyl(r, h, to_blender(loc), colour, segments=10, bevel=0)


PADS = []  # build()'s junctions (shape, town, edge points), for main()
TURNING = {}  # road idx: [s of an end with a turning circle]: no stop line or crossing there
CORES = {}  # road idx: [(s at a junction's middle, half-length where the kerbs meet)]: no markings there
FILLET = 8.0  # studs of curve at each kerb corner
TUCK = 0.25  # a lesser road under a greater one sits this far below (far enough not to flicker at a distance)


def curve(p, d, q, e, steps=8):
    """A kerb corner from p (on an arm leaving along d) round to q (an arm leaving along e): a quadratic curve whose
    control point is where the two kerb lines meet; a straight line when they don't meet in front."""
    den = d[0] * e[1] - d[1] * e[0]
    if abs(den) > 1e-6:
        wx, wz = q[0] - p[0], q[2] - p[2]
        t = (wx * e[1] - wz * e[0]) / den
        u = (wx * d[1] - wz * d[0]) / den
        if t < 0 and u < 0:  # both kerb lines run back toward the middle: they meet inside, round the corner
            c = (p[0] + d[0] * t, (p[1] + q[1]) / 2, p[2] + d[1] * t)
            out = []
            for i in range(steps + 1):
                f = i / steps
                out.append(tuple((1 - f) ** 2 * p[k] + 2 * (1 - f) * f * c[k] + f * f * q[k] for k in range(3)))
            return out
    return [tuple(p[k] + (q[k] - p[k]) * i / steps for k in range(3)) for i in range(steps + 1)]


def region_of(outline):
    """The area inside a plan outline, even if it touches or loops over itself a little: repeated points dropped,
    then repaired (buffer(0) can throw away the whole shape when a tiny loop runs the other way)."""
    pts = [outline[0]]
    for q in outline[1:]:
        if math.dist(q, pts[-1]) > 0.05:
            pts.append(q)
    if len(pts) < 3:
        return Polygon()
    fixed = make_valid(Polygon(pts))
    return unary_union([g for g in getattr(fixed, "geoms", [fixed]) if g.geom_type in ("Polygon", "MultiPolygon")])


def split_t_vertices(tris):
    """Re-triangulate every triangle with another triangle's corner partway along one of its edges, so all the
    pieces of a junction share their corners: otherwise each edge runs straight past that corner's height and
    leaves a crack (a dark sliver in game)."""
    verts = {(round(p[0], 3), round(p[2], 3)): p for t in tris for p in t}
    grid = {}
    for p in verts.values():
        grid.setdefault((int(p[0] // 8), int(p[2] // 8)), []).append(p)
    out = []
    for t in tris:
        ring = []
        for i in range(3):
            a, b = t[i], t[(i + 1) % 3]
            ring.append(a)
            dx, dz = b[0] - a[0], b[2] - a[2]
            ln2 = dx * dx + dz * dz
            if ln2 < 1e-9:
                continue
            on = []
            for gx in range(int(min(a[0], b[0]) // 8), int(max(a[0], b[0]) // 8) + 1):
                for gz in range(int(min(a[2], b[2]) // 8), int(max(a[2], b[2]) // 8) + 1):
                    for p in grid.get((gx, gz), ()):
                        s = ((p[0] - a[0]) * dx + (p[2] - a[2]) * dz) / ln2
                        if 1e-4 < s < 1 - 1e-4 and abs((p[0] - a[0]) * dz - (p[2] - a[2]) * dx) / math.sqrt(ln2) < 0.02:
                            on.append((s, p))
            ring += [p for _, p in sorted(on)]
        if len(ring) == 3:
            out.append(t)
            continue
        # a fan from the centre (in the triangle's own plane): always valid in a convex triangle, and the new
        # vertex is interior, so it meets nothing else
        c = tuple(sum(p[i] for p in t) / 3 for i in range(3))
        out += [[c, ring[i], ring[(i + 1) % len(ring)]] for i in range(len(ring))]
    return out


def relax(tris, held, passes=300):
    """Smooth a junction surface: held vertices (where roads meet it) keep their height, so it still meets each
    road exactly; every other vertex settles to the mean of its neighbours. A vertex carrying one road's edge
    height where another road runs at a different height made a 1-stud spike (a dark crease)."""
    key = lambda p: (round(p[0], 3), round(p[2], 3))  # noqa: E731
    y, nbr = {}, {}
    for t in tris:
        for i in range(3):
            a, b = key(t[i]), key(t[(i + 1) % 3])
            y[a] = t[i][1]
            nbr.setdefault(a, set()).add(b)
            nbr.setdefault(b, set()).add(a)
    # weighted by 1/distance: with equal weights a vertex a fraction of a stud from a held one settled to its far
    # neighbours' height instead, a micro-step (thousands of them read as dark creases)
    w = {k: [(n, 1.0 / max(math.dist(k, n), 0.01)) for n in nbr[k]] for k in y if not held(k)}
    for _ in range(passes):
        for k, ns in w.items():
            y[k] = sum(y[n] * c for n, c in ns) / sum(c for _, c in ns)
    return [[(p[0], y[key(p)], p[2]) for p in t] for t in tris]


def junctions(roads, index, squares=()):
    """Where a road meets a greater one at the same level, the greater road stays whole and the lesser one stops
    exactly at its edge: the cut samples, plus an end cap from the last kept sample to where each edge meets the
    greater road. Returns ({road.idx: set of cut samples}, [(outline points, colour)], greater(r, road))."""

    def surface_y(r, x, z, y, pad=0.0):
        """Height of road r where its surface (widened by pad) holds this point at the same level, else None."""
        for r2, k in index.near(x, z, 2):
            if r2 is not r:
                continue
            for a in (k - 1, k):
                if a < 0 or a >= len(r.pts) - 1:
                    continue
                p, q = r.pts[a], r.pts[a + 1]
                dx, dz = q[0] - p[0], q[2] - p[2]
                ln2 = dx * dx + dz * dz or 1e-9
                t = max(0.0, min(1.0, ((x - p[0]) * dx + (z - p[2]) * dz) / ln2))
                py = p[1] + (q[1] - p[1]) * t
                if math.hypot(x - p[0] - dx * t, z - p[2] - dz * t) < r.hw + pad and abs(py - y) < 3:
                    return py
        return None

    # a road that ends on another gives way to it, whatever their kinds; otherwise the greater rank is the through road
    ends_in = set()
    for road in roads:
        for x, y, z in (road.pts[0], road.pts[-1]):
            for r, _ in index.near(x, z, 2):
                if r is not road and surface_y(r, x, z, y, 1.0) is not None:
                    ends_in.add((road.idx, r.idx))

    def greater(r, road):
        if (road.idx, r.idx) in ends_in and (r.idx, road.idx) not in ends_in:
            return True
        if (r.idx, road.idx) in ends_in and (road.idx, r.idx) not in ends_in:
            return False
        return r.rank < road.rank

    def on_greater(x, z, y, road):
        """Height of a greater road at the same level whose surface holds this point, else None."""
        for r in {r for r, _ in index.near(x, z, 2)}:
            if r is not road and greater(r, road):
                py = surface_y(r, x, z, y)
                if py is not None:
                    return py
        return None

    # junctions, each built as one piece: find where roads meet at the same level, gather the arms leaving each meeting,
    # stop every arm where its kerb clears its neighbours', and fill the middle with one surface whose corners are
    # curves; pavements follow the same curves
    hits = []  # (x, y, z, road, s along the road)
    seen = set()
    for a in roads:
        for i in range(len(a.pts) - 1):
            p, q = a.pts[i], a.pts[i + 1]
            for b, j in index.near(p[0], p[2], 1):
                if b.idx <= a.idx:
                    continue
                for jj in (j - 1, j):
                    if jj < 0 or jj >= len(b.pts) - 1 or (a.idx, i, b.idx, jj) in seen:
                        continue
                    seen.add((a.idx, i, b.idx, jj))
                    r, t2 = b.pts[jj], b.pts[jj + 1]
                    d1x, d1z, d2x, d2z = q[0] - p[0], q[2] - p[2], t2[0] - r[0], t2[2] - r[2]
                    den = d1x * d2z - d1z * d2x
                    if abs(den) < 1e-9:
                        continue
                    t = ((r[0] - p[0]) * d2z - (r[2] - p[2]) * d2x) / den
                    u = ((r[0] - p[0]) * d1z - (r[2] - p[2]) * d1x) / den
                    if 0 <= t < 1 and 0 <= u < 1:
                        ya, yb = p[1] + (q[1] - p[1]) * t, r[1] + (t2[1] - r[1]) * u
                        if abs(ya - yb) < 3:
                            x, z = p[0] + d1x * t, p[2] + d1z * t
                            hits.append((x, (ya + yb) / 2, z, a, a.cum[i] + (a.cum[i + 1] - a.cum[i]) * t))
                            hits.append((x, (ya + yb) / 2, z, b, b.cum[jj] + (b.cum[jj + 1] - b.cum[jj]) * u))
    for road in roads:  # T ends: a road ending on another one's surface
        if road.closed:
            continue
        for (x, y, z), s_end in ((road.pts[0], 0.0), (road.pts[-1], road.cum[-1])):
            for b in {r for r, _ in index.near(x, z, 2)}:
                if b is road or surface_y(b, x, z, y, 1.0) is None:
                    continue
                best = min(range(len(b.pts)), key=lambda k: math.dist((b.pts[k][0], b.pts[k][2]), (x, z)))
                bx, by, bz = b.pts[best]
                hits.append((bx, by, bz, road, s_end))
                hits.append((bx, by, bz, b, b.cum[best]))
    # one node per cluster of hits (three roads meeting make several hits a few studs apart)
    nodes = []
    for h in hits:
        for nd in nodes:
            if math.dist((nd[0][0], nd[0][2]), (h[0], h[2])) < 12 and abs(nd[0][1] - h[1]) < 3:
                nd.append(h)
                break
        else:
            nodes.append([h])

    def point_at(road, s):
        s = max(0.0, min(road.cum[-1], s))
        k = max(0, min(len(road.pts) - 2, bisect.bisect_right(road.cum, s) - 1))
        seg = road.cum[k + 1] - road.cum[k] or 1e-9
        t = (s - road.cum[k]) / seg
        p, q = road.pts[k], road.pts[k + 1]
        return tuple(p[i] + (q[i] - p[i]) * t for i in range(3)), ((q[0] - p[0]) / seg, (q[2] - p[2]) / seg)

    def meet(p, d, q, e):
        """Where the line p + d*t meets q + e*u (plan x, z): (t, u), or None if parallel."""
        den = d[0] * e[1] - d[1] * e[0]
        if abs(den) < 1e-6:
            return None
        wx, wz = q[0] - p[0], q[2] - p[2]
        return (wx * e[1] - wz * e[0]) / den, (wx * d[1] - wz * d[0]) / den

    cuts, polys, corners, groups, pads = {}, [], [], [], []
    CORES.clear()
    TURNING.clear()
    for nd in nodes:
        by_road = {}
        for x, y, z, road, s_ in nd:
            by_road.setdefault(road, []).append(s_)
        if len(by_road) < 2:
            continue
        arms = []
        for road, ss in by_road.items():
            s_ = sum(ss) / len(ss)
            (cx, cy, cz), (dx, dz) = point_at(road, s_)
            for sign in (1, -1):
                if (sign > 0 and s_ < road.cum[-1] - 2) or (sign < 0 and s_ > 2) or road.closed:
                    arms.append({"road": road, "s": s_, "sign": sign, "d": (dx * sign, dz * sign), "c": (cx, cy, cz)})
        cx = sum(a["c"][0] for a in arms) / len(arms)
        cz = sum(a["c"][2] for a in arms) / len(arms)
        for a in arms:
            a["ang"] = math.atan2(a["d"][1], a["d"][0])
            a["kerb"] = a["road"].hw + (5.0 if a["road"].town and a["road"].kind != "trail" else 3.0)
            a["trim"] = 0.0
        arms.sort(key=lambda a: a["ang"])
        m = len(arms)
        if m < 2:
            continue
        # each arm stops where its pavement clears both neighbours' pavements, plus room for the curve
        for i in range(m):
            A, B = arms[i], arms[(i + 1) % m]
            gap = (B["ang"] - A["ang"]) % (2 * math.pi) if m > 1 else 2 * math.pi
            if gap > math.radians(170):
                continue  # the straight side of a T: the kerb runs on
            nA = (-A["d"][1], A["d"][0])  # A's side toward B (anticlockwise)
            nB = (B["d"][1], -B["d"][0])  # B's side toward A
            pa = (cx + nA[0] * A["kerb"], 0, cz + nA[1] * A["kerb"])
            pb = (cx + nB[0] * B["kerb"], 0, cz + nB[1] * B["kerb"])
            tu = meet(pa, A["d"], pb, B["d"])
            if tu:
                A["trim"] = max(A["trim"], tu[0])
                B["trim"] = max(B["trim"], tu[1])
        ok = True
        for a in arms:
            road, sign = a["road"], a["sign"]
            target = a["s"] + sign * min(90.0, max(a["trim"], 0.0) + FILLET)
            if sign > 0:
                end = bisect.bisect_left(road.cum, target)
                if end >= len(road.pts):
                    ok = False
                    break
                cut = range(bisect.bisect_left(road.cum, a["s"] - 0.01), end)
            else:
                end = bisect.bisect_right(road.cum, target) - 1
                if end < 0:
                    ok = False
                    break
                cut = range(end + 1, bisect.bisect_right(road.cum, a["s"] + 0.01))
            a["end"], a["cut"] = end, set(cut)
            nxt = road.hw if sign > 0 else -road.hw  # the arm's side toward the next arm (anticlockwise)
            a["prev"], a["next"] = road.off([end], -nxt)[0], road.off([end], nxt)[0]
            a["prev_out"], a["next_out"] = road.off([end], -math.copysign(a["kerb"], nxt))[0], road.off([end], math.copysign(a["kerb"], nxt))[0]
        if not ok:
            continue  # an arm too short to clear its neighbours: leave this meeting as it was
        for a in arms:
            CORES.setdefault(a["road"].idx, []).append((a["s"], max(a["trim"], 0.0) + 1.0))
        # the surface: every arm's strip from the meeting point to its end, plus the curved corners, as one union
        pieces, corner_list, known, strips, fillets, soft = [], [], {}, [], [], set()
        for a in arms:
            road, sign = a["road"], a["sign"]
            (px, py, pz), (dx, dz) = point_at(road, a["s"])
            ks_arm = sorted(a["cut"], reverse=sign < 0) + [a["end"]]  # from the meeting point outward
            left = [(px - dz * road.hw, py, pz + dx * road.hw)] + road.off(ks_arm, road.hw)
            right = [(px + dz * road.hw, py, pz - dx * road.hw)] + road.off(ks_arm, -road.hw)
            for q in left + right:
                known[(round(q[0], 3), round(q[2], 3))] = q[1]
            pieces.append(region_of([(q[0], q[2]) for q in left + right[::-1]]))
            assert pieces[-1].area > road.hw, ("empty junction strip", road.name, a["s"])
            strips.append((road, pieces[-1]))
        for i in range(m):
            A, B = arms[i], arms[(i + 1) % m]
            if A["road"] is B["road"] and A["sign"] == -B["sign"]:
                # the through road's own side, with no arm on it: its real (maybe curved) edge, already in the strips
                road = A["road"]
                side = road.hw if A["sign"] > 0 else -road.hw
                ks_between = range(A["end"], B["end"] + 1) if A["end"] <= B["end"] else range(A["end"], B["end"] - 1, -1)
                inner = [road.off([k], side)[0] for k in ks_between]
                outer = [road.off([k], math.copysign(A["kerb"], side))[0] for k in ks_between]
            else:
                inner = curve(A["next"], A["d"], B["prev"], B["d"])
                outer = curve(A["next_out"], A["d"], B["prev_out"], B["d"])
                pieces.append(region_of([(q[0], q[2]) for q in inner] + [(cx, cz)]))
                fillets.append(pieces[-1])
                for q in inner:
                    known[(round(q[0], 3), round(q[2], 3))] = q[1]
                soft.update((round(q[0], 3), round(q[2], 3)) for q in inner[1:-1])  # curve, not a road's mouth
            corner_list.append((inner, outer, A["road"].town or B["road"].town))
        shape = unary_union(pieces)
        groups.append({"shape": shape, "roads": {a["road"] for a in arms}, "cut": [(a["road"].idx, a["cut"]) for a in arms],
                       "corners": corner_list, "y": sum(a["c"][1] for a in arms) / m, "known": known,
                       "strips": strips, "fillets": fillets, "soft": soft})
    # squares and turning circles (world_export's SQUARES and CLOSES): their own outline, and the roads that end in them
    # stop at its edge
    for sq in squares:
        ring = lambda p: list(zip(p[0::2], p[1::2]))  # noqa: E731
        poly = Polygon(ring(sq["p"]), [ring(h) for h in sq["holes"]])
        shape, known, strips, cut_here, ys = poly, {}, [], [], []
        for road in roads:
            n = len(road.pts)
            for order in (range(n), range(n - 1, -1, -1)):
                order = list(order)
                if road.closed or poly.distance(Point(road.pts[order[0]][0], road.pts[order[0]][2])) > 1:
                    continue
                inside = 0  # samples from the end whose whole width isn't clear of the square yet
                for m, k in enumerate(order):
                    edge = [(p[0], p[2]) for p in road.off([k], road.hw) + road.off([k], -road.hw)]
                    if poly.distance(LineString(edge)) < 0.5:
                        inside = m + 1
                    elif m > inside + 3:
                        break
                assert inside < n, ("a road swallowed by its square", road.name, sq["n"])
                ks = order[: inside + 1]  # up to and including the mouth, the first sample that stays a road
                left, right = road.off(ks, road.hw), road.off(ks, -road.hw)
                strip = region_of([(q[0], q[2]) for q in left + right[::-1]])
                for q in (left[-1], right[-1]):
                    known[(round(q[0], 3), round(q[2], 3))] = q[1]
                strips.append((road, strip))
                cut_here.append((road.idx, set(ks[:-1])))
                ys.append(road.pts[ks[-1]][1])
                shape = unary_union([shape, strip])
                s_end = road.cum[order[0]]
                CORES.setdefault(road.idx, []).append((s_end, abs(road.cum[ks[-1]] - s_end) + 1.0))
                if ":" in sq["n"]:  # a close is named after its road
                    TURNING.setdefault(road.idx, []).append(s_end)
        assert strips, ("no road runs into", sq["n"])
        groups.append({"shape": shape, "roads": {r for r, _ in strips}, "cut": cut_here, "corners": [], "y": sum(ys) / len(ys),
                       "known": known, "strips": strips, "fillets": [poly], "soft": set(), "square": True,
                       "surface": None if ":" in sq["n"] else "stone"})  # the old town's squares are cobbled
    # meetings whose surfaces touch become one piece (a corner of one would otherwise lie on the other)
    merged = True
    while merged:
        merged = False
        for i in range(len(groups)):
            for j in range(i + 1, len(groups)):
                gi, gj = groups[i], groups[j]
                # (centres on a steep road can differ by several studs; a road over another clears it by HEADROOM)
                if abs(gi["y"] - gj["y"]) < 15 and gi["shape"].intersects(gj["shape"]) and gi["shape"].intersection(gj["shape"]).area > 0.01:
                    gi["shape"] = unary_union([gi["shape"], gj["shape"]])
                    gi["roads"] |= gj["roads"]
                    gi["cut"] += gj["cut"]
                    gi["corners"] += gj["corners"]
                    gi["known"].update(gj["known"])
                    gi["strips"] += gj["strips"]
                    gi["fillets"] += gj["fillets"]
                    gi["soft"] |= gj["soft"]
                    gi["square"] = gi.get("square") or gj.get("square")
                    gi["surface"] = gi.get("surface") or gj.get("surface")
                    del groups[j]
                    merged = True
                    break
            if merged:
                break
    for g in groups:
        shape = g["shape"]
        parts = list(shape.geoms) if hasattr(shape, "geoms") else [shape]
        roads_here = list(g["roads"])

        def height(x, z):
            """The surface height here: exact where this is a road edge or kerb point (so the seams match), else
            the road(s) under this point, measured square to each centreline."""
            y = g["known"].get((round(x, 3), round(z, 3)))
            if y is not None:
                return y
            cov = {r: v for r, v in index.covering(x, z, None, 60.0).items() if r in g["roads"] and abs(v[1] - g["y"]) < 40}
            if not cov:
                return g["y"]
            score = {r: max(d - r.hw, 0.0) for r, (d, _) in cov.items()}
            best = min(score.values())
            on = [cov[r][1] for r in cov if score[r] <= best + 0.05]
            return sum(on) / len(on)

        top = min(roads_here, key=lambda r: r.rank)
        # each road's share, greatest first: its own strips minus what greater roads already took, so every piece
        # follows its own road's slope; the corners fill what's left. Seams take the greater road's height.
        vh, done, owners, tris = {}, None, [], []
        def emit(region, own):
            for t in constrained_delaunay_triangles(region).geoms if not region.is_empty else []:
                tri = []
                for x, z in list(t.exterior.coords)[:3]:
                    key = (round(x, 3), round(z, 3))
                    if key not in vh:
                        y = g["known"].get(key)
                        if y is None:
                            for r, poly in owners:  # on a greater road's edge: its height
                                if poly.exterior.distance(Point(x, z)) < 0.02:
                                    y = index.covering(x, z, None, 60.0).get(r, (0, None))[1]
                                    break
                        if y is None and own is not None:
                            y = index.covering(x, z, None, 60.0).get(own, (0, None))[1]
                        vh[key] = height(x, z) if y is None else y
                    tri.append((x, vh[key], z))
                tris.append(tri)

        for road in sorted(roads_here, key=lambda r: r.rank):
            mine = unary_union([p for r, p in g["strips"] if r is road])
            region = mine if done is None else mine.difference(done)
            for piece in region.geoms if hasattr(region, "geoms") else [region]:
                if piece.geom_type == "Polygon" and piece.area > 0.01:
                    emit(piece, road)
            owners.append((road, mine if mine.geom_type == "Polygon" else mine.convex_hull))
            done = mine if done is None else unary_union([done, mine])
        rest = unary_union(g["fillets"]).difference(done) if g["fillets"] else Polygon()
        for piece in rest.geoms if hasattr(rest, "geoms") else [rest]:
            if piece.geom_type == "Polygon" and piece.area > 0.01:
                emit(piece, None)
        # held: where a road meets the junction (its known edge points); the rest of the edge and all of the
        # inside relax, and the rings and kerbs below take the relaxed heights
        def held(k):
            if shape.boundary.distance(Point(k)) > 0.05:
                return False
            if k in g["known"] and k not in g["soft"]:
                return True
            for ang in range(0, 360, 45):  # road surface just outside this edge point: a road leaves here
                qx, qz = k[0] + 0.6 * math.cos(math.radians(ang)), k[1] + 0.6 * math.sin(math.radians(ang))
                if not shape.contains(Point(qx, qz)) and any(r in g["roads"] and d < r.hw - 0.1 for r, (d, _) in index.covering(qx, qz, None, 60.0).items()):
                    return True
            return False

        tris[:] = relax(split_t_vertices(tris), held)
        vh.update({(round(p[0], 3), round(p[2], 3)): p[1] for t in tris for p in t})
        rings = []
        for part in parts:
            for ring in [part.exterior, *part.interiors]:
                rings.append([(x, vh.get((round(x, 3), round(z, 3))) or height(x, z), z) for x, z in list(ring.coords)[:-1]])
            pads.append((part, g["y"]))
        polys.append((tris, rings, g.get("surface") or SURFACE.get(top.kind, "asphalt"), g.get("square")))
        for idx, c in g["cut"]:
            cuts.setdefault(idx, set()).update(c)
        # kerb and pavement (or shoulder) all round the junction's edge; build() cuts the road surfaces out of it
        corners.append((shape, any(r.town and r.kind != "trail" for r in g["roads"]), [p for ring in rings for p in ring], g.get("square")))
    tree = STRtree([p for p, _ in pads])

    def under_junction(x, z, y, pad=0.0):
        """A junction surface at this level covers (or comes within pad of) this point: roads passing tuck under it."""
        q = Point(x, z).buffer(pad) if pad else Point(x, z)
        return any(abs(pads[i][1] - y) < 3 and pads[i][0].intersects(q) for i in tree.query(q))

    return cuts, polys, corners, greater, under_junction





def build(plan, ground):
    roads = [Road(i, r) for i, r in enumerate(plan["roads"])]
    index = Index(roads)
    ch = Chunks()
    stats = {"bridged": 0, "tucked": 0}
    cuts, polys, corners, is_greater, under_junction = junctions(roads, index, plan["squares"])
    PADS[:] = corners  # for main(): WorldBuilder clears the terrain over each junction
    for tris, rings, colour, square in polys:
        cx = sum(p[0] for p in rings[0]) / len(rings[0])
        cz = sum(p[2] for p in rings[0]) / len(rings[0])
        # a square is wider than its roads' collision slabs: layer "s" is solid itself (WorldBuilder: all but "a" and "d")
        ch.mesh(cx, cz, "s" if square else "a").sheet([[to_blender(p) for p in t] for t in tris], [[to_blender(p) for p in r] for r in rings], colour, 1.0)
    jtris = [t for tris, _, _, _ in polys for t in tris]  # every junction surface triangle, for markings in the arms
    jtree = STRtree([Polygon([(p[0], p[2]) for p in t]).buffer(0.01) for t in jtris])
    # every road surface in plan, with its level: pavements and shoulders are cut exactly around them
    surfaces, tris_of = [], {}

    def tri_y(t, x, z):
        """Height of a triangle's plane at (x, z)."""
        (x1, y1, z1), (x2, y2, z2), (x3, y3, z3) = t
        den = (z2 - z3) * (x1 - x3) + (x3 - x2) * (z1 - z3) or 1e-9
        a = ((z2 - z3) * (x - x3) + (x3 - x2) * (z - z3)) / den
        b = ((z3 - z1) * (x - x3) + (x1 - x3) * (z - z3)) / den
        return a * y1 + b * y2 + (1 - a - b) * y3

    def in_tri(t, x, z):
        (x1, _, z1), (x2, _, z2), (x3, _, z3) = t
        den = (z2 - z3) * (x1 - x3) + (x3 - x2) * (z1 - z3)
        if abs(den) < 1e-9:
            return False
        a = ((z2 - z3) * (x - x3) + (x3 - x2) * (z - z3)) / den
        b = ((z3 - z1) * (x - x3) + (x1 - x3) * (z - z3)) / den
        return a >= -1e-6 and b >= -1e-6 and a + b <= 1 + 1e-6

    for r in roads:
        cut_r = cuts.get(r.idx, set())
        for k in range(len(r.pts) - 1):
            if k not in cut_r and k + 1 not in cut_r:
                q = region_of([(p[0], p[2]) for p in r.off([k], r.hw) + r.off([k + 1], r.hw) + r.off([k + 1], -r.hw) + r.off([k], -r.hw)])
                if q.area > 0.01:
                    surfaces.append((q, (r.pts[k][1] + r.pts[k + 1][1]) / 2, r.idx))
    for tris, _, _, _ in polys:
        for t in tris:
            q = region_of([(p[0], p[2]) for p in t])
            if q.area > 0.01:
                tris_of[len(surfaces)] = t
                surfaces.append((q, sum(p[1] for p in t) / 3, -1))
    surface_tree = STRtree([q for q, _, _ in surfaces])

    def on_surface(x, z, y, own, centre, pad=0.5):
        """Another road's (or another stretch of this road's) or a junction's surface lies within pad of this point,
        at this level (exact heights). centre: this road's centreline point here, with its half width."""
        q = Point(x, z).buffer(pad)
        for i in surface_tree.query(q):
            reg, sy, idx = surfaces[i]
            if (idx != own or reg.distance(Point(centre[0], centre[1])) > centre[2] + 1) and reg.intersects(q) and abs((tri_y(tris_of[i], x, z) if idx == -1 else sy) - y) < 3:
                return True
        return False

    taken = {}  # colour -> grid cell -> [(region, y)]: bands already laid, so no two overlap

    def band(region, y, own, cx, cz, layer, height, colour, thickness):
        """Emit a flat band (pavement, kerb, shoulder, quay deck) minus every other road surface at its level and
        minus any band of the same kind already laid there."""
        def level(q, qy):  # same level as this band where they meet (a band can span a slope: judge it locally)
            meet = q.intersection(region)
            c = (q if meet.is_empty else meet).representative_point()
            return abs((qy(c.x, c.y) if callable(qy) else qy) - height(c.x, c.y)) < 6

        near = [surfaces[i][0] for i in surface_tree.query(region) if level(*surfaces[i][:2])]
        x0, z0, x1, z1 = region.bounds
        cells = [(i, j) for i in range(int(x0 // 64), int(x1 // 64) + 1) for j in range(int(z0 // 64), int(z1 // 64) + 1)]
        grid = taken.setdefault("pave" if colour in ("concrete", "lightgrey") else colour, {})
        near += [q for c in cells for q, qy in grid.get(c, ()) if q.intersects(region) and level(q, qy)]
        if near:
            region = region.difference(unary_union(near))
        if region.is_empty:
            return
        for c in cells:
            grid.setdefault(c, []).append((region, height))
        for piece in getattr(region, "geoms", [region]):
            if piece.geom_type != "Polygon" or piece.area < 0.3:
                continue
            tris = [[to_blender((x, height(x, z), z)) for x, z in list(t.exterior.coords)[:3]] for t in constrained_delaunay_triangles(piece).geoms]
            rings = [[to_blender((x, height(x, z), z)) for x, z in list(rg.coords)[:-1]] for rg in [piece.exterior, *piece.interiors]]
            ch.mesh(cx, cz, layer).sheet(tris, rings, colour, thickness)

    def edge_height(pts, dy, shape):
        """The junction edge's height nearest (x, z), interpolated along the edge: the nearest corner alone made
        the kerb, pavement and shoulder rise in steps along a sloping edge."""
        n = len(pts)
        segs = [(a, b) for a, b in zip(pts, pts[1:] + pts[:1]) if shape.boundary.distance(Point((a[0] + b[0]) / 2, (a[2] + b[2]) / 2)) < 0.05]

        def at(x, z):
            best, by = None, pts[0][1]
            for a, b in segs:
                dx, dz = b[0] - a[0], b[2] - a[2]
                t = max(0.0, min(1.0, ((x - a[0]) * dx + (z - a[2]) * dz) / ((dx * dx + dz * dz) or 1e-9)))
                d = (a[0] + dx * t - x) ** 2 + (a[2] + dz * t - z) ** 2
                if best is None or d < best:
                    best, by = d, a[1] + (b[1] - a[1]) * t
            if best is None and n:
                by = min(pts, key=lambda p: (p[0] - x) ** 2 + (p[2] - z) ** 2)[1]
            return by + dy

        return at

    for shape, town, pts, square in corners:
        edge = "h" if square else "f"  # on their own layer: Downtown's "f" chunk was over the triangle limit
        c = shape.centroid
        y = sum(p[1] for p in pts) / len(pts)
        if town:  # kerb then pavement round the whole edge, as along the arms (each band minus the roads and laid bands)
            band(shape.buffer(0.6, quad_segs=4), y, None, c.x, c.y, edge, edge_height(pts, 0.5, shape), "lightgrey", 0.5)
            band(shape.buffer(5.0, quad_segs=4), y, None, c.x, c.y, edge, edge_height(pts, 0.4, shape), "concrete", 1.6)
        else:
            band(shape.buffer(3.0, quad_segs=4), y, None, c.x, c.y, edge, edge_height(pts, -0.05, shape), "stone", 1.0)
    stats["junctions"] = len(polys)

    def edge_bands(road, side, cut, water, layers):
        """Pavement/kerb/shoulder bands along one side, in pieces of 24 samples, cut exactly around other roads."""
        n = len(road.pts)
        for run in runs(list(range(n)), lambda k: k not in cut and (road.town or not water[k])):  # town pavements cross bridges too
            for a in range(0, len(run) - 1, 24):
                seg = run[a : a + 25]
                if len(seg) < 2:
                    continue
                x, y, z = road.pts[seg[len(seg) // 2]]
                for d0, d1, dy, colour, thick in layers:
                    quads = [Polygon([(p[0], p[2]) for p in road.off([k], side * d0) + road.off([k + 1], side * d0) + road.off([k + 1], side * d1) + road.off([k], side * d1)]) for k in seg[:-1]]
                    region = unary_union([q if q.is_valid else make_valid(q) for q in quads])

                    def height(px, pz, dy=dy):
                        hit = index.covering(px, pz, None, d1 + 2).get(road)
                        return (hit[1] if hit else y) + dy

                    band(region, y, road.idx, x, z, "b", height, colour, thick)
    # tuck: where a road's cross-section (middle or either edge, padded by half a sample so overlaps between samples
    # count) lies on a greater road or a junction, it sits TUCK below that surface's real height there. Greatest
    # roads first, and a few passes, so a road under a road that is itself tucked still ends up below it.
    lowers = {r.idx: [0.0] * len(r.pts) for r in roads}

    def nearest(r, x, z):
        return min((k for r2, k in index.near(x, z, 1) if r2 is r), key=lambda k: (r.pts[k][0] - x) ** 2 + (r.pts[k][2] - z) ** 2, default=0)

    for _ in range(3):
        for road in sorted(roads, key=lambda r: r.rank):
            lower = [0.0] * len(road.pts)
            cut = cuts.get(road.idx, set())
            for k, (x, y, z) in enumerate(road.pts):
                if k in cut or k - 1 in cut or k + 1 in cut:
                    continue  # a junction mouth meets the junction edge to edge: tucking it left a lip all round
                section = [road.pts[k]] + road.off([k], road.hw) + road.off([k], -road.hw)
                over = [v[1] - lowers[r.idx][nearest(r, p[0], p[2])] for p in section
                        for r, v in index.covering(p[0], p[2], road, STEP / 2, y).items() if is_greater(r, road)]
                for p in section:
                    q = Point(p[0], p[2]).buffer(STEP / 2)
                    over += [tri_y(tris_of[i], p[0], p[2]) for i in surface_tree.query(q) if surfaces[i][2] == -1 and abs(surfaces[i][1] - y) < 3 and surfaces[i][0].intersects(q)]
                over = [h for h in over if abs(h - y) < 0.5]  # only near-level surfaces fight; others are just apart
                if over:
                    lower[k] = max(TUCK, y - min(over) + TUCK)
            lowers[road.idx] = [max(lower[max(k - 1, 0) : k + 2]) for k in range(len(road.pts))]  # and a sample either side
    stats["tucked"] = sum(1 for v in lowers.values() for d in v if d)
    for road in roads:
        n = len(road.pts)
        ks = list(range(n))
        lower = lowers[road.idx]
        water = []
        for x, y, z in road.pts:
            g, mat = ground(x, z)
            water.append((mat in (6, 7) and y - g > 5) or y - g > 8)  # over water, or a viaduct (the flyover)
        gap = set()
        if road.name == DRAWBRIDGE[0]:
            (mx, mz), half = DRAWBRIDGE[1], DRAWBRIDGE[2]
            k0 = min(ks, key=lambda k: (road.pts[k][0] - mx) ** 2 + (road.pts[k][2] - mz) ** 2)
            gap = {k for k in ks if abs(road.cum[k] - road.cum[k0]) < half}
            a, b = min(gap) - 1, max(gap) + 1
            GAP.update(a=road.pts[a], b=road.pts[b], w=road.w)
        # asphalt: everything but the junction pieces; under a greater road it is tucked just below (never deleted:
        # where the greater road ends or bends away, this one must still be there)
        cut = cuts.get(road.idx, set()) | gap  # the drawbridge's gap: no asphalt, markings, kerbs or deck
        keep = [k not in cut for k in ks]
        colour = SURFACE.get(road.kind, "asphalt")
        for run in runs(ks, lambda k: keep[k]):
            ch.strip(road, run, "a", lambda p: road.off(p, road.hw, 0, lower), lambda p: road.off(p, -road.hw, 0, lower), colour, 1.0)

        # markings: stop a stud short of any other road
        # on a junction's arms they run on up to where the kerbs meet (like a real junction), not just to its curved
        # corners: stopping at the whole junction surface left long unmarked blobs, whole streets in a tight grid
        core = CORES.get(road.idx, [])
        clear = [
            not index.covering(x, z, road, 1.0)
            and (not any(abs(road.cum[k] - s0) < half for s0, half in core) if k in cut else not under_junction(x, z, y, 1.0))
            for k, (x, y, z) in enumerate(road.pts)
        ]
        # a short clear stretch with junction on both sides (inside one skewed junction, or a stub between two close
        # ones) is no street: markings there drew dashes, stop lines and doubled zebras in the middle of the asphalt
        for k in gap:
            clear[k] = False
        for run in runs(range(n), lambda k: clear[k]):
            if len(run) < 6 and run[0] > 0 and run[-1] < n - 1:
                for k in run:
                    clear[k] = False
        for k in range(1, n - 1):  # a lone clear sample (runs() skips singles)
            if clear[k] and not clear[k - 1] and not clear[k + 1]:
                clear[k] = False

        def raised(d0, d1, only=None):
            """lower, less however far the asphalt rises above a straight line between two samples at offsets d0..d1:
            on a sloping bend each asphalt quad is twisted and folds along a diagonal (either one, as Blender picks),
            and a marking laid flat would sink under half of it (the saw-tooth)."""
            seg = [0.0] * n
            for k in sorted({j for i in only for j in (i - 1, i) if 0 <= j < n - 1}) if only else range(n - 1):
                quad = road.off([k], road.hw, 0, lower) + road.off([k + 1], road.hw, 0, lower) + road.off([k + 1], -road.hw, 0, lower) + road.off([k], -road.hw, 0, lower)
                a, b, c, e = quad
                worst = 0.0
                for d in (d0, (d0 + d1) / 2, d1):
                    p, q = road.off([k], d, 0, lower)[0], road.off([k + 1], d, 0, lower)[0]
                    for i in range(1, 10):
                        t = i / 10
                        x, y, z = (p[j] + (q[j] - p[j]) * t for j in range(3))
                        for tri in ((a, b, c), (a, c, e), (a, b, e), (b, c, e)):
                            if in_tri(tri, x, z):
                                worst = max(worst, tri_y(tri, x, z) - y)
                        if k in cut:  # in a junction's arm: the (smoothed) junction surface may sit above the line
                            for i2 in jtree.query(Point(x, z)):
                                if in_tri(jtris[i2], x, z) and abs(tri_y(jtris[i2], x, z) - y) < 2:
                                    worst = max(worst, tri_y(jtris[i2], x, z) - y)
                seg[k] = worst
            return [lower[k] - max(seg[max(k - 1, 0)], seg[k]) for k in range(n)]

        def line(d, width, colour, dashed):
            low = raised(d - width / 2, d + width / 2)
            for run in runs(ks, lambda k: clear[k] and (not dashed or (k // 3) % 2 == 0)):
                if len(run) < 3:  # a dash (or line) clipped to a scrap by a junction: a stray white fleck in the middle
                    continue
                ch.strip(road, run, "a", lambda p: road.off(p, d + width / 2, 0.03, low), lambda p: road.off(p, d - width / 2, 0.03, low), colour, 0.03)

        if road.kind == "motorway":
            for s in (-1, 1):
                line(s * (road.hw - 1.5), 0.5, "white", False)
                line(s * road.hw / 2, 0.4, "white", True)
            line(0.35, 0.3, "yellow", False)
            line(-0.35, 0.3, "yellow", False)
        elif road.kind == "avenue":
            for s in (-1, 1):
                line(s * (road.hw - 1.2), 0.4, "white", False)
            line(0, 0.4, "white", True)
        elif road.kind in ("street", "quay", "lane"):
            # edge lines as well as the centre dashes: a centre line alone left wide streets plain black tarmac
            if road.hw > 4:
                for s in (-1, 1):
                    line(s * (road.hw - 1.0), 0.35, "white", False)
            line(0, 0.35, "white", True)

        # zebra crossings a sample back from every junction mouth on town avenues and streets
        crossed = set()  # junction mouths (transition samples) that got a crossing
        if road.town and road.kind in ("avenue", "street"):
            for k in ks[1:]:
                if clear[k] == clear[k - 1]:
                    continue
                if any(abs(road.cum[k] - s) < 60 for s in TURNING.get(road.idx, ())):
                    continue
                span = list(range(k + 1, k + 4)) if clear[k] else list(range(k - 4, k - 1))
                if span[0] < 0 or span[-1] >= n or not all(clear[j] for j in span):
                    continue
                ends = [(j, q) for j in span for q in road.off([j], road.hw - 2.5) + road.off([j], 2.5 - road.hw)]
                if any(index.covering(q[0], q[2], road, 1.0, q[1]) or (j not in cut and under_junction(q[0], q[2], q[1], 1.0)) for j, q in ends):
                    continue  # the crossing would run under another road or a junction
                d = -road.hw + 2.5
                while d <= road.hw - 2.5:
                    low = raised(d - 0.8, d + 0.8, span)
                    ch.strip(road, span, "d", lambda p, d=d, low=low: road.off(p, d + 0.8, 0.04, low), lambda p, d=d, low=low: road.off(p, d - 0.8, 0.04, low), "white", 0.04)
                    d += 3.2
                stats["crossings"] = stats.get("crossings", 0) + 1
                crossed.add(k)

        # stop lines: a solid bar across the inbound (right-hand) lane at every junction mouth, behind any crossing
        if road.kind not in ("motorway", "trail"):
            for k in ks[1:]:
                if clear[k] == clear[k - 1]:
                    continue
                if any(abs(road.cum[k] - s) < 60 for s in TURNING.get(road.idx, ())):
                    continue
                into = 1 if clear[k - 1] else -1  # +1: the junction lies ahead, in +k
                first = k - 1 if into == 1 else k  # the last clear sample before the junction
                back = 4 if k in crossed else 0
                a, b = (first - back - 1, first - back) if into == 1 else (first + back, first + back + 1)
                if a < 0 or b >= n or not all(clear[i] for i in range(min(a, first), max(b, first) + 1)):
                    continue
                t0, t1 = (0.75, 0.9) if into == 1 else (0.1, 0.25)
                d_lo, d_hi = sorted((into * 0.4, into * (road.hw - 0.8)))
                low = raised(d_lo, d_hi, [a, b])

                def bar(d, low=low, a=a, b=b, t0=t0, t1=t1):
                    p, q = road.off([a], d, 0.04, low)[0], road.off([b], d, 0.04, low)[0]
                    return [tuple(p[i] + (q[i] - p[i]) * t for i in range(3)) for t in (t0, t1)]

                if road.kind == "avenue":  # a solid stop line
                    ch.strip(road, [a, b], "a", lambda _, d=d_hi: bar(d), lambda _, d=d_lo: bar(d), "white", 0.04)
                else:  # give way: two dashed lines
                    for sh in (0.0, -into * 0.25):
                        d = d_lo
                        while d < d_hi - 0.3:
                            e = min(d + 1.2, d_hi)
                            ch.strip(road, [a, b], "d", lambda _, e=e, sh=sh: bar(e, t0=t0 + sh, t1=t1 + sh),
                                     lambda _, d=d, sh=sh: bar(d, t0=t0 + sh, t1=t1 + sh), "white", 0.04)
                            d += 2.0
                stats["stop lines"] = stats.get("stop lines", 0) + 1

                # a straight-ahead arrow in the inbound lane, its tip 3 studs short of the line
                s_bar = road.cum[a] + (t0 if into == 1 else t1) * (road.cum[b] - road.cum[a])
                tip = s_bar - into * 3.0
                neck, tail = tip - into * 3.0, tip - into * 9.0
                lo_s, hi_s = min(tip, tail), max(tip, tail)
                if road.hw > 4 and lo_s > 0 and hi_s < road.cum[-1]:
                    ka = max(0, bisect.bisect_right(road.cum, lo_s) - 1)
                    kb = min(n - 1, bisect.bisect_right(road.cum, hi_s))
                    if all(clear[i] for i in range(ka, kb + 1)):
                        dc = (d_lo + d_hi) / 2
                        alow = raised(dc - 1.6, dc + 1.6, list(range(ka, kb + 1)))

                        def at(s, d, alow=alow):
                            k = max(0, min(n - 2, bisect.bisect_right(road.cum, s) - 1))
                            f = (s - road.cum[k]) / max(road.cum[k + 1] - road.cum[k], 1e-6)
                            p, q = road.off([k], d, 0.04, alow)[0], road.off([k + 1], d, 0.04, alow)[0]
                            return tuple(p[i] + (q[i] - p[i]) * f for i in range(3))

                        def quad(s0, w0, s1, w1, dc=dc):
                            k = max(0, min(n - 2, bisect.bisect_right(road.cum, s0) - 1))
                            ch.strip(road, [k, k + 1], "d", lambda _: [at(s0, dc + w0), at(s1, dc + w1)],
                                     lambda _: [at(s0, dc - w0), at(s1, dc - w1)], "white", 0.04)

                        quad(min(neck, tail), 0.35, max(neck, tail), 0.35)  # shaft
                        if into == 1:  # head: wide at the neck, a point at the tip
                            quad(neck, 1.5, tip, 0.05)
                        else:
                            quad(tip, 0.05, neck, 1.5)
                        stats["arrows"] = stats.get("arrows", 0) + 1

        # edges, each side: pavement (towns) or shoulder (+ barrier on motorways), then a verge down into the ground
        for side in (1, -1):
            def free(k, extra, side=side):
                (x, y, z), (lx, lz) = road.frame(k)
                if k in cut or water[k]:
                    return False
                for i in range(int(extra // 2) + 1):  # anywhere across it, every 2 studs: no grass laid over a road
                    dd = side * min(road.hw + 0.5 + i * 2.0, road.hw + extra)
                    if on_surface(x + lx * dd, z + lz * dd, y, road.idx, (x, z, road.hw)):
                        return False
                return True

            if road.kind == "trail":
                inner, outer_w = 0.0, 0.0
            elif road.town:
                inner, outer_w = 0.0, 5.0
                edge_bands(road, side, cut, water, [(road.hw - 0.01, road.hw + 0.6, 0.5, "lightgrey", 0.5), (road.hw, road.hw + 5, 0.4, "concrete", 1.6)])
            else:
                inner, outer_w = 0.0, 3.0
                edge_bands(road, side, cut, water, [(road.hw, road.hw + 3, -0.05, "stone", 1.0)])
                for run in runs(ks, lambda k: free(k, 1.5)):
                    if road.kind == "motorway":
                        ch.strip(road, run, "c", lambda p: road.off(p, side * (road.hw + 2.2), 2.6), lambda p: road.off(p, side * (road.hw + 2.6), 2.6), "steel", 1.0)
                        for k in run[::3]:
                            (x, y, z), (lx, lz) = road.frame(k)
                            d = side * (road.hw + 2.4)
                            yaw = math.degrees(math.atan2(-lx, -lz))
                            ch.box(x, z, "c", (0.5, 0.5, 2.8), (x + lx * d, y + 1.2, z + lz * d), "steel", yaw)
            edge = road.hw + inner + outer_w

            def verge_to(p_ks, edge=edge, side=side):
                out = []
                for k in p_ks:
                    (x, y, z), (lx, lz) = road.frame(k)
                    d = side * (edge + 6)
                    g, _ = ground(x + lx * d, z + lz * d)
                    out.append((x + lx * d, min(y - 1.5, g - 0.5), z + lz * d))
                return out

            def verge_colour(k, edge=edge, side=side):
                (x, _, z), (lx, lz) = road.frame(k)
                return VERGE[ground(x + lx * side * (edge + 3), z + lz * side * (edge + 3))[1]]

            for run in runs(ks, lambda k: free(k, edge - road.hw + 6)):  # the verge's whole width
                # one colour per run (from its middle): the verge picks up grass, sand, rock or snow from the land
                ch.strip(road, run, "c", lambda p: road.off(p, side * edge, -0.06 if outer_w else -0.02), verge_to, verge_colour(run[len(run) // 2]), 0.5)

        # quays: past the pavement, a stone deck out to the riverbed, a railing, and a wall dropping below the water (hides the muddy bank)
        if road.kind == "quay":
            for side in (1, -1):
                reach = []
                for k in ks:
                    (x, y, z), (lx, lz) = road.frame(k)
                    d = None
                    for step in range(0, 31):
                        dd = road.hw + step * 2
                        g, mat = ground(x + lx * side * dd, z + lz * side * dd)
                        if mat == 7:
                            d = (dd, g + 8)
                            break
                    reach.append(d)
                found = [r for r in reach if r]
                if len(found) < len(reach) / 3:
                    continue  # the river isn't on this side
                smooth = []
                for k in ks:  # median of the nearby samples: no saw-tooth walls
                    near = sorted(r[0] for r in reach[max(0, k - 4) : k + 5] if r)
                    smooth.append(near[len(near) // 2] if near else None)
                walk = road.hw + 5.0  # the pavement's outer edge
                def wall_ok(k):
                    if smooth[k] is None or smooth[k] <= walk + 1:
                        return False
                    (x, y, z), (lx, lz) = road.frame(k)
                    for dd in (walk, smooth[k]):  # stop at another road's mouth or a junction: it would wall it off
                        px, pz = x + lx * side * dd, z + lz * side * dd
                        if index.covering(px, pz, road, 1.0, y) or under_junction(px, pz, y, 1.0):
                            return False
                    return True

                for run in runs(ks, wall_ok):
                    for a in range(0, len(run) - 1, 24):
                        seg = run[a : a + 25]
                        if len(seg) < 2:
                            continue
                        quads = [region_of([(q[0], q[2]) for q in road.off([k], side * walk) + road.off([k + 1], side * walk)
                                            + [road.off([k + 1], side * smooth[k + 1])[0], road.off([k], side * smooth[k])[0]]]) for k in seg[:-1]]
                        mx, my, mz = road.pts[seg[len(seg) // 2]]

                        def deck_y(px, pz, my=my):
                            hit = index.covering(px, pz, None, 70.0).get(road)
                            return (hit[1] if hit else my) + 0.3

                        band(unary_union(quads), my, road.idx, mx, mz, "e", deck_y, "stone", 1.2)
                    for k in run:
                        (x, y, z), (lx, lz) = road.frame(k)
                        d, wl = smooth[k], (reach[k] or found[0])[1]
                        if k + 1 < n:
                            nx_, _, nz_ = road.pts[k + 1]
                            fx, fz = nx_ - x, nz_ - z
                            seg = math.hypot(fx, fz)
                            yaw = math.degrees(math.atan2(-fz, fx))
                            top, bottom = y + 0.3, min(wl - 5, y - 6)
                            cx, cz = x + lx * side * d + fx / 2, z + lz * side * d + fz / 2
                            ch.box(cx, cz, "e", (seg + 0.4, 1.6, top - bottom), (cx, (top + bottom) / 2, cz), "stone", yaw)
                            ch.box(cx, cz, "e", (seg + 0.4, 0.4, 0.4), (cx - lx * side * 0.6, y + 3.0, cz - lz * side * 0.6), "steel", yaw)
                        if k % 3 == 0:
                            px, pz = x + lx * side * (d - 0.6), z + lz * side * (d - 0.6)
                            ch.box(px, pz, "e", (0.3, 0.3, 2.8), (px, y + 1.7, pz), "steel", 0)
                    stats["quay walls"] = stats.get("quay walls", 0) + 1

        # bridges: deck, railings, pillars to the bed
        for run in runs(ks, lambda k: water[k] and k not in cut):  # not through a junction (its surface spans it)
            stats["bridged"] += 1
            walk = 5.0 if road.town and road.kind != "trail" else 0.0  # town bridges carry the pavement
            ch.strip(road, run, "c", lambda p: road.off(p, road.hw + walk + 2, -1.0), lambda p: road.off(p, -road.hw - walk - 2, -1.0), "concrete", 2.5)
            for side in (1, -1):

                def rail_ok(k, side=side):  # not across another road alongside (North Quay runs beside the Market Avenue bridge)
                    (x, y, z), (lx, lz) = road.frame(k)
                    d = side * (road.hw + walk + 1.45)
                    px, pz = x + lx * d, z + lz * d
                    if under_junction(px, pz, y, 1.0):
                        return False
                    return not any(ry > y - 6 for _, ry in index.covering(px, pz, road, 1.0).values())  # roads well below pass under

                for sub in runs(run, rail_ok):
                    if len(sub) > 1:
                        ch.strip(road, sub, "c", lambda p: road.off(p, side * (road.hw + walk + 1.2), 3.2), lambda p: road.off(p, side * (road.hw + walk + 1.7), 3.2), "steel", 0.5)
            for k in run[::6]:
                (x, y, z), (lx, lz) = road.frame(k)
                g, _ = ground(x, z)
                for side in (1, -1):
                    d = side * road.hw * 0.6
                    ch.cyl(x, z, "c", 1.8, y - g + 2, (x + lx * d, (y + g) / 2 - 2, z + lz * d), "concrete")
    return ch, stats


def main():
    plan = load_plan()
    ground = load_terrain(plan)
    lib.reset()
    ch, stats = build(plan, ground)
    objs = []
    for key in sorted(ch.meshes):
        objs.append(ch.meshes[key].done(sharp=40))
    too_big = [(o.name, lib.tris([o])) for o in objs if lib.tris([o]) > LIMIT]
    assert not too_big, f"over {LIMIT} triangles: {too_big}"
    # fingerprint every mesh; DELTA=1 exports only the meshes that changed since the last run (world_roads_delta.fbx,
    # a few seconds to write and import) and leaves the full FBX for the final run
    import hashlib

    hashes = {}
    for o in objs:
        co = [0.0] * (len(o.data.vertices) * 3)
        o.data.vertices.foreach_get("co", co)
        hashes[o.name] = hashlib.md5(json.dumps([round(v, 3) for v in co]).encode()).hexdigest()
    hpath = os.path.join(lib.EXPORT, "world_roads.hashes.json")
    old = json.load(open(hpath)) if os.path.exists(hpath) else {}
    # first run with no fingerprints: take the meshes as matching the full FBX already exported
    changed = [o for o in objs if old.get(o.name) != hashes[o.name]] if old or not os.environ.get("DELTA") else []
    print(f"changed meshes: {len(changed)} of {len(objs)}: {[o.name for o in changed]}")
    if os.environ.get("DELTA"):
        jpath = os.path.join(lib.EXPORT, "world_roads.json")
        info = json.load(open(jpath))
        if changed:
            info["parts"].update(lib.export("world_roads_delta", changed)["parts"])
        info["parts"] = {k: v for k, v in info["parts"].items() if k in hashes}
        info["triangles"] = sum(lib.tris([o]) for o in objs)
        json.dump(info, open(jpath, "w"), indent=1)
    else:
        info = lib.export("world_roads", objs)
    json.dump(hashes, open(hpath, "w"), indent=0)
    parts = {name: p["centre"] for name, p in info["parts"].items()}
    with open(os.path.join(WORLD, "RoadMeshes.luau"), "w", encoding="utf-8") as f:
        f.write("-- Generated by art/map/world_roads.py. Do not edit by hand.\n")
        f.write("-- Each road mesh's centre in world-local studs (Roblox frame), for WorldBuilder.\nreturn {\n")
        for name in sorted(parts):
            x, y, z = parts[name]
            f.write(f"\t{name} = Vector3.new({x}, {y}, {z}),\n")
        f.write("}\n")
    with open(os.path.join(WORLD, "Drawbridge.luau"), "w", encoding="utf-8") as f:
        f.write("-- Generated by art/map/world_roads.py. Do not edit by hand.\n")
        f.write("-- The drawbridge's gap in the coast road: its two road ends (world-local studs) and the deck width.\nreturn {\n")
        for key in ("a", "b"):
            f.write(f"\t{key} = Vector3.new({GAP[key][0]:.2f}, {GAP[key][1]:.2f}, {GAP[key][2]:.2f}),\n")
        f.write(f"\tw = {GAP['w'] + 4},\n}}\n")
    # terrain to clear over each junction and its pavement/shoulder ring (the road corridors only cover the
    # centrelines): 4-stud rows (the voxel size) of x0, x1, z, y, the junction's surface height along that row
    rows = []
    for shape, _, pts, _ in PADS:
        area = shape.buffer(8.0)
        x0, z0, x1, z1 = area.bounds
        for zi in range(int(z0 // 4), int(z1 // 4) + 1):
            z = zi * 4 + 2
            cut = area.intersection(LineString([(x0 - 1, z), (x1 + 1, z)]))
            for seg in getattr(cut, "geoms", [cut]):
                if seg.is_empty or seg.geom_type != "LineString":
                    continue
                (a, _), (b, _) = seg.coords[0], seg.coords[-1]
                a, b = math.floor(min(a, b) / 4) * 4, math.ceil(max(a, b) / 4) * 4
                y = min(min(pts, key=lambda p: (p[0] - x) ** 2 + (p[2] - z) ** 2)[1] for x in (a, (a + b) / 2, b))
                rows.append((a, b, z, round(y, 2)))
    with open(os.path.join(WORLD, "JunctionClear.luau"), "w", encoding="utf-8") as f:
        f.write("-- Generated by art/map/world_roads.py. Do not edit by hand.\n")
        f.write("-- Terrain to clear over the junctions: x0, x1, z, y per 4-stud row, world-local studs.\nreturn {\n")
        for r in rows:
            f.write("\t" + ", ".join(f"{v:g}" for v in r) + ",\n")
        f.write("}\n")
    stats["junction rows"] = len(rows)
    print(f"world roads:{len(objs)} meshes, {info['triangles']} triangles, {stats}")


if __name__ == "__main__":
    main()
