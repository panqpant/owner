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

import json
import math
import os
import sys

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
VERGE = {0: "grass", 1: "darkgreen", 2: "sand", 3: "tan", 4: "stone", 5: "white", 6: "sand", 7: "sand"}  # riverbanks: sand, not mud
LIMIT = 19000  # Roblox imports up to 20k triangles per mesh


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
                    ms.append(v % 8)
                    hs.append((v // 8) / 2 - 100)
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
        self.rank = (RANK.get(self.kind, 3), idx)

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
            out.append((x + lx * d, y + dy - low, z + lz * d))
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

    def covering(self, x, z, skip, pad=0.0):
        """The roads (not `skip`) whose surface, widened by `pad`, contains this point: {road: (distance, y)}."""
        out = {}
        for r, k in self.near(x, z):
            if r is skip:
                continue
            px, py, pz = r.pts[k]
            d = math.hypot(px - x, pz - z)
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


class Chunks:
    def __init__(self):
        self.meshes = {}

    def mesh(self, x, z, layer):
        key = (int(x // CHUNK), int(z // CHUNK), layer)
        if key not in self.meshes:
            self.meshes[key] = lib.Mesh(f"WorldRoad_{key[0]}_{key[1]}_{layer}")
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


def build(plan, ground):
    roads = [Road(i, r) for i, r in enumerate(plan["roads"])]
    index = Index(roads)
    ch = Chunks()
    stats = {"bridged": 0, "tucked": 0}
    for road in roads:
        n = len(road.pts)
        ks = list(range(n))
        greater = []  # per sample: the distance into a greater road's surface (None if not on one)
        lower = [0.0] * n
        water = []
        for k, (x, y, z) in enumerate(road.pts):
            cov = index.covering(x, z, road)
            inside = [d - r.hw for r, (d, _) in cov.items() if r.rank < road.rank]
            greater.append(min(inside) if inside else None)
            if inside:
                lower[k] = 0.08  # tuck under: no coplanar faces
                stats["tucked"] += 1
            g, mat = ground(x, z)
            water.append(mat in (6, 7) and y - g > 5)
        # asphalt: everything except deep inside a greater road, plus one sample of overlap to reach under it
        deep = [g is not None and g < -STEP for g in greater]
        keep = [not deep[k] or (k > 0 and not deep[k - 1]) or (k < n - 1 and not deep[k + 1]) for k in ks]
        colour = SURFACE.get(road.kind, "asphalt")
        for run in runs(ks, lambda k: keep[k]):
            ch.strip(road, run, "a", lambda p: road.off(p, road.hw, 0, lower), lambda p: road.off(p, -road.hw, 0, lower), colour, 1.0)

        # markings: stop a stud short of any other road
        clear = [not index.covering(road.pts[k][0], road.pts[k][2], road, 1.0) for k in ks]

        def line(d, width, colour, dashed):
            for run in runs(ks, lambda k: clear[k] and (not dashed or (k // 3) % 2 == 0)):
                ch.strip(road, run, "a", lambda p: road.off(p, d + width / 2, 0.03), lambda p: road.off(p, d - width / 2, 0.03), colour, 0.03)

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
        elif road.kind in ("street", "quay"):
            line(0, 0.35, "white", True)

        # zebra crossings a sample back from every junction mouth on town avenues and streets
        if road.town and road.kind in ("avenue", "street"):
            for k in ks[1:]:
                if clear[k] == clear[k - 1]:
                    continue
                span = list(range(k + 1, k + 4)) if clear[k] else list(range(k - 4, k - 1))
                if span[0] < 0 or span[-1] >= n or not all(clear[j] for j in span):
                    continue
                d = -road.hw + 2.5
                while d <= road.hw - 2.5:
                    ch.strip(road, span, "d", lambda p, d=d: road.off(p, d + 0.8, 0.04), lambda p, d=d: road.off(p, d - 0.8, 0.04), "white", 0.04)
                    d += 3.2
                stats["crossings"] = stats.get("crossings", 0) + 1

        # edges, each side: pavement (towns) or shoulder (+ barrier on motorways), then a verge down into the ground
        for side in (1, -1):
            def free(k, extra, side=side):
                (x, _, z), (lx, lz) = road.frame(k)
                d = side * (road.hw + extra)
                return not index.covering(x + lx * d, z + lz * d, road, 0.5) and not water[k]

            if road.kind == "trail" or road.kind == "quay":
                inner, outer_w = 0.0, 0.0
            elif road.town:
                inner, outer_w = 0.0, 5.0
                for run in runs(ks, lambda k: free(k, 2.5)):
                    ch.strip(road, run, "b", lambda p: road.off(p, side * road.hw, 0.4), lambda p: road.off(p, side * (road.hw + 5), 0.4), "concrete", 1.6)
                    ch.strip(road, run, "b", lambda p: road.off(p, side * (road.hw - 0.01), 0.45), lambda p: road.off(p, side * (road.hw + 0.6), 0.45), "lightgrey", 0.5)
            else:
                inner, outer_w = 0.0, 3.0
                for run in runs(ks, lambda k: free(k, 1.5)):
                    ch.strip(road, run, "b", lambda p: road.off(p, side * road.hw, -0.05), lambda p: road.off(p, side * (road.hw + 3), -0.05), "stone", 1.0)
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

            for run in runs(ks, lambda k: free(k, max(outer_w, 1.0) + 3)):
                # one colour per run (from its middle): the verge picks up grass, sand, rock or snow from the land
                ch.strip(road, run, "c", lambda p: road.off(p, side * edge, -0.06 if outer_w else -0.02), verge_to, verge_colour(run[len(run) // 2]), 0.5)

        # quays: a stone deck out to the riverbed, a railing, and a wall dropping below the water (hides the muddy bank)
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
                for run in runs(ks, lambda k: smooth[k] is not None and smooth[k] > road.hw + 1):
                    ch.strip(road, run, "e", lambda p: [road.off([k], side * road.hw, 0.3)[0] for k in p],
                             lambda p: [road.off([k], side * smooth[k], 0.3)[0] for k in p], "stone", 1.2)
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
        for run in runs(ks, lambda k: water[k]):
            stats["bridged"] += 1
            ch.strip(road, run, "c", lambda p: road.off(p, road.hw + 2, -1.0), lambda p: road.off(p, -road.hw - 2, -1.0), "concrete", 2.5)
            for side in (1, -1):
                ch.strip(road, run, "c", lambda p: road.off(p, side * (road.hw + 1.2), 3.2), lambda p: road.off(p, side * (road.hw + 1.7), 3.2), "steel", 0.5)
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
    info = lib.export("world_roads", objs)
    parts = {name: p["centre"] for name, p in info["parts"].items()}
    with open(os.path.join(WORLD, "RoadMeshes.luau"), "w", encoding="utf-8") as f:
        f.write("-- Generated by art/map/world_roads.py. Do not edit by hand.\n")
        f.write("-- Each road mesh's centre in world-local studs (Roblox frame), for WorldBuilder.\nreturn {\n")
        for name in sorted(parts):
            x, y, z = parts[name]
            f.write(f"\t{name} = Vector3.new({x}, {y}, {z}),\n")
        f.write("}\n")
    print(f"world roads: {len(objs)} meshes, {info['triangles']} triangles, {stats}")


if __name__ == "__main__":
    main()
