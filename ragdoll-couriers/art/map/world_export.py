"""Export the step 8 world (world_draft.py + every street_plan.py sheet) for the Studio greybox.

Writes src/map/World/: Terrain1..6.luau (an 8-stud height + material grid) and Plan.luau (roads with graded
heights, buildings, plazas, landmarks, hubs). src/map/WorldBuilder.luau builds it. Run from ragdoll-couriers/:

    python art/map/world_export.py

Studs: x east, z south, 0..6000 from the world's north-west corner (plan units x 0.75).
"""

import json
import math
import os
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

sys.path.insert(0, os.path.dirname(__file__))
import street_plan as sp  # noqa: E402
import world_draft as w  # noqa: E402

EXTENT = 6000
CELL = 8  # studs between terrain samples
N = EXTENT // CELL + 1  # 751 samples a side
HS = 215  # studs of height for draft height 1.0: the summit stands about 400 studs up
GRADE = 0.15  # steepest road (the map rule is 16%)
CLEAR = 12  # studs from water to the road on a bridge
STEP = 0.3  # studs two overlapping roads may differ by
HEADROOM = 22  # road top to road top where one crosses over another: a semi (16) under a 4-stud slab, and spare
SEA_FLOOR = -26
FLOOR_STUDS = 10
OUT = "src/map/World"
ALPHABET = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
MAT = {"grass": 0, "leafy": 1, "sand": 2, "sandstone": 3, "rock": 4, "snow": 5, "seabed": 6, "riverbed": 7,
       "meadow": 8, "deep": 9, "pebble": 10, "quay": 11, "wheat": 12, "earth": 13}  # 12, 13: farm fields  # 10, 11: river banks out of town and in it  # 8, 9: the open land's lighter and deeper greens (landscape())
ORDER = ["motorway", "avenue", "street", "quay", "lane", "cobble", "alley", "trail"]  # grading priority


def studs(p):
    return (p[0] * w.UNIT, p[1] * w.UNIT)


# ---------------------------------------------------------------- grids
def sample(arr, xs, zs):
    """Bilinear sample of a w.PX field at stud positions."""
    k = w.PX / EXTENT
    fx, fz = np.clip(xs * k, 0, w.PX - 1.001), np.clip(zs * k, 0, w.PX - 1.001)
    x0, z0 = fx.astype(int), fz.astype(int)
    tx, tz = fx - x0, fz - z0
    a, b = arr[z0, x0], arr[z0, x0 + 1]
    c, d = arr[z0 + 1, x0], arr[z0 + 1, x0 + 1]
    return (a * (1 - tx) + b * tx) * (1 - tz) + (c * (1 - tx) + d * tx) * tz


def blur(a, sigma):
    r = int(sigma * 3)
    k = np.exp(-np.arange(-r, r + 1) ** 2 / (2 * sigma * sigma))
    k /= k.sum()
    pad = np.pad(a, r, mode="edge")
    rows = np.array([np.convolve(row, k, mode="valid") for row in pad])
    return np.array([np.convolve(col, k, mode="valid") for col in rows.T]).T


class Grid:
    """Heights at grid points (studs), with bilinear lookup anywhere."""

    def __init__(self, h):
        self.h = h

    def at(self, x, z):
        fx, fz = min(max(x / CELL, 0), N - 1.001), min(max(z / CELL, 0), N - 1.001)
        i, j = int(fx), int(fz)
        tx, tz = fx - i, fz - j
        h = self.h
        return (h[j, i] * (1 - tx) + h[j, i + 1] * tx) * (1 - tz) + (h[j + 1, i] * (1 - tx) + h[j + 1, i + 1] * tx) * tz


def base_terrain(sheets, roads):
    F_ = w.FIELDS
    zs, xs = np.mgrid[0:N, 0:N].astype(np.float64) * CELL
    h = sample(F_["h"], xs, zs)
    land = sample(F_["land"], xs, zs)
    water = sample(F_["water"], xs, zs)
    shore = blur(land, 3)
    H = (3 + h * HS) * shore + SEA_FLOOR * (1 - shore)
    F = blur(H, 5)  # the smooth field roads, towns and rivers follow

    town = np.zeros((N, N))
    for s in sheets.values():
        cx, cy = studs(s["centre"])
        R = s["radius"] * w.UNIT
        for j in range(max(0, int((cy - R) / CELL)), min(N, int((cy + R) / CELL) + 1)):
            for i in range(max(0, int((cx - R) / CELL)), min(N, int((cx + R) / CELL) + 1)):
                if s["boundary"]((i * CELL / w.UNIT, j * CELL / w.UNIT)):
                    town[j, i] = 1
    tf = np.clip(blur(town, 3) * 1.5, 0, 1)
    Ft = blur(H, 14)  # towns sit on a much smoother field: gentle streets, no lumps under the buildings
    H = H * (1 - tf) + Ft * tf
    F = F * (1 - tf) + Ft * tf

    sea = land < 0.5
    wet = (water > 0.5) & ~sea
    ponds = np.zeros((N, N), bool)
    for pond in (w.LAKE, w.TARN):
        im = Image.new("L", (N, N), 0)
        ImageDraw.Draw(im).polygon([(x * w.UNIT / CELL, z * w.UNIT / CELL) for x, z in w.catmull(pond, closed=True)], fill=255)
        ponds |= np.asarray(im) > 0
    # out of town the river widens and narrows (pools and runs) instead of one even ribbon; town stretches keep the
    # width their quays were laid out for
    # ...and never within 60 studs of a road, so every bridge and road profile stays exactly as graded
    near_road = Image.new("L", (N, N), 0)
    for _, _, pts in roads:
        ImageDraw.Draw(near_road).line([(x / CELL, z / CELL) for x, z in pts], fill=255, width=round(120 / CELL))
    rural = (tf < 0.05) & ~(blur(ponds.astype(float), 3) > 0.02) & ~sea & (np.asarray(near_road) == 0)
    rural &= np.hypot(*np.gradient(F, CELL)) < 0.06  # lowland only: mountain streams stay in their gullies
    reach = blur((wet & ~ponds).astype(float), 2)
    wet = wet | (rural & (reach > 0.5 - 0.42 * np.clip(smooth_noise(420, 70), 0, 1)))
    H = np.where(wet, F - 12, H)  # rivers and lakes: bed 12 under the field, water to 4 under it
    # Lakes are flat: one water level, the bed 8 under it. Following the sloping field they stood as steps of voxel
    # water, and the dry-gully rule then turned the whole lake to rock. The lake sits on a mountainside (125 studs
    # of fall across it), so it fills to its contour like a real one: water only where the ground is under the
    # level, dry shore above it, and the low end dammed (the draft's dam and spillway).
    lake, shore, held = np.zeros((N, N), bool), np.zeros((N, N), bool), np.zeros((N, N), bool)
    for pond in (w.LAKE, w.TARN):
        im = Image.new("L", (N, N), 0)
        ImageDraw.Draw(im).polygon([(x * w.UNIT / CELL, z * w.UNIT / CELL) for x, z in w.catmull(pond, closed=True)], fill=255)
        mine = (np.asarray(im) > 0) & wet
        level = float(np.percentile(F[mine], 35))
        water = mine & (F < level + 6)
        H = np.where(water, level - 8, H)
        H = np.where(mine & ~water, F, H)
        dam = (blur(water.astype(float), 3) > 0.02) & ~water & ~sea
        H = np.where(dam, np.maximum(H, level + 1.5), H)
        lake |= water
        shore |= mine & ~water
        held |= dam
    # banks, by cells from the water (water stands at F - 4): in town a stone quay level with the street, its wall
    # straight down to the water; out of town a pebble shore a stud above the water, rising gently to the meadow
    flowing = wet & ~shore
    dist = np.where(flowing, 0, 99)
    grow = Image.fromarray(flowing.astype(np.uint8) * 255)
    for k in range(1, 4):
        grow = grow.filter(ImageFilter.MaxFilter(3))
        dist = np.where((np.asarray(grow) > 0) & (dist == 99), k, dist)
    bank = (dist > 0) & (dist < 99) & ~sea & ~held
    quay = bank & (dist == 1) & (tf > 0.5)
    slope_top = F - 3 + (dist - 1) * 2.5
    H = np.where(bank & ~(tf > 0.5) & (np.asarray(near_road) == 0), np.minimum(H, np.maximum(slope_top, F - 3)), H)
    near_wet = blur(wet.astype(float), 1.5) > 0.05  # the lip, exactly as before: banks stand above the water
    H = np.where(near_wet & ~wet & ~sea, np.maximum(H, F - 3), H)
    H = np.where(quay, F, H)
    H = np.where(~sea & ~wet, np.maximum(H, 1.5), H)  # no dry land under sea level

    mat = np.full((N, N), MAT["grass"])
    for name, key in (("forest", "leafy"), ("beach", "sand"), ("desert", "sandstone"), ("rock", "rock"), ("snow", "snow")):
        mat = np.where(sample(F_[name], xs, zs) > 0.5, MAT[key], mat)
    mat = np.where(tf > 0.5, MAT["grass"], mat)
    mat = np.where(sea, MAT["seabed"], mat)
    mat = np.where(wet & ~shore, MAT["riverbed"], mat)
    mat = np.where(bank & (dist == 1) & ~quay, MAT["pebble"], mat)
    mat = np.where(quay, MAT["quay"], mat)
    return H, F, mat, sea, wet, lake


def clear_of_roads(plazas, roads, squares):
    """Plazas, parks and yards were hand-drawn before the roads were re-curved (Ridge Hub's slab ran 15 studs onto
    High Street): cut each clear of every road and its pavement. A cut one goes out as triangles, since WorldBuilder
    fans each polygon from its first corner and a cut shape may be concave."""
    from shapely import LineString, Polygon, constrained_delaunay_triangles
    from shapely.ops import unary_union

    lanes = unary_union([LineString(list(zip(r["p"][0::3], r["p"][2::3]))).buffer(r["w"] / 2 + 5.5) for r in roads if len(r["p"]) >= 6]
                        + [Polygon(list(zip(s["p"][0::2], s["p"][1::2]))).buffer(5.5) for s in squares])
    out, cut = [], 0
    for q in plazas:
        poly = Polygon(list(zip(q["p"][0::2], q["p"][1::2])))
        if not poly.is_valid or not poly.intersects(lanes):
            out.append(q)
            continue
        cut += 1
        left = poly.difference(lanes).simplify(0.5)
        for piece in getattr(left, "geoms", [left]):
            if piece.geom_type != "Polygon" or piece.area < 40:
                continue
            for tri in constrained_delaunay_triangles(piece).geoms:
                out.append(dict(q, p=[round(v, 1) for c in tri.exterior.coords[:3] for v in c]))
    print(f"plazas cut clear of roads: {cut}")
    return out


# ---------------------------------------------------------------- roads
def collect_roads(sheets, gens):
    roads = []  # (name, kind, [stud points])
    names = [n for n in w.ROADS]
    for n, kind, line, _ in sp.world_roads(names):
        roads.append((n, kind, [studs(p) for p in sp.dense(line, 10)]))
    for n, line in w.BRIDGES:
        roads.append((n, "avenue", [studs(p) for p in sp.dense(line, 10)]))
    for sname, s in sheets.items():
        for n, kind, line, _ in gens[sname]["pieces"]:
            roads.append((f"{sname}: {n}", kind, [studs(p) for p in line]))
        for n, quay in s["quays"]:
            run = []
            for p in sp.dense(quay, 6):
                if s["boundary"](p):
                    run.append(studs(p))
                elif len(run) > 1:
                    roads.append((f"{sname}: {n}", "quay", run))
                    run = []
                else:
                    run = []
            if len(run) > 1:
                roads.append((f"{sname}: {n}", "quay", run))
    roads.sort(key=lambda r: ORDER.index(r[1]))
    return roads


def untangle(roads):
    """A lesser road drawn along a greater one (inside its width, running the same way) lay on top of it: two
    surfaces at almost the same height, with lips and flicker all along. Cut the lesser road out there; each cut
    end steps across onto the greater road, so it meets it as an ordinary T-junction."""
    from shapely import LineString, Point

    lines = [LineString(r[2]) if len(r[2]) > 1 else None for r in roads]
    rank = [(ORDER.index(r[1]), i) for i, r in enumerate(roads)]
    out = []
    for i, (name, kind, pts) in enumerate(roads):
        ha = sp.KINDS[kind][0] / 2
        inside = [None] * len(pts)  # the greater road's line this point lies along, if any
        for j, (_, kind2, pts2) in enumerate(roads):
            if j == i or lines[j] is None or lines[i] is None or rank[j] > rank[i]:
                continue
            hb = sp.KINDS[kind2][0] / 2
            lb = lines[j]
            if lb.distance(lines[i]) > hb + ha:
                continue
            for m, p in enumerate(pts):
                q = Point(p)
                if inside[m] is not None or lb.distance(q) >= hb + ha * 0.5:
                    continue
                a0, a1 = pts[max(m - 1, 0)], pts[min(m + 1, len(pts) - 1)]
                sb = lb.project(q)
                b0, b1 = lb.interpolate(max(sb - 2, 0)), lb.interpolate(min(sb + 2, lb.length))
                ax, az, bx, bz = a1[0] - a0[0], a1[1] - a0[1], b1.x - b0.x, b1.y - b0.y
                if abs(ax * bx + az * bz) > 0.85 * (math.hypot(ax, az) * math.hypot(bx, bz) or 1):
                    inside[m] = (lb, hb)
        # an end that starts on another road and runs on inside its surface (the east motorway started on the ring
        # and ran back along it, a 1.4-stud ledge): trim it back to where it leaves that surface
        for ends in (range(len(pts)), range(len(pts) - 1, -1, -1)):
            ends = list(ends)
            for j, (_, kind2, _) in enumerate(roads):
                if j == i or lines[j] is None or lines[j].distance(Point(pts[ends[0]])) > 1:
                    continue
                hb = sp.KINDS[kind2][0] / 2
                p0, p1 = pts[ends[0]], pts[ends[min(2, len(ends) - 1)]]
                lb = lines[j]
                sb = lb.project(Point(p0))
                b0, b1 = lb.interpolate(max(sb - 2, 0)), lb.interpolate(min(sb + 2, lb.length))
                ax, az, bx, bz = p1[0] - p0[0], p1[1] - p0[1], b1.x - b0.x, b1.y - b0.y
                if abs(ax * bx + az * bz) < 0.7 * (math.hypot(ax, az) * math.hypot(bx, bz) or 1):
                    continue  # an ordinary T: it leaves across the road
                for m in ends:
                    if lines[j].distance(Point(pts[m])) >= hb - 1:
                        break
                    inside[m] = inside[m] or (lines[j], hb)
        # only a real run along it counts: a road crossing at a shallow angle passes through in a few samples
        m = 0
        while m < len(pts):
            if inside[m] is None:
                m += 1
                continue
            e = m
            while e < len(pts) and inside[e] is not None:
                e += 1
            if e - m < 2:  # one sample: a crossing passing through, not a run along it
                for k in range(m, e):
                    inside[k] = None
            m = e

        def onto(p, hit):  # step across to a quarter of the way into the greater road
            lb, hb = hit
            c = lb.interpolate(lb.project(Point(p)))
            d = math.dist(p, (c.x, c.y)) or 1
            t = hb * 0.25 / d
            return (c.x + (p[0] - c.x) * t, c.y + (p[1] - c.y) * t)

        if not any(inside):
            out.append((name, kind, pts))
            continue
        run = []
        for m, p in enumerate(pts):
            if inside[m] is None:
                if not run and m > 0:
                    run.append(onto(pts[m - 1], inside[m - 1]))
                run.append(p)
            elif run:
                run.append(onto(p, inside[m]))
                if sum(math.dist(a, b) for a, b in zip(run, run[1:])) > 20:
                    out.append((name, kind, run))
                run = []
        if len(run) > 1 and sum(math.dist(a, b) for a, b in zip(run, run[1:])) > 20:
            out.append((name, kind, run))
        print(f"untangled {name} from the road it ran along")
    return out


def resample(pts, step=8.0):
    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        d = math.dist(a, b)
        for k in range(1, max(1, int(d / step)) + 1):
            t = k / max(1, int(d / step))
            out.append((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t))
    return out


def solve(r, a, lam):
    """Minimise sum a_i (h_i - r_i)^2 + lam * sum (h_i+1 - h_i)^2: a smooth profile near r (Thomas algorithm)."""
    n = len(r)
    diag = np.array(a, dtype=float) + lam * np.array([1 if i in (0, n - 1) else 2 for i in range(n)], dtype=float)
    rhs = np.array(a) * np.array(r)
    off = -lam
    c, d = np.zeros(n), np.zeros(n)
    c[0], d[0] = off / diag[0], rhs[0] / diag[0]
    for i in range(1, n):
        m = diag[i] - off * c[i - 1]
        c[i] = off / m
        d[i] = (rhs[i] - off * d[i - 1]) / m
    h = np.zeros(n)
    h[-1] = d[-1]
    for i in range(n - 2, -1, -1):
        h[i] = d[i] - c[i] * h[i + 1]
    return h


def limit(h, pts, fixed, iters=3000):
    """Hold the profile to GRADE: neighbours too far apart in height move toward each other (a pinned end stays
    put), so a hill becomes a cutting and a dip an embankment."""
    h = np.array(h, dtype=float)
    ds = np.array([max(1e-3, math.dist(a, b)) for a, b in zip(pts, pts[1:])])
    free = ~np.array(fixed)
    for _ in range(iters):
        d = h[1:] - h[:-1]
        ex = np.abs(d) - GRADE * ds
        if ex.max() <= 0.01:
            break
        ex = np.clip(ex, 0, None) * np.sign(d)
        fa, fb = free[:-1], free[1:]
        share_a = np.where(fa & fb, 0.5, np.where(fa, 1.0, 0.0))
        share_b = np.where(fa & fb, 0.5, np.where(fb, 1.0, 0.0))
        move = np.zeros_like(h)
        np.add.at(move, np.arange(len(d)), ex * share_a * 0.5)
        np.add.at(move, np.arange(1, len(h)), -ex * share_b * 0.5)
        h += move / deg  # averaged per point: summed corrections overshoot where many links meet
    return h


LOW_CROSSINGS = []
# roads raised clear of what they cross: name -> (middle x, z in studs, studs above the ground, flat radius, reach)
LIFTS = {"hubtown flyover": ((3500, 3810), 32.0, 70.0, 380.0)}


def lift_at(name, x, z):
    if name not in LIFTS:
        return 0.0
    (cx, cz), height, flat, reach = LIFTS[name]
    d = math.dist((x, z), (cx, cz))
    if d <= flat:
        return height
    return height * 0.5 * (1 + math.cos(math.pi * (d - flat) / (reach - flat))) if d < reach else 0.0



def grade_roads(roads, Fg, sea, wet, iters=30000):
    """Height profiles for the whole network at once. Each road starts as a smooth profile near the field (humped
    over water so boats pass under); then every junction is held level and every segment to GRADE, all roads
    together, so a conflict spreads into the roads either side instead of leaving a step."""
    starts, lines, profile = [], [], []
    for name, kind, pts in roads:
        pts = resample(pts)
        r, a = [], []
        for x, z in pts:
            i, j = min(N - 1, int(round(x / CELL))), min(N - 1, int(round(z / CELL)))
            f = Fg.at(x, z)
            if sea[j, i]:
                r.append(float(CLEAR))  # causeway and piers over the sea
                a.append(6.0)
            elif wet[j, i]:
                r.append(f - 4 + CLEAR)  # bridges over the river
                a.append(6.0)
            else:
                up = lift_at(name, x, z)
                r.append(f + up)
                a.append(8.0 if up else 1.0)
        starts.append(len(profile))
        lines.append(pts)
        profile.extend(solve(r, a, 40.0))
    h = np.array(profile)
    xz = [p for pts in lines for p in pts]
    owner = [k for k, pts in enumerate(lines) for _ in pts]

    ea, eb, lim = [], [], []
    for k, pts in enumerate(lines):
        s0 = starts[k]
        for i in range(len(pts) - 1):
            ea.append(s0 + i)
            eb.append(s0 + i + 1)
            lim.append(GRADE * math.dist(pts[i], pts[i + 1]))
        if len(pts) > 3 and math.dist(pts[0], pts[-1]) < 1:
            ea.append(s0)
            eb.append(s0 + len(pts) - 1)
            lim.append(0.05)
    hashed = {}
    for idx, (x, z) in enumerate(xz):
        hashed.setdefault((int(x // 24), int(z // 24)), []).append(idx)
    junctions = 0
    for idx, (x, z) in enumerate(xz):
        k = owner[idx]
        wd = sp.KINDS[roads[k][1]][0]  # quays too: they meet streets at junctions (bridges clear by HEADROOM)
        best = {}
        for ci in range(int(x // 24) - 2, int(x // 24) + 3):
            for cj in range(int(z // 24) - 2, int(z // 24) + 3):
                for o in hashed.get((ci, cj), ()):
                    ko = owner[o]
                    if ko == k:
                        continue
                    d = math.dist((x, z), xz[o])
                    if d < (wd + sp.KINDS[roads[ko][1]][0]) / 2 and abs(h[o] - h[idx]) < HEADROOM and d < best.get(ko, (1e9,))[0]:
                        best[ko] = (d, o)
        for ko, (d, o) in best.items():
            # every point on another road's surface holds level with its nearest point there, not just one pair
            ea.append(idx)
            eb.append(o)
            lim.append(STEP + 0.005 * d)  # 0.03 per stud let roads 35 apart sit a stud off: a ledge where they overlap
            junctions += 1
    ea, eb, lim = np.array(ea), np.array(eb), np.array(lim)
    deg = np.maximum(np.bincount(np.concatenate([ea, eb]), minlength=len(h)), 1)
    for it in range(iters):
        d = h[eb] - h[ea]
        ex = np.abs(d) - lim
        worst = ex.max()
        if worst <= 0.02:
            break
        ex = np.clip(ex, 0, None) * np.sign(d)
        move = np.zeros_like(h)
        np.add.at(move, ea, ex * 0.5)
        np.add.at(move, eb, -ex * 0.5)
        h += move / deg  # averaged per point: summed corrections overshoot where many links meet
    print(f"graded {len(h)} road points, {junctions} junction links, {it + 1} passes, worst excess {worst:.2f} studs")
    # crossings that are neither level nor clear: a ledge across the road (a semi stopped dead at one)
    low = {}
    for idx, (x, z) in enumerate(xz):
        k = owner[idx]
        if roads[k][1] == "quay":
            continue
        best = {}
        for ci in range(int(x // 24) - 2, int(x // 24) + 3):
            for cj in range(int(z // 24) - 2, int(z // 24) + 3):
                for o in hashed.get((ci, cj), ()):
                    ko = owner[o]
                    if ko == k or roads[ko][1] == "quay":
                        continue
                    d = math.dist((x, z), xz[o])
                    if d < (sp.KINDS[roads[k][1]][0] + sp.KINDS[roads[ko][1]][0]) / 2 and d < best.get(ko, (1e9,))[0]:
                        best[ko] = (d, o)
        for ko, (d, o) in best.items():
            dh = abs(h[o] - h[idx])
            if dh - 0.03 * d > STEP + 0.7 and dh < HEADROOM:
                key = tuple(sorted((roads[k][0], roads[ko][0])))
                low[key] = max(low.get(key, 0), round(float(dh), 1))
    LOW_CROSSINGS[:] = sorted(low.items())
    graded = []
    for k, (name, kind, _) in enumerate(roads):
        pts = lines[k]
        seg = h[starts[k]:starts[k] + len(pts)]
        graded.append(dict(name=name, kind=kind, width=sp.KINDS[kind][0], line=[(x, float(y), z) for (x, z), y in zip(pts, seg)]))
    return graded


def max_grade(line, window=24.0):
    worst, j = 0.0, 0
    for i in range(len(line)):
        while j < len(line) - 1 and math.dist((line[i][0], line[i][2]), (line[j][0], line[j][2])) < window:
            j += 1
        run = math.dist((line[i][0], line[i][2]), (line[j][0], line[j][2]))
        if run >= window * 0.9:
            worst = max(worst, abs(line[j][1] - line[i][1]) / run)
    return worst


def simplify3(line, eps=0.5):
    if len(line) < 3:
        return line
    a, b = np.array(line[0]), np.array(line[-1])
    ab = b - a
    L2 = float(ab @ ab) or 1e-9
    best, bi = 0.0, 0
    for i in range(1, len(line) - 1):
        p = np.array(line[i])
        t = max(0.0, min(1.0, float((p - a) @ ab) / L2))
        d = float(np.linalg.norm(p - (a + ab * t)))
        if d > best:
            best, bi = d, i
    if best < eps:
        return [line[0], line[-1]]
    return simplify3(line[: bi + 1], eps)[:-1] + simplify3(line[bi:], eps)


BANK = 0.6  # cutting and embankment slope (rise per stud out): about 31 degrees
SHELF = 10  # studs of level ground each side of the road (pavement, verge)


def carve(H, graded, wet, sea):
    """Shape the ground to every road: level 1 stud under it out to SHELF past the edge, then banks at BANK up
    to the hillside (cuttings) or down to the land (embankments). Fills first, then cuts, so a road under another
    is never buried. Open water is left alone (bridges)."""
    open_water = wet | sea
    H = H.copy()
    reach = 80
    segs = []
    lifted = []  # segments of a raised road standing well clear of the ground: a viaduct, no embankment under it
    for r in graded:
        half = r["width"] / 2 + SHELF
        for (x1, y1, z1), (x2, y2, z2) in zip(r["line"], r["line"][1:]):
            segs.append((x1, y1, z1, x2, y2, z2, half))
            i, j = min(N - 1, int(round((x1 + x2) / 2 / CELL))), min(N - 1, int(round((z1 + z2) / 2 / CELL)))
            lifted.append(r.get("name") in LIFTS and (y1 + y2) / 2 - H[j, i] > 6)

    def field(x1, y1, z1, x2, y2, z2, half):
        i0, i1 = max(0, int((min(x1, x2) - half - reach) // CELL)), min(N - 1, int((max(x1, x2) + half + reach) // CELL) + 1)
        j0, j1 = max(0, int((min(z1, z2) - half - reach) // CELL)), min(N - 1, int((max(z1, z2) + half + reach) // CELL) + 1)
        xs = np.arange(i0, i1 + 1) * CELL
        zs = np.arange(j0, j1 + 1) * CELL
        gx, gz = np.meshgrid(xs, zs)
        dx, dz = x2 - x1, z2 - z1
        ln2 = dx * dx + dz * dz or 1e-9
        t = np.clip(((gx - x1) * dx + (gz - z1) * dz) / ln2, 0, 1)
        d = np.hypot(gx - (x1 + t * dx), gz - (z1 + t * dz))
        y = y1 + (y2 - y1) * t - 1.0  # just under the pavement and verge; the builder clears deeper under the road
        return (slice(j0, j1 + 1), slice(i0, i1 + 1)), np.maximum(0, d - half) * BANK, y, d

    for seg, up in zip(segs, lifted):  # embankments
        if up:
            continue
        sl, out, y, d = field(*seg)
        H[sl] = np.where((d < seg[6] + 40) & ~open_water[sl], np.maximum(H[sl], y - out), H[sl])
    for seg in segs:  # cuttings and the level shelf
        sl, out, y, d = field(*seg)
        H[sl] = np.where((d < seg[6] + reach) & ~open_water[sl], np.minimum(H[sl], y + out), H[sl])
    return H


# ---------------------------------------------------------------- road ends
# Every road end that met nothing (tools/roadcheck/ends.py lists them). Done after grading and by hand, so the rest of
# the map keeps its heights. Ends are (road name, 0 start | 1 end), points in studs.
TRIMS = [  # a stub poking past its last junction: cut back to the road it crosses
    ("downtown: Market Avenue", 1, "downtown: Hub Boulevard"),
]
JOINS = [  # carried on, through these points, onto the middle of that road
    ("downtown: South Street", 1, [], "downtown: North Quay"),
    ("pinecrest: Pine Row", 1, [(4665, 2510), (4655, 2519)], "pinecrest: Sawmill Lane"),
    ("port_city: Net Lane", 1, [(1917, 3440), (1920, 3452)], "port_city: Harbour Quay"),
    ("port_city: Chandler Street", 1, [], "port_city: Harbour Quay"),
]
DROPS = [  # a road with an end here: a 40-stud scrap of quay off Dock Road, and a stub laid along the quay's edge
    ("port_city: Dock Quay", (2327, 3502)), ("port_city: Net Lane east", (2092, 3411)),
]
# open squares the lanes run into: name, middle, reach, island (round a landmark: half width, half length, facing)
SQUARES = [
    ("Clock Square", (2439, 2550), 36, (10.4, 10.4, (-0.884, -0.467))),
    ("Market Place", (2259.5, 2673.5), 40, (14, 18, (0.829, 0.559))),
    ("Church Close", (2269, 2504), 22, None),
    ("Well Square", (2402, 2700), 22, None),
]
CLOSES = [  # a turning circle at the end: road, end, radius, studs its middle sits back from the end
    ("downtown: Wharf Street", 1, 22, 14), ("downtown: Lantern Street", 1, 24),
    ("downtown: South Quay", 0, 21, 24), ("downtown: South Quay", 1, 21, 12),
    ("port_city: Harbour Quay", 0, 21), ("port_city: Harbour Quay", 1, 24), ("port_city: Dock Quay", 1, 24),
    ("port_city: Dock Road", 1, 30),
    ("suburbs: Rowan Close", 1, 22), ("suburbs: Hazel Close", 1, 22), ("dust_creek: Ranch Road", 1, 24),
    ("gullhaven: Harbour Street", 1, 25), ("gullhaven: Cliff Lane", 1, 18),
    ("beach: Park Gate Road", 1, 24), ("beach: Sandy Lane", 1, 22),
]


def finish_ends(graded):
    """Apply TRIMS, JOINS and DROPS to the graded roads. Returns the squares and closes: [{name, at, r, y, island}]."""
    from shapely import LineString, Point

    for name, at in DROPS:
        hit = [r for r in graded if r["name"] == name and any(math.dist((q[0], q[2]), at) < 3 for q in (r["line"][0], r["line"][-1]))]
        assert len(hit) == 1, (name, len(hit))
        graded.remove(hit[0])

    def flat(r):
        return LineString([(x, z) for x, _, z in r["line"]])

    def pick(name, end, near=None):  # quays come in several runs under one name: the one whose end is loose
        hits = [r for r in graded if r["name"] == name]
        if len(hits) > 1:
            q = lambda r: r["line"][-1 if end else 0]  # noqa: E731
            hits = [max(hits, key=lambda r: min(flat(o).distance(Point(q(r)[0], q(r)[2])) for o in graded if o is not r))]
        assert hits, name
        return hits[0]

    def level(r, x, z):  # the height of road r's middle nearest this point, and that middle
        ln = r["line"]
        best = None
        for a, b in zip(ln, ln[1:]):
            dx, dz = b[0] - a[0], b[2] - a[2]
            t = max(0.0, min(1.0, ((x - a[0]) * dx + (z - a[2]) * dz) / (dx * dx + dz * dz or 1e-9)))
            q = tuple(a[i] + (b[i] - a[i]) * t for i in range(3))
            d = math.dist((q[0], q[2]), (x, z))
            if best is None or d < best[0]:
                best = (d, q)
        return best[1]

    for name, end, onto in TRIMS:
        r, o = pick(name, end), pick(onto, 0)
        ln = r["line"][::-1] if end else r["line"]  # the loose end first
        k = next(i for i in range(len(ln) - 1) if LineString([(q[0], q[2]) for q in ln[i : i + 2]]).crosses(flat(o)))
        c = LineString([(q[0], q[2]) for q in ln[k : k + 2]]).intersection(flat(o))
        ln = [level(o, c.x, c.y)] + ln[k + 1 :]
        r["line"] = ln[::-1] if end else ln
    for name, end, via, onto in JOINS:
        r, o = pick(name, end), pick(onto, 0)
        ln = r["line"] if end else r["line"][::-1]
        last = via[-1] if via else (ln[-1][0], ln[-1][2])
        goal = level(o, *last)
        pts = [(ln[-1][0], ln[-1][2]), *via, (goal[0], goal[2])]
        total = sum(math.dist(a, b) for a, b in zip(pts, pts[1:]))
        run, y0 = 0.0, ln[-1][1]
        assert abs(goal[1] - y0) < 0.16 * total, (name, "too steep to join", y0, goal[1], total)
        for a, b in zip(pts, pts[1:]):
            run += math.dist(a, b)
            ln = ln + [(b[0], y0 + (goal[1] - y0) * run / total, b[1])]
        r["line"] = ln if end else ln[::-1]
    out = []
    for name, at, reach, island in SQUARES:
        ys = [q[1] for r in graded for q in (r["line"][0], r["line"][-1]) if math.dist((q[0], q[2]), at) < reach + 6]
        assert len(ys) > 2, name
        out.append(dict(name=name, at=at, r=reach, y=sum(ys) / len(ys), island=island))
    for name, end, radius, *back in CLOSES:
        r = pick(name, end)
        line = flat(r)
        c = line.interpolate(line.length - sum(back) if end else sum(back))
        q = level(r, c.x, c.y)
        out.append(dict(name=name, at=(q[0], q[2]), r=radius, y=q[1], island=None))
    return out


def outline_squares(squares, roads, buildings):
    """Each square's or close's surface as an outline: its circle and the mouths of the roads ending in it, kept a
    pavement's width off every building, corners eased, its island cut out."""
    from shapely import LineString, Point, Polygon
    from shapely.ops import unary_union

    walls = [Polygon(list(zip(b["c"][0::2], b["c"][1::2]))) for b in buildings]
    out = []
    for s in squares:
        disc = Point(s["at"]).buffer(s["r"], quad_segs=10)
        near = unary_union([w for w in walls if w.distance(disc) < 8])
        mouths = []
        for r in roads:
            pts = list(zip(r["p"][0::3], r["p"][2::3]))
            for e in (pts, pts[::-1]):
                if Point(e[0]).distance(disc) < 6:
                    line = LineString(e)
                    mouths.append(LineString([line.interpolate(d) for d in range(0, 13, 2)] if line.length > 12 else e).buffer(r["w"] / 2, cap_style=2))
                    mouths.append(LineString([e[0], s["at"]]).buffer(r["w"] / 2 - 1) if e[0] != tuple(s["at"]) else disc.buffer(-s["r"] / 2))
        assert mouths, s["name"]
        shape = unary_union([disc, *mouths]).difference(near.buffer(5.5, join_style=2))
        shape = shape.buffer(-3).buffer(3)  # no slivers between a wall and a lane
        shape = unary_union([shape, *mouths[0::2]]).buffer(4).buffer(-4)  # ease the corners between lanes
        if shape.geom_type != "Polygon":
            shape = max(shape.geoms, key=lambda g: g.area)
        shape = Polygon(shape.exterior)
        if s["island"]:
            hw, hl, (fx, fz) = s["island"]
            rx, rz = -fz, fx
            cx, cz = s["at"]
            shape = shape.difference(Polygon([(cx + rx * a + fx * b, cz + rz * a + fz * b) for a, b in ((hw, hl), (hw, -hl), (-hw, -hl), (-hw, hl))]).buffer(1.5, quad_segs=3))
            assert shape.geom_type == "Polygon" and len(shape.interiors) == 1, (s["name"], "the island touches the edge")
        shape = shape.simplify(0.15)
        out.append(dict(n=s["name"], y=round(s["y"], 1), p=[round(v, 1) for q in shape.exterior.coords[:-1] for v in q],
                        holes=[[round(v, 1) for q in h.coords[:-1] for v in q] for h in shape.interiors]))
    return out


# ---------------------------------------------------------------- export
def smooth_noise(wavelength, seed):
    """Zero-centred noise in [-1, 1] with features about `wavelength` studs across, on the terrain grid."""
    k = max(2, int(EXTENT / wavelength) + 2)
    g = np.random.default_rng(seed).random((k, k)).astype(np.float32)
    im = Image.fromarray(g, "F").resize((N, N), Image.BICUBIC)
    return np.clip(np.asarray(im) * 2 - 1, -1, 1)


RELIEF = ((600, 24), (200, 7))  # (wavelength, amplitude) studs: rolling meadows, then hummocks on them
NEAR, FAR = 70, 160  # studs from anything made where the relief starts, and where it's full


FIELD = 150  # studs between farm field centres
CROPS = (("wheat", 0.22), ("earth", 0.16), ("rows", 0.2), ("pasture", 0.24), ("orchard", 0.11), ("flowers", 0.07))
FIELDS_OUT = "art/export/world_fields.npz"  # field ids, crops and ponds for world_scenery.py


def clearance(roads, footprints, landmarks, wet, sea, pad):
    """True on cells at least `pad` studs from every road, building, plaza, set piece and the water."""
    occ = Image.new("L", (N, N), 0)
    d = ImageDraw.Draw(occ)
    for r in roads:
        p = r["p"]
        d.line([(p[i] / CELL, p[i + 2] / CELL) for i in range(0, len(p), 3)], fill=255, width=max(1, round((r["w"] + 2 * pad) / CELL)))
    for c in footprints:
        pts = [(c[i] / CELL, c[i + 1] / CELL) for i in range(0, len(c), 2)]
        d.polygon(pts, fill=255)
        d.line(pts + pts[:1], fill=255, width=round(2 * pad / CELL))
    for l in landmarks:
        x, _, z = l["p"]
        rr = (l["r"] + pad) / CELL
        d.ellipse([x / CELL - rr, z / CELL - rr, x / CELL + rr, z / CELL + rr], fill=255)
    near_water = blur((wet | sea).astype(float), pad / CELL / 2) > 0.02
    return (np.asarray(occ) == 0) & ~near_water & ~sea & ~wet


def farm_fields(ok, rng):
    """Voronoi fields on a jittered grid, kept where most of a field is farmable. Returns (field id per cell, 0 = none;
    crop name per id; stripe angle per id)."""
    k = FIELD / CELL
    g = int(N / k) + 2
    sx = (np.arange(g)[None, :] + 0.15 + 0.7 * rng.random((g, g))) * k
    sz = (np.arange(g)[:, None] + 0.15 + 0.7 * rng.random((g, g))) * k
    jj, ii = np.mgrid[0:N, 0:N]
    ci, cj = (ii / k).astype(int), (jj / k).astype(int)
    best, owner = np.full((N, N), 1e9), np.zeros((N, N), int)
    for dj in (-1, 0, 1):
        for di in (-1, 0, 1):
            a, b = np.clip(cj + dj, 0, g - 1), np.clip(ci + di, 0, g - 1)
            dd = (sx[a, b] - ii) ** 2 + (sz[a, b] - jj) ** 2
            closer = dd < best
            best, owner = np.where(closer, dd, best), np.where(closer, a * g + b + 1, owner)
    share = np.bincount(owner[ok], minlength=g * g + 1) / np.maximum(np.bincount(owner.ravel(), minlength=g * g + 1), 1)
    ids = np.where(ok & (share[owner] > 0.55), owner, 0)
    names, weights = zip(*CROPS)
    crop = {int(f): str(rng.choice(names, p=np.array(weights) / sum(weights))) for f in np.unique(ids) if f}
    angle = {f: float(rng.choice((0, 45, 90, 135)) + rng.uniform(-12, 12)) for f in crop}
    return ids, crop, angle


def ponds_in(H, free, mat, rng, count=16):
    """Small ponds on near-level open ground: one water level, the ground easing down to it. Each pond works in a
    window around it: (x, z, r, level, (j0, j1, i0, i1), inside, studs past the edge)."""
    out = []
    W = 14  # cells either side: 50-stud ponds and a 40-stud bowl fit
    gz, gx = np.gradient(H, CELL)
    level_ground = np.hypot(gx, gz) < 0.05
    cand = np.argwhere((free >= 0.99) & np.isin(mat, (0, 8, 9)) & level_ground)
    rng.shuffle(cand)
    for j, i in cand:
        if len(out) >= count:
            break
        x, z = i * CELL, j * CELL
        if any(math.dist((x, z), (p[0], p[1])) < 450 for p in out) or not (W <= j < N - W and W <= i < N - W):
            continue
        if free[j - 10 : j + 11, i - 10 : i + 11].min() < 0.99:
            continue
        r = rng.uniform(26, 50)
        jj, ii = np.mgrid[j - W : j + W + 1, i - W : i + W + 1]
        ang = np.arctan2(jj - j, ii - i)
        edge = r * (1 + 0.22 * np.sin(3 * ang + rng.uniform(0, 6)) + 0.12 * np.sin(5 * ang + rng.uniform(0, 6)))
        past = np.hypot(ii - i, jj - j) * CELL - edge
        hw = H[j - W : j + W + 1, i - W : i + W + 1]
        ring = (past >= 0) & (past < 2 * CELL)
        level = float(hw[ring].min()) - 0.5
        if level < 4 or hw[ring].max() - level > 9:
            continue  # only on near-level ground: on a slope the uphill side was a cut wall
        out.append((x, z, r, level, (j - W, j + W + 1, i - W, i + W + 1), past < 0, past))
    return out


def landscape(H, mat, sea, wet, roads, footprints, landmarks):
    """The open land (vault/Plans/Landscape Plan.md): rolling relief, meadow greens, farm fields with hedgerow strips,
    golden dry grass on sunny slopes, wildflowers, and ponds. Nothing within NEAR studs of a road, building, plaza,
    set piece or water moves, and fields keep FARM_PAD clear of them, so road meshes, verges and everything placed stay
    where they are."""
    rng = np.random.default_rng(91)
    free = clearance(roads, footprints, landmarks, wet, sea, NEAR).astype(float)
    free = np.clip(blur(free, (FAR - NEAR) / CELL / 3) * 2 - 1, 0, 1) * free  # 0 at NEAR, 1 by about FAR
    gz, gx = np.gradient(H, CELL)
    flat = np.hypot(gx, gz) < 0.07
    farm_ok = clearance(roads, footprints, landmarks, wet, sea, 26) & flat & (H < 80) & (mat == 0)
    farm_ok &= smooth_noise(900, 80) > 0.1  # farm country and wild country, in big swathes
    ids, crop, angle = farm_fields(farm_ok, rng)
    farm = ids > 0
    soft = blur(farm.astype(float), 2)
    green = np.isin(mat, (0, 1))
    relief = sum(a * smooth_noise(wl, 40 + k) for k, (wl, a) in enumerate(RELIEF))
    H = np.where(green, H + relief * free * (1 - 0.65 * soft), H)  # fields roll gently, not like the open hills
    H = np.where(free > 0, np.maximum(H, 1.5), H)  # only where the relief moved it: road cuttings stay as carved

    # fields: a hedgerow strip on every boundary, crops inside
    border = farm & ((ids != np.roll(ids, 1, 0)) | (ids != np.roll(ids, 1, 1)) | (ids != np.roll(ids, -1, 0)) | (ids != np.roll(ids, -1, 1)))
    jj, ii = np.mgrid[0:N, 0:N]
    for f, c in crop.items():
        cells = (ids == f) & ~border
        t = math.radians(angle[f])
        stripe = (np.floor((ii * math.cos(t) + jj * math.sin(t)) * CELL / 16) % 2) == 0  # 2 cells: 1 blurs to a smudge
        if c == "wheat":
            mat = np.where(cells, MAT["wheat"], mat)
        elif c == "earth":
            mat = np.where(cells, MAT["earth"], mat)
        elif c == "rows":  # green rows on brown soil: two greens read as one in Studio's light
            mat = np.where(cells, np.where(stripe, MAT["deep"], MAT["earth"]), mat)
        elif c == "orchard":
            mat = np.where(cells, MAT["meadow"], mat)
        elif c == "flowers":
            mat = np.where(cells, np.where(stripe, MAT["wheat"], MAT["meadow"]), mat)
    mat = np.where(border, MAT["deep"], mat)

    patch = smooth_noise(300, 50) + relief / 40  # crests are a little lighter
    open_grass = (mat == 0) & (free > 0.3) & ~farm
    mat = np.where(open_grass & (patch > 0.3), MAT["meadow"], mat)
    mat = np.where(open_grass & (patch < -0.35), MAT["deep"], mat)
    # golden dry grass on the high, sun-facing slopes
    gz, gx = np.gradient(H, CELL)
    sunny = (gz < -0.04) & (H > 40) & (smooth_noise(350, 52) > -0.1)
    mat = np.where(np.isin(mat, (0, 8, 9)) & (free > 0.5) & ~farm & sunny, MAT["sandstone"], mat)
    # wildflowers: buttercup flecks in some meadows
    fleck = (smooth_noise(260, 53) > 0.35) & (rng.random((N, N)) < 0.22)
    mat = np.where(np.isin(mat, (0, 8)) & (free > 0.5) & ~farm & fleck, MAT["wheat"], mat)

    ponds = ponds_in(H, free * ~farm, mat, rng)
    for x, z, r, level, (j0, j1, i0, i1), inside, past in ponds:
        hw, mw = H[j0:j1, i0:i1], mat[j0:j1, i0:i1]  # views: writes land in H and mat
        hw[inside] = level - 8
        mw[inside] = MAT["riverbed"]
        bowl = (past >= 0) & (past < 40)  # the ground eases down to the water over 40 studs
        hw[bowl] = np.minimum(hw[bowl], level + 0.8 + past[bowl] * 0.2)
        shore = (past >= 0) & (past < 2 * CELL)
        mw[shore] = np.where(rng.random(shore.sum()) < 0.5, MAT["pebble"], MAT["grass"])
    np.savez_compressed(FIELDS_OUT, ids=ids.astype(np.uint16), crop_ids=np.array(list(crop), int),
                        crop_names=np.array(list(crop.values())), angles=np.array([angle[f] for f in crop]),
                        ponds=np.array([(x, z, r, level) for x, z, r, level, _, _, _ in ponds]))
    print(f"landscape: {len(crop)} fields ({', '.join(f'{n} {list(crop.values()).count(n)}' for n, _ in CROPS)}), {len(ponds)} ponds")
    return H, mat


def encode_rows(H, mat):
    rows = []
    for j in range(N):
        v = np.clip(np.round((H[j] + 100) * 2), 0, 16383).astype(int) * 16 + mat[j]
        rows.append("".join(ALPHABET[x >> 12] + ALPHABET[(x >> 6) & 63] + ALPHABET[x & 63] for x in v))
    return rows


def main():
    _, _, land = w.terrain()
    sheets = sp.all_sheets()
    gens = {}
    for name, s in sheets.items():
        g = sp.generate(s, land)
        gens[name] = g
    roads = untangle(collect_roads(sheets, gens))
    # a lifted road (LIFTS) is left out of everything before the landscape and carved in after it: those steps draw
    # from one random sequence, and a new road anywhere reshuffled every field and pond on the map
    H, F, mat, sea, wet, lake = base_terrain(sheets, [r for r in roads if r[0] not in LIFTS])
    Fg0 = Grid(F)
    graded = grade_roads(roads, Fg0, sea, wet)
    squares = finish_ends(graded)
    H = carve(H, [g for g in graded if g["name"] not in LIFTS] + [dict(width=2 * s["r"], line=[(s["at"][0], s["y"], s["at"][1])] * 2) for s in squares], wet, sea)
    # steep faces show rock: snow or grass on a steep bank renders as a sheer icy or green wall
    gz_, gx_ = np.gradient(H, CELL)
    steep = np.hypot(gx_, gz_) > 0.55
    mat = np.where(steep & np.isin(mat, (0, 1, 5)), 4, mat)
    # streams down steep ground can't hold voxel water (it stands up as a wall): a dry rocky gully there
    fz_, fx_ = np.gradient(F, CELL)
    mat = np.where((mat == 7) & (np.hypot(fx_, fz_) > 0.15) & ~lake, 4, mat)
    ground = Grid(H)

    # buildings: every sheet's, minus any that overlaps a road or an earlier sheet's building
    occ = Image.new("L", (EXTENT // 2, EXTENT // 2), 0)
    od = ImageDraw.Draw(occ)
    for r in graded:
        od.line([(x / 2, z / 2) for x, _, z in r["line"]], fill=255, width=max(1, int(r["width"] / 2)))
    buildings, dropped, doors = [], 0, 0
    rng = random.Random(8)
    for name, s in sheets.items():
        col = s["colour"]
        for b, has_door in [(b, True) for b in gens[name]["buildings"]] + [(b, False) for b in gens[name]["backs"]]:
            c4 = [studs(p) for p in b["corners"]]
            px = [(x / 2, z / 2) for x, z in c4]
            bb = (int(min(x for x, _ in px)), int(min(z for _, z in px)), int(max(x for x, _ in px)) + 2, int(max(z for _, z in px)) + 2)
            test = Image.new("L", (bb[2] - bb[0], bb[3] - bb[1]), 0)
            ImageDraw.Draw(test).polygon([(x - bb[0], z - bb[1]) for x, z in px], fill=255)
            here = np.asarray(occ.crop(bb)) > 0
            mine = np.asarray(test) > 0
            if np.count_nonzero(here & mine) > 2:
                dropped += 1
                continue
            od.polygon([(x / 2, z / 2) for x, z in c4], fill=255)
            hs = [ground.at(x, z) for x, z in c4]
            base_y = min(hs) - 1
            tall = b["floors"] * FLOOR_STUDS + (max(hs) - min(hs)) + 1
            colour = (190, 176, 150) if b.get("warehouse") else tuple(max(0, v - rng.randint(0, 18)) for v in col)
            item = dict(c=[round(v, 1) for p in c4 for v in p], y=round(base_y, 1), h=round(tall, 1),
                        col="%02x%02x%02x" % colour, f=b["floors"], s=name)
            if has_door and "door" in b:
                dx, dz = studs(b["door"])
                item["door"] = [round(dx, 1), round(ground.at(dx, dz), 1), round(dz, 1)]
                doors += 1
            buildings.append(item)

    plazas, landmarks, hubs = [], [], []
    for name, s in sheets.items():
        for pname, poly, col in s["plazas"]:
            ps = [studs(p) for p in poly]
            y = sum(ground.at(x, z) for x, z in ps) / len(ps) + 0.3
            plazas.append(dict(n=pname, p=[round(v, 1) for q in ps for v in q], y=round(y, 1), col="%02x%02x%02x" % col))
            if pname.endswith("Hub"):
                cx, cz = sum(x for x, _ in ps) / len(ps), sum(z for _, z in ps) / len(ps)
                hubs.append(dict(n=pname, p=[round(cx, 1), round(y + 3, 1), round(cz, 1)]))
        for pname, poly in s["parks"]:
            if poly:
                ps = [studs(p) for p in poly]
                y = sum(ground.at(x, z) for x, z in ps) / len(ps) + 0.3
                plazas.append(dict(n=pname, p=[round(v, 1) for q in ps for v in q], y=round(y, 1), col="78b064"))
        for poly in s.get("yards", []):
            ps = [studs(p) for p in poly]
            y = sum(ground.at(x, z) for x, z in ps) / len(ps) + 0.3
            plazas.append(dict(n="Container yard", p=[round(v, 1) for q in ps for v in q], y=round(y, 1), col="aaa596"))
        for lname, p, shape, r in s["landmarks"]:
            x, z = studs(p)
            landmarks.append(dict(n=lname, k=shape, p=[round(x, 1), round(ground.at(x, z), 1), round(z, 1)], r=round(r * w.UNIT, 1)))

    report, cuts = [], []
    for r in graded:
        g = max_grade(r["line"])
        if g > 0.16:
            report.append((r["name"], r["kind"], round(g * 100)))
        deep = max(abs(y - Fg0.at(x, z)) for x, y, z in r["line"])
        if deep > 30:
            cuts.append((r["name"], round(deep)))
    # a closed loop's two ends meet at its first point: put that seam as far from every other road as it gets
    # (on the ring it sat in a junction, which then took the ring for a road ending there)
    for r in graded:
        ln = r["line"]
        if len(ln) > 3 and math.dist((ln[0][0], ln[0][2]), (ln[-1][0], ln[-1][2])) < 1:
            others = [(q[0], q[2]) for o in graded if o is not r for q in o["line"][::2]]
            far = max(range(len(ln) - 1), key=lambda i: min((ln[i][0] - x) ** 2 + (ln[i][2] - z) ** 2 for x, z in others))
            r["line"] = ln[far:-1] + ln[:far] + [ln[far]]
    out_roads = [dict(n=r["name"], k=r["kind"], w=r["width"], p=[round(v, 1) for q in simplify3(r["line"], 0.15) for v in q], **({"lift": 1} if r["name"] in LIFTS else {})) for r in graded]

    squares = outline_squares(squares, out_roads, buildings)
    plazas = clear_of_roads(plazas, out_roads, squares)

    H, mat = landscape(H, mat, sea, wet, [r for r in out_roads if r["n"] not in LIFTS], [b["c"] for b in buildings] + [p["p"] for p in plazas] + [q["p"] for q in squares], landmarks)
    lifted = [g for g in graded if g["name"] in LIFTS]
    if lifted:
        H = carve(H, lifted, wet, sea)
        # no crops or hedges on its banks: grass within 40 studs of its edge
        lane = Image.new("L", (N, N), 0)
        for g in lifted:
            ImageDraw.Draw(lane).line([(x / CELL, z / CELL) for x, _, z in g["line"]], fill=255, width=int((g["width"] + 80) / CELL))
        near = np.asarray(lane) > 0
        mat = np.where(near & np.isin(mat, (MAT["wheat"], MAT["earth"], MAT["deep"], MAT["meadow"])), MAT["grass"], mat)
    os.makedirs(OUT, exist_ok=True)
    rows = encode_rows(H, mat)
    per = math.ceil(N / 6)
    header = "-- Generated by art/map/world_export.py. Do not edit by hand.\n"
    for part in range(6):
        chunk = rows[part * per:(part + 1) * per]
        with open(f"{OUT}/Terrain{part + 1}.luau", "w", encoding="utf-8") as f:
            f.write(header + "return {\n" + "".join(f'\t"{r}",\n' for r in chunk) + "}\n")
    plan = dict(extent=EXTENT, cell=CELL, n=N, rowsPerModule=per, floor=FLOOR_STUDS, roads=out_roads, squares=squares,
                buildings=buildings, plazas=plazas, landmarks=landmarks, hubs=hubs)
    with open(f"{OUT}/Plan.luau", "w", encoding="utf-8") as f:
        f.write(header + "return [==[" + json.dumps(plan, separators=(",", ":")) + "]==]\n")
    with open("art/map/world_report.json", "w", encoding="utf-8") as f:
        json.dump(dict(roads=len(out_roads), buildings=len(buildings), doors=doors, dropped=dropped, steep=report, cuts=cuts, low_crossings=[[a, b, dh] for (a, b), dh in LOW_CROSSINGS],
                       hubs=hubs), f, indent=1)
    print(f"roads {len(out_roads)} ({sum(len(r['p']) // 3 for r in out_roads)} points), buildings {len(buildings)} "
          f"({doors} doors, {dropped} dropped as overlaps), plazas {len(plazas)}, landmarks {len(landmarks)}")
    print("steeper than 16%:", report)
    print("cut or fill deeper than 30 studs:", cuts)
    print("crossings neither level nor clear:", LOW_CROSSINGS)
    print("height range", round(float(H.min())), round(float(H.max())))


if __name__ == "__main__":
    main()
