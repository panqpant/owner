"""Set pieces for the 6,000-stud world (build order item 4), district by district. Downtown: Parcel Tower, the
spiral car park you can drive up, the elevated monorail loop (ride along the top of the beam) with its three
stations, and the subway entrances.

Run (Blender 5.3):  blender -b -P art/map/world_landmarks.py -- downtown [--preview]
Writes art/export/world_landmarks_<sheet>.fbx and src/map/World/<Sheet>Landmarks.luau: mesh centres, invisible
collision boxes (centre, size, facing) and the plan landmarks the art replaces (WorldBuilder hides their blocks).

Every piece is made once as mesh and once as a collision box, from the same numbers, so what you see is what you
hit. Coordinates as everywhere in the world: plan studs are Roblox local (x east, y up, z south).
"""

import heapq
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))

import lib  # noqa: E402
from world_buildings import Builder, shaft  # noqa: E402
import world_roads  # noqa: E402
from world_roads import WORLD, Index, Road, load_plan, load_terrain, to_blender  # noqa: E402
from world_streets import build_graph, point_at  # noqa: E402

LIMIT = 11000


class Kit:
    """Mesh pieces in chunked meshes plus the matching collision boxes."""

    def __init__(self, sheet):
        self.sheet, self.meshes, self.boxes, self.tris = sheet, [], [], 0
        self.m = None
        self.new()

    def new(self):
        self.m = lib.Mesh(f"World_{self.sheet}_lm_{len(self.meshes)}")
        self.meshes.append(self.m)

    def check(self):
        if len(self.m.bm.faces) * 2 > LIMIT:
            self.new()

    def box(self, c, size, f=(0, 0, -1), colour="concrete", collide=True, bevel=0.0):
        """c = centre (Roblox local), size = (width, height, length), f = the way the length runs (Roblox)."""
        fx, fy, fz = f
        ln = math.sqrt(fx * fx + fy * fy + fz * fz) or 1
        fx, fy, fz = fx / ln, fy / ln, fz / ln
        bx, by = fx, -fz  # Blender plan direction
        yaw = math.degrees(math.atan2(-bx, by))
        pitch = math.degrees(math.asin(max(-1, min(1, fy))))
        self.check()
        self.m.box((size[0], size[2], size[1]), to_blender(c), colour, rot=(pitch, 0, yaw), bevel=bevel)
        if collide:
            self.boxes.append([round(v, 3) for v in (*c, *size, fx, fy, fz)])

    def cyl(self, c, r, h, colour, collide=False, segments=16):
        self.check()
        self.m.cyl(r, h, to_blender(c), colour, segments=segments, bevel=0)
        if collide:  # a square box inside the cylinder is close enough to hit
            self.boxes.append([round(v, 3) for v in (*c, r * 1.6, h, r * 1.6, 0, 0, -1)])


# the rooftop run (Master Plan stage 1): steel skybridges between Downtown's low flat roofs (under 7 floors: towers have
# crowns), a loop from the spiral car park's top deck with two climbs off it. Pairs of plan building indices, "P" the car park
ROOF_RUN = [("P", 121), (121, 120), (120, 59), (59, 62), (62, 120), (62, 61), (121, 7)]


def rooftop_run(kit, plan, carpark):
    from shapely import Point, Polygon
    from shapely.ops import nearest_points

    cx, cy, cz = carpark["p"]
    roofs = {"P": (Point(cx, cz).buffer(29.5), cy + 36.6 + 1.2)}  # spiral(): 3 turns of 12, deck top 1.2 over

    def roof(i):
        if i not in roofs:
            b = plan["buildings"][i]
            c = b["c"]
            poly = Polygon([(c[j], c[j + 1]) for j in range(0, len(c), 2)])
            top = b["y"] + b["h"] + 0.9  # world_buildings.block(): the roof slab's top
            roofs[i] = (poly, top)
            # the plan block (collision) stops 0.9 under the slab: a pad at the slab's top, so riders roll level
            ax, az = c[2] - c[0], c[3] - c[1]
            ln = math.hypot(ax, az)
            kit.boxes.append([round(v, 3) for v in (poly.centroid.x, top - 0.5, poly.centroid.y, math.dist((c[0], c[1]), (c[6], c[7])), 1.0, ln, ax / ln, 0, az / ln)])
        return roofs[i]

    for a, b in ROOF_RUN:
        (pa, ha), (pb, hb) = roof(a), roof(b)
        qa, qb = nearest_points(pa, pb)
        dx, dz = qb.x - qa.x, qb.y - qa.y
        gap = math.hypot(dx, dz)
        ux, uz = dx / gap, dz / gap
        x0, z0, x1, z1 = qa.x - ux * 5, qa.y - uz * 5, qb.x + ux * 5, qb.y + uz * 5  # 5 onto each roof
        y0, y1 = ha + 0.1, hb + 0.1
        ln = math.dist((x0, y0, z0), (x1, y1, z1))
        f = ((x1 - x0) / ln, (y1 - y0) / ln, (z1 - z0) / ln)
        mid = ((x0 + x1) / 2, (y0 + y1) / 2, (z0 + z1) / 2)
        kit.box((mid[0], mid[1] - 0.6, mid[2]), (10, 1.2, ln), f, "charcoal")  # deck
        kit.box((mid[0], mid[1] + 0.01, mid[2]), (0.5, 0.05, ln - 2), f, "yellow", collide=False)  # centre line
        vx, vz = -uz, ux
        for side in (1, -1):
            sx, sz = vx * side * 5.3, vz * side * 5.3
            kit.box((mid[0] + sx, mid[1] + 1.6, mid[2] + sz), (0.4, 0.4, ln), f, "steel")  # handrail
            kit.box((mid[0] + sx, mid[1] - 1.5, mid[2] + sz), (0.6, 3.0, ln - 8), f, "red", collide=False)  # side girder
            for k in range(int(ln // 6) + 1):
                t = min(k * 6, ln) / ln
                px, py, pz = x0 + (x1 - x0) * t + sx, y0 + (y1 - y0) * t, z0 + (z1 - z0) * t + sz
                kit.box((px, py + 0.8, pz), (0.3, 1.6, 0.3), (ux, 0, uz), "steel", collide=False)  # posts
        print(f"  rooftop run {a}-{b}: {gap:.0f} across, {hb - ha:+.1f} studs")


def grid_dir(plan, x, z):
    """Direction (x, z) of the nearest road: landmarks line up with the street grid."""
    best = None
    for r in plan["roads"]:
        p = r["p"]
        for i in range(0, len(p) - 3, 3):
            d = math.hypot(p[i] - x, p[i + 2] - z)
            if best is None or d < best[0]:
                best = (d, p[i + 3] - p[i], p[i + 5] - p[i + 2])
    ln = math.hypot(best[1], best[2]) or 1
    return best[1] / ln, best[2] / ln


def parcel_tower(kit, l, plan):
    """The skyline's centrepiece: a glass tower carrying a giant taped-up parcel, helipad on the lid."""
    x, y, z = l["p"]
    ux, uz = grid_dir(plan, x, z)
    vx, vz = -uz, ux
    base, shaft_w, box_w = 2 * l["r"] - 6, 60, 74
    top_shaft, lid = y + 444, y + 500  # the skyline's tallest (Downtown's next is 468)
    # the tower body through world_buildings' Builder (local u, v frame from the front-left corner)
    corner = (x - ux * shaft_w / 2 - vx * shaft_w / 2, z - uz * shaft_w / 2 - vz * shaft_w / 2)
    B = Builder(kit.m, corner, (ux, uz), (vx, vz), y)
    kit.box((x, y + 1.5, z), (base, 3, base), (ux, 0, uz), "stone")
    kit.box((x, y + 11, z), (base - 10, 16, base - 10), (ux, 0, uz), "charcoal")
    kit.box((x, y + 19.6, z), (base - 6, 1.2, base - 6), (ux, 0, uz), "concrete", collide=False)
    shaft(B, 0, 0, shaft_w, shaft_w, 20, top_shaft - y, "white", "tintdark", "ribbon")
    kit.boxes.append([round(v, 3) for v in (x, (y + 20 + top_shaft) / 2, z, shaft_w, top_shaft - y - 20, shaft_w, ux, 0, uz)])
    kit.m = kit.m  # Builder wrote into the current mesh
    # lobby glass and a big orange canopy on all four sides
    for s in range(4):
        a = math.radians(90 * s)
        dx, dz = ux * math.cos(a) - vx * math.sin(a), uz * math.cos(a) - vz * math.sin(a)
        ox, oz = -dz, dx
        mid = (x + ox * (base - 10) / 2, z + oz * (base - 10) / 2)
        kit.box((mid[0] + ox * 0.3, y + 8, mid[1] + oz * 0.3), (base - 22, 10, 0.6), (ox, 0, oz), "tint", collide=False)
        kit.box((mid[0] + ox * 3, y + 15, mid[1] + oz * 3), (base - 18, 0.8, 6), (ox, 0, oz), "pumpkin", collide=False)
    # the parcel: cardboard, tape over the lid and down two sides, a FRAGILE-red label, corner bevels
    pc = (x, (top_shaft + lid) / 2, z)
    kit.box(pc, (box_w, lid - top_shaft, box_w), (ux, 0, uz), "cardboard", bevel=1.2)
    kit.boxes.append([round(v, 3) for v in (*pc, box_w, lid - top_shaft, box_w, ux, 0, uz)])
    kit.box((x, lid + 0.15, z), (10, 0.5, box_w + 0.2), (ux, 0, uz), "tape", collide=False)
    kit.box((x, lid + 0.16, z), (box_w + 0.2, 0.5, 10), (ux, 0, uz), "tape", collide=False)
    for s in (1, -1):
        kit.box((x + ux * s * (box_w / 2 + 0.2), pc[1], z + uz * s * (box_w / 2 + 0.2)), (10, lid - top_shaft, 0.5), (ux, 0, uz), "tape", collide=False)
        kit.box((x + vx * s * (box_w / 2 + 0.2), pc[1] - 6, z + vz * s * (box_w / 2 + 0.2)), (22, 12, 0.5), (vx, 0, vz), "red", collide=False)
        kit.box((x + vx * s * (box_w / 2 + 0.5), pc[1] - 6, z + vz * s * (box_w / 2 + 0.5)), (18, 2, 0.3), (vx, 0, vz), "white", collide=False)
    # helipad on the lid (helicopter drops), beacons on the corners
    kit.cyl((x, lid + 0.6, z), 20, 0.6, "charcoal", segments=24)
    kit.cyl((x, lid + 0.95, z), 17, 0.2, "yellow", segments=24)
    kit.cyl((x, lid + 1.0, z), 16, 0.25, "charcoal", segments=24)
    for o in (-4.5, 4.5):
        kit.box((x + ux * o, lid + 1.2, z + uz * o), (1.6, 0.3, 11), (ux, 0, uz), "white", collide=False)
    kit.box((x, lid + 1.2, z), (7.4, 0.3, 1.6), (ux, 0, uz), "white", collide=False)
    for sx in (1, -1):
        for sz in (1, -1):
            cx = x + (ux * sx + vx * sz) * (box_w / 2 - 2)
            cz = z + (uz * sx + vz * sz) * (box_w / 2 - 2)
            kit.cyl((cx, lid + 2, cz), 0.8, 3, "steel")
            kit.cyl((cx, lid + 4, cz), 1.2, 1.4, "taillight")


def spiral(kit, l, plan, roads):
    """Three turns of ramp round a concrete core, 12 studs a turn (about 8%): drive up, jump off the top."""
    x, y, z = l["p"]
    turns, rise, r_mid, width = 3, 12.0, 22.0, 15.0
    # start the ramp at the angle facing the nearest road
    near = min(((p[0] - x) ** 2 + (p[2] - z) ** 2, p) for r in roads for p in r.pts[::3])[1]
    a0 = math.atan2(near[2] - z, near[0] - x)
    seg = math.radians(10)
    n = int(turns * 2 * math.pi / seg)
    grade = rise / (2 * math.pi * r_mid)
    kit.cyl((x, y + turns * rise / 2 + 1, z), 12, turns * rise + 2, "concrete", collide=True, segments=24)
    for i in range(n):
        a = a0 + seg * (i + 0.5)
        h = y + 0.6 + rise * (i + 0.5) / n * turns
        cx, cz = x + math.cos(a) * r_mid, z + math.sin(a) * r_mid
        tx, tz = -math.sin(a), math.cos(a)  # travel: counter-clockwise in plan
        length = seg * (r_mid + width / 2) + 0.6
        kit.box((cx, h, cz), (width, 1.2, length), (tx, grade, tz), "asphalt")
        # outer kerb wall and a column under every third piece
        ox, oz = x + math.cos(a) * (r_mid + width / 2 + 0.5), z + math.sin(a) * (r_mid + width / 2 + 0.5)
        kit.box((ox, h + 1.0, oz), (1.0, 2.4, length), (tx, grade, tz), "yellow" if i % 2 else "concrete", collide=False)
        if i % 3 == 0 and h > y + 4:
            kit.cyl((ox - math.cos(a) * 1.5, (y + h) / 2, oz - math.sin(a) * 1.5), 0.9, h - y, "concrete")
    top = y + turns * rise + 0.6
    kit.cyl((x, top + 0.6, z), r_mid + width / 2, 1.2, "concrete", collide=False, segments=32)
    kit.boxes.append([round(v, 3) for v in (x, top + 0.6, z, (r_mid + width / 2) * 1.6, 1.2, (r_mid + width / 2) * 1.6, 0, 0, -1)])
    for k in range(24):  # railing posts round the roof
        a = k * math.pi / 12
        kit.cyl((x + math.cos(a) * (r_mid + width / 2 - 0.5), top + 2.2, z + math.sin(a) * (r_mid + width / 2 - 0.5)), 0.25, 2.4, "steel")
    kit.cyl((x, top + 3.4, z), r_mid + width / 2 - 0.5, 0.3, "steel", segments=32)
    # the sign: a big P on a pole
    kit.cyl((x, top + 8, z), 0.6, 14, "steel")
    kit.box((x, top + 15, z), (8, 8, 1), (1, 0, 0), "blue", collide=False)
    kit.box((x - 1.2, top + 15, z + 0.6), (1.4, 5.5, 0.3), (1, 0, 0), "white", collide=False)
    kit.box((x + 0.6, top + 16.5, z + 0.6), (2.6, 2.5, 0.3), (1, 0, 0), "white", collide=False)


UNDER_JUNCTION = [lambda x, z, y, pad=0.0: False]  # world_roads.junctions' test, set by main()
CLEAR = [None]  # (road index, buildings), set by main()
TERRAIN = [None]  # world_roads.load_terrain's at(x, z) -> (ground height, material), set by main()


def ground(x, z):
    """Terrain height at plan (x, z)."""
    return TERRAIN[0](x, z)[0]


def water(x, z):
    """Water surface height at plan (x, z), or None on dry land: the sea is at 0, rivers and lakes 8 over their bed
    (WorldBuilder's terrain: material 6 sea, 7 river/lake)."""
    h, m = TERRAIN[0](x, z)
    return 0.0 if m == 6 else (h + 8 if m == 7 else None)


EXTRA = []  # set pieces that aren't plan landmarks, each with its own sheet "s" (landmarks/peaks.py)


def pieces():
    """Landmark builders by plan landmark name, from art/map/landmarks/*.py (each module: PIECES = {name: fn}).
    fn(kit, l, ctx): l the plan landmark ({n, k, p, r}); ctx has plan, roads, index, grid_dir, clear_spot, ground,
    sheet."""
    import importlib
    import pkgutil

    import landmarks as pkg

    out = {}
    for m in pkgutil.iter_modules(pkg.__path__):
        mod = importlib.import_module(f"landmarks.{m.name}")
        EXTRA.extend(getattr(mod, "EXTRA", []))
        for name, fn in getattr(mod, "PIECES", {}).items():
            assert name not in out, f"{name} built twice ({m.name})"
            out[name] = fn
    return out


def clear_spot(x, y, z, ux, uz, vx, vz, half_w=5.5, half_l=8.5, reach=80):
    """The nearest spot (rings out to `reach` studs) where a footprint 2*half_w (along v) x 2*half_l (along u) stands
    clear of every road, junction and building: the street plan's points landed many landmarks on the asphalt.
    Height: the pavement beside the nearest road (the ground's height on open land: TERRAIN[0])."""
    from world_streets import in_quad

    index, blds = CLEAR[0]
    na, nb = max(2, int(half_w // 4) + 1), max(2, int(half_l // 4) + 1)
    us = [-half_w + 2 * half_w * i / na for i in range(na + 1)]
    ls = [-half_l + 2 * half_l * i / nb for i in range(nb + 1)]

    def ok(cx, cz):
        for a in us:
            for b in ls:
                px, pz = cx + vx * a + ux * b, cz + vz * a + uz * b
                if index.covering(px, pz, None, 1.0) or UNDER_JUNCTION[0](px, pz, y, 1.0):
                    return False
                if any(in_quad(px, pz, bl["c"], 0.5) for bl in blds):
                    return False
        return True

    for r in range(0, reach + 1, 4):
        for a in range(0, 360, 15 if r else 360):
            cx, cz = x + r * math.cos(math.radians(a)), z + r * math.sin(math.radians(a))
            if ok(cx, cz):
                near = min(index.near(cx, cz, 3), key=lambda rk: math.hypot(rk[0].pts[rk[1]][0] - cx, rk[0].pts[rk[1]][2] - cz), default=None)
                return cx, (near[0].pts[near[1]][1] + 0.4 if near else y), cz
    print(f"landmark at {x:.0f},{z:.0f}: no clear {2 * half_w:.0f} x {2 * half_l:.0f} spot within {reach} studs")
    return x, y, z


def subway(kit, l, plan):
    """A glass-roofed entrance: stairs going down into the dark, a lit roundel on a post."""
    x, y, z = l["p"]
    ux, uz = grid_dir(plan, x, z)
    vx, vz = -uz, ux
    x, y, z = clear_spot(x, y, z, ux, uz, vx, vz)
    kit.box((x, y + 0.2, z), (10, 0.4, 16), (ux, 0, uz), "stone")
    kit.box((x, y + 0.45, z), (8, 0.2, 13), (ux, 0, uz), "screen", collide=False)  # the hole
    for i in range(6):  # steps falling away into it
        kit.box((x + ux * (5.5 - i * 1.9), y + 0.5 - i * 0.02 + 0.08, z + uz * (5.5 - i * 1.9)), (7.6, 0.12, 1.2), (ux, 0, uz), "lightgrey", collide=False)
    for s in (1, -1):  # side walls, glass roof
        kit.box((x + vx * s * 4.6, y + 1.6, z + vz * s * 4.6), (1.0, 3.2, 15), (ux, 0, uz), "charcoal")
        kit.box((x + vx * s * 4.6, y + 5.2, z + vz * s * 4.6), (0.4, 4.0, 15), (ux, 0, uz), "glass", collide=False)
    kit.box((x - ux * 7.2, y + 3.6, z - uz * 7.2), (10, 7.2, 1.0), (ux, 0, uz), "charcoal")
    kit.box((x, y + 7.4, z), (10.4, 0.5, 16.4), (ux, 0, uz), "tint", collide=False)
    px, pz = x + ux * 9.5 + vx * 4, z + uz * 9.5 + vz * 4
    kit.cyl((px, y + 4, pz), 0.4, 8, "steel")
    kit.cyl((px, y + 8.6, pz), 2.0, 0.6, "red", segments=20)
    kit.box((px, y + 8.6, pz), (2.6, 0.9, 0.7), (ux, 0, uz), "white", collide=False)


STAIR_W, STAIR_RUNS = 4, (1.5, 1.25, 1.0)  # station stairs: width, and run per stud of rise (34 degrees; steeper on tight blocks)


def station_stairs(p, f, half_w, index, stair_run):
    """Where a station's way down goes: off the platform's outer edge (platform middle p, running along f, half_w
    to its edge), over a bridge to the pavement and down along it. Returns the best (bridge start, stair top, stair
    foot, side, direction) with the whole flight clear of every road, junction and building, or None. The old
    stairs ran down the middle of the road."""
    from world_streets import in_quad

    cx, deck, cz = p
    fx, fz = f
    best = None

    def blocked(x, z, y):
        for a in (-1.9, 0, 1.9):
            for b in (-1.9, 0, 1.9):
                px, pz = x + a, z + b
                if index.covering(px, pz, None, 0.2) or UNDER_JUNCTION[0](px, pz, y, 0.5):
                    return True
                if any(in_quad(px, pz, bl["c"], 0.2) for bl in PLAN_BUILDINGS):
                    return True
        return False

    for nx, nz in ((-fz, fx), (fz, -fx)):
        # the pavement's middle, square out from the beam: past the last of the asphalt
        for out in range(half_w + 2, 60):
            if not index.covering(cx + nx * out, cz + nz * out, None, 2.4):
                break
        for o in (-20, -8, 8, 20):  # between the canopy posts
            for d in (1, -1):
                tx, tz = cx + nx * out + fx * (o + d * 2), cz + nz * out + fz * (o + d * 2)
                foot_y = None
                for _ in range(3):  # the street slopes: settle the length on the pavement's height at the foot
                    run = (deck - (foot_y if foot_y is not None else deck - 30)) * stair_run
                    ex, ez = tx + fx * d * run, tz + fz * d * run
                    near = index.covering(ex, ez, None, 5.0)
                    if not near:
                        foot_y = None
                        break
                    foot_y = min(near.values())[1] + 0.4
                if foot_y is None:
                    continue
                n = int(run // 3) + 1
                if any(blocked(tx + (ex - tx) * k / n, tz + (ez - tz) * k / n, foot_y) for k in range(-1, n + 2)):
                    continue
                if best is None or out + abs(o) * 0.1 < best[0]:
                    best = (out + abs(o) * 0.1, (o, out), (tx, deck, tz), (ex, foot_y, ez), (nx, nz), d)
    return best and best[1:]


def monorail(kit, stations, roads, index, sheet):
    """A loop through the stations, along avenue and street centrelines 30 up, a pillar every ~40 studs where it
    won't stand in a junction. The beam's top is ridable."""
    town = [r for r in roads if r.name.startswith(sheet + ":") and r.kind in ("avenue", "street")]
    nodes, edges = build_graph(town)
    adj = {}
    for e, (r, s0, s1, n0, n1) in enumerate(edges):
        adj.setdefault(n0, []).append((s1 - s0, n1, e, True))
        adj.setdefault(n1, []).append((s1 - s0, n0, e, False))

    def nearest(p):
        return min(adj, key=lambda i: math.hypot(nodes[i][0] - p[0], nodes[i][2] - p[2]))

    def route(a, b):
        dist, prev, q = {a: 0}, {}, [(0, a)]
        while q:
            d, i = heapq.heappop(q)
            if i == b:
                break
            if d > dist.get(i, 1e18):
                continue
            for w, j, e, fwd in adj[i]:
                if d + w < dist.get(j, 1e18):
                    dist[j], prev[j] = d + w, (i, e, fwd)
                    heapq.heappush(q, (d + w, j))
        path, i = [], b
        while i != a:
            i0, e, fwd = prev[i]
            path.append((e, fwd))
            i = i0
        return path[::-1]

    stops = [nearest(s["p"]) for s in stations]
    pts = []
    for k in range(len(stops)):
        for e, fwd in route(stops[k], stops[(k + 1) % len(stops)]):
            r, s0, s1, _, _ = edges[e]
            n = max(2, int((s1 - s0) // 6))
            for i in range(n):
                s = s0 + (s1 - s0) * (i / n if fwd else 1 - i / n)
                (px, py, pz), _ = point_at(r, s)
                pts.append((px, py, pz))
    # Chaikin twice: round the right-angle corners into curves a train could take
    for _ in range(3):
        out = []
        for i in range(len(pts)):
            p, q = pts[i], pts[(i + 1) % len(pts)]
            out += [tuple(0.75 * p[c] + 0.25 * q[c] for c in range(3)), tuple(0.25 * p[c] + 0.75 * q[c] for c in range(3))]
        pts = out
    # deck height: 30 over the road, smoothed so the beam doesn't follow every bump
    ys = [p[1] + 30 for p in pts]
    for _ in range(40):
        ys = [(ys[i - 1] + 2 * ys[i] + ys[(i + 1) % len(ys)]) / 4 for i in range(len(ys))]
    line = [(p[0], y, p[2]) for p, y in zip(pts, ys)]
    # resample evenly every 8 studs
    even, acc = [line[0]], 0.0
    for p, q in zip(line, line[1:] + line[:1]):
        d = math.dist(p, q)
        while acc + d >= 8:
            t = (8 - acc) / d
            p = tuple(p[c] + (q[c] - p[c]) * t for c in range(3))
            even.append(p)
            d = math.dist(p, q)
            acc = 0.0
        acc += d
    line = even
    # report the closest the beam comes to anything taller than it (buildings and the tower)
    from world_streets import in_quad

    clash = [(round(p[0]), round(p[2])) for p in line[::2] for b in PLAN_BUILDINGS if b["y"] + b["h"] > p[1] - 4 and in_quad(p[0], p[2], b["c"], 3)]
    print(f"monorail clashes with buildings: {clash[:10]} ({len(clash)})")
    for l in TOWERS:
        d = min(math.hypot(p[0] - l["p"][0], p[2] - l["p"][2]) for p in line)
        print(f"monorail passes {d:.0f} studs from the centre of {l['n']} (radius {l['r']})")
    # each station's platform and its way down, found first so no pillar stands in the stairs
    stops, flights = [], []
    for s in stations:
        sx, _, sz = s["p"]
        order = sorted(range(len(line)), key=lambda k: math.hypot(line[k][0] - sx, line[k][2] - sz))
        for stair_run, i in ((r, i) for r in STAIR_RUNS for i in order[:40]):  # the nearest point along the beam whose stairs have somewhere to land
            p, q = line[i - 2], line[(i + 2) % len(line)]
            ln = math.hypot(q[0] - p[0], q[2] - p[2]) or 1
            fx, fz = (q[0] - p[0]) / ln, (q[2] - p[2]) / ln
            way = station_stairs((line[i][0], line[i][1], line[i][2]), (fx, fz), 13, index, stair_run)
            if way:
                break
        assert way, f"{s['n']}: nowhere for the stairs to land"
        (_, _), top, foot, _, _ = way
        print(f"{s['n']}: stairs land at {foot[0]:.0f},{foot[2]:.0f}, moved {math.hypot(line[i][0] - sx, line[i][2] - sz):.0f} from the plan's point, {stair_run} run per rise")
        stops.append((line[i], (fx, fz), way))
        flights.append((top, foot))

    def in_stairs(x, z):
        return any(math.hypot(x - a[0] - (b[0] - a[0]) * t / 20, z - a[2] - (b[2] - a[2]) * t / 20) < 6 for a, b in flights for t in range(-2, 23))

    length = 0.0
    for i in range(len(line)):
        p, q = line[i], line[(i + 1) % len(line)]
        f = (q[0] - p[0], q[1] - p[1], q[2] - p[2])
        seg = math.dist(p, q)
        length += seg
        c = tuple((p[k] + q[k]) / 2 for k in range(3))
        kit.box((c[0], c[1] - 1.5, c[2]), (5, 3, seg + 0.4), f, "concrete")
        kit.box((c[0], c[1] + 0.25, c[2]), (1.6, 0.5, seg + 0.4), f, "steel", collide=False)
        if i % 5 == 0:
            # pillars stand on the pavements either side (never on the asphalt), joined by a crossbeam under the beam
            cov = index.covering(p[0], p[2], None, 0)
            if len(cov) != 1:
                continue
            road = next(iter(cov))
            k = min((kk for rr, kk in index.near(p[0], p[2], 2) if rr is road), key=lambda kk: math.hypot(road.pts[kk][0] - p[0], road.pts[kk][2] - p[2]), default=None)
            if k is None:
                continue
            (rx, ry, rz), (lx, lz) = road.frame(k)
            feet = []
            for s in (1, -1):
                fx_, fz_ = rx + lx * s * (road.hw + 2.5), rz + lz * s * (road.hw + 2.5)
                if index.covering(fx_, fz_, road, 1.0) or UNDER_JUNCTION[0](fx_, fz_, ry, 2.0) or UNDER_JUNCTION[0](p[0], p[2], ry, 4.0) or in_stairs(fx_, fz_):
                    continue
                feet.append((fx_, fz_))
            if not feet:
                continue
            for fx_, fz_ in feet:
                hh = p[1] - 3 - (ry + 0.4)
                kit.box((fx_, ry + 0.4 + hh / 2, fz_), (2.6, hh, 2.6), f, "concrete")
            ends = feet if len(feet) == 2 else [feet[0], (2 * p[0] - feet[0][0], 2 * p[2] - feet[0][1])]
            if len(feet) == 1:  # one side only: a cantilever out to just past the beam
                ends = [feet[0], (p[0] + (p[0] - feet[0][0]) * 0.15, p[2] + (p[2] - feet[0][1]) * 0.15)]
            span = math.dist(ends[0], ends[1])
            mx, mz = (ends[0][0] + ends[1][0]) / 2, (ends[0][1] + ends[1][1]) / 2
            kit.box((mx, p[1] - 3.6, mz), (3, 1.6, span + 2.6), (lx, 0, lz), "concrete", collide=False)
    # stations: a platform beside the beam, a canopy, a bridge to the pavement and stairs down along it
    for (lx0, ly0, lz0), (fx, fz), ((o, out), top, foot, (nx, nz), d) in stops:
        cx, cy, cz = lx0 + nx * 7.5, ly0 - 1, lz0 + nz * 7.5
        deck = cy + 1
        kit.box((cx, cy, cz), (10, 2, 44), (fx, 0, fz), "lightgrey")

        def rail(a, b):
            """A railing between two deck points: bars and posts, solid so you can't slip off."""
            run = math.dist(a, b)
            g = tuple((b[c] - a[c]) / run for c in range(3))
            mid = tuple((a[c] + b[c]) / 2 for c in range(3))
            for h in (1.5, 2.9):
                kit.box((mid[0], mid[1] + h, mid[2]), (0.3, 0.3, run), g, "steel", collide=False)
            n = max(1, round(run / 5))
            for k in range(n + 1):
                q = tuple(a[c] + (b[c] - a[c]) * k / n for c in range(3))
                kit.box((q[0], q[1] + 1.45, q[2]), (0.4, 2.9, 0.4), (fx, 0, fz), "steel", collide=False)
            kit.boxes.append([round(v, 3) for v in (mid[0], mid[1] + 1.6, mid[2], 0.4, 3.2, run, *g)])

        def at(u, w, h=0.0):
            """u along the platform from its middle, w out from the beam, h over the deck."""
            return (lx0 + fx * u + nx * w, deck + h, lz0 + fz * u + nz * w)

        half = STAIR_W / 2
        for a, b in ((-22, o - half), (o + half, 22)):  # the outer edge, open at the bridge
            if b - a > 0.5:
                rail(at(a, 12.1), at(b, 12.1))
        for u in (-21.8, 21.8):
            rail(at(u, 3.2), at(u, 12.1))
        for u in (-16, 0, 16):
            q = at(u, 11, 4)
            kit.cyl(q, 0.5, 8, "steel")
        kit.box(at(0, 7.5, 8.2), (12, 0.6, 46), (fx, 0, fz), "pumpkin", collide=False)
        kit.box(at(0, 8, 9.4), (10, 2, 0.4), (nx, 0, nz), "navy", collide=False)
        # the bridge: from the platform's edge to the pavement's middle, a post under its end
        b_len = out + half - 12.5
        kit.box(at(o, 12.5 + b_len / 2, -0.4), (STAIR_W, 0.8, b_len), (nx, 0, nz), "lightgrey")
        rail(at(o - d * half, 12.1), at(o - d * half, out + half))
        rail(at(o - d * half, out + half), at(o + d * half, out + half))
        if out - half > 12.6:
            rail(at(o + d * half, 12.1), at(o + d * half, out - half))
        q = at(o, out)
        kit.box((q[0], (deck - 0.8 + foot[1]) / 2, q[2]), (1.6, deck - 0.8 - foot[1], 1.6), (fx, 0, fz), "concrete")
        # the stairs: treads over a solid sloping slab, which is what you walk (or ride) on
        run, drop = math.hypot(foot[0] - top[0], foot[2] - top[2]), deck - foot[1]
        steps = round(drop)
        g = tuple((foot[c] - top[c]) for c in range(3))
        slope = math.hypot(run, drop)
        up = (run / slope, drop / slope)  # the slab's normal: (up, along the way down)
        mid = [(top[c] + foot[c]) / 2 for c in range(3)]
        thick = 0.8
        kit.box((mid[0] - fx * d * up[1] * (thick / 2 + 0.5), mid[1] - up[0] * (thick / 2 + 0.5), mid[2] - fz * d * up[1] * (thick / 2 + 0.5)),
                (STAIR_W - 0.4, thick, slope), g, "concrete", collide=False)
        kit.boxes.append([round(v, 3) for v in (mid[0] - fx * d * up[1] * thick / 2, mid[1] - up[0] * thick / 2, mid[2] - fz * d * up[1] * thick / 2, STAIR_W, thick, slope, *(v / slope for v in g))])
        for k in range(steps):
            t = (k + 0.5) / steps
            kit.box((top[0] + g[0] * t, top[1] + g[1] * t - 0.1, top[2] + g[2] * t), (STAIR_W, 0.5, run / steps + 0.3), (fx, 0, fz), "lightgrey", collide=False)
        for w in (-half, half):
            rail((top[0] + nx * w, top[1], top[2] + nz * w), (foot[0] + nx * w, foot[1], foot[2] + nz * w))
    return length, len(line)


def main():
    """`-- <sheet>` builds one district's set pieces into world_landmarks_<sheet>.fbx; `-- all` builds every district
    but Downtown into one world_landmarks_districts.fbx (one Studio import; meshes are named World_<sheet>_lm_<i>)."""
    from types import SimpleNamespace

    from world_buildings import SHEETS

    args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    sheet = next((a for a in args if not a.startswith("--")), "downtown")
    only = next((a.split("=", 1)[1] for a in args if a.startswith("--only=")), None)  # one landmark name, previews
    global PLAN_BUILDINGS, TOWERS
    plan = load_plan()
    TERRAIN[0] = load_terrain(plan)
    PLAN_BUILDINGS = plan["buildings"]
    TOWERS = [l for l in plan["landmarks"] if l["k"] in ("tower", "spiral")]
    roads = [Road(i, r) for i, r in enumerate(plan["roads"])]
    index = Index(roads)
    UNDER_JUNCTION[0] = world_roads.junctions(roads, index, plan["squares"])[4]
    CLEAR[0] = (index, plan["buildings"])
    lib.reset()
    built = pieces()
    ctx = SimpleNamespace(plan=plan, roads=roads, index=index, grid_dir=lambda x, z: grid_dir(plan, x, z),
                          clear_spot=clear_spot, ground=ground, water=water, under_junction=UNDER_JUNCTION[0])

    def sheet_of(l):  # a landmark belongs to the sheet of its nearest building
        x, _, z = l["p"]
        return min(plan["buildings"], key=lambda b: (b["c"][0] - x) ** 2 + (b["c"][1] - z) ** 2)["s"]

    sheets = [s for s in SHEETS if s != "downtown"] if sheet == "all" else [sheet]
    objs, out = [], {}
    for s in sheets:
        kit = Kit(s)
        ctx.sheet = s
        mine = [l for l in plan["landmarks"] if sheet_of(l) == s and (only is None or l["n"] == only)]
        mine += [l for l in EXTRA if l["s"] == s and (only is None or l["n"] == only)]
        replaced = []
        for l in mine:
            if l["k"] == "tower" and l["n"] == "Parcel Tower":
                parcel_tower(kit, l, plan)
            elif l["k"] == "spiral":
                spiral(kit, l, plan, [r for r in roads if r.kind != "motorway"])
                rooftop_run(kit, plan, l)
            elif l["k"] == "subway":
                subway(kit, l, plan)
            elif l["n"] in built:
                built[l["n"]](kit, l, ctx)
            else:
                continue
            replaced.append(l["n"])
        stations = [l for l in mine if l["k"] == "station" and l["n"].startswith("Monorail")]
        if stations:
            length, n = monorail(kit, stations, roads, index, s)
            replaced += [st["n"] for st in stations]
            print(f"monorail: {length:.0f} studs, {n} beam pieces")
        mine_objs = [m.done(sharp=40) for m in kit.meshes if len(m.bm.faces)]
        big = [(o.name, lib.tris([o])) for o in mine_objs if lib.tris([o]) > 19000]
        assert not big, big
        missing = sorted({l["n"] for l in mine} - set(replaced))
        print(f"{s} landmarks: {sorted(set(replaced))}, {len(mine_objs)} meshes, {lib.tris(mine_objs)} triangles, "
              f"{len(kit.boxes)} collision boxes" + (f"; still stand-ins: {missing}" if missing else ""))
        objs += mine_objs
        out[s] = (kit, {o.name for o in mine_objs}, replaced)
    if "--preview" in args:
        from world_buildings import preview

        preview(f"{sheet}_landmarks" + (f"_{only.replace(' ', '_')}" if only else ""), objs)
        return
    info = lib.export("world_landmarks_districts" if sheet == "all" else f"world_landmarks_{sheet}", objs)
    for s, (kit, names, replaced) in out.items():
        name = s.title().replace("_", "")
        with open(os.path.join(WORLD, f"{name}Landmarks.luau"), "w", encoding="utf-8") as f:
            f.write("-- Generated by art/map/world_landmarks.py. Do not edit by hand.\n")
            f.write("-- meshes: centres (world-local studs); boxes: invisible collision {x, y, z, width, height, length, facing x, y, z};\n")
            f.write("-- replaces: plan landmarks whose greybox blocks WorldBuilder hides.\nreturn {\n\tmeshes = {\n")
            for part, p in sorted(info["parts"].items()):
                if part in names:
                    x, y, z = p["centre"]
                    f.write(f"\t\t{part} = Vector3.new({x}, {y}, {z}),\n")
            f.write("\t},\n\tboxes = {\n")
            for b in kit.boxes:
                f.write("\t\t{" + ", ".join(str(v) for v in b) + "},\n")
            f.write("\t},\n\treplaces = { " + ", ".join(f'"{n}"' for n in sorted(set(replaced))) + " },\n")
            # tuning-garage bays (landmarks/hubs.py): {x, y, z, facing x, facing z}, facing into the garage door
            f.write("\tbays = {\n" + "".join("\t\t{" + ", ".join(str(v) for v in b) + "},\n" for b in getattr(kit, "bays", [])) + "\t},\n")
            # terrain to clear (hub decks): {x, y, z, width, height, length, facing x, y, z}, filled with air
            # signs (landmarks/hubs.py): {x, y, z, facing x, facing z, width, height, text, text colour}; parked
            # vehicles: {x, y, z, facing x, facing z, TrafficAssets name}
            import json
            f.write("\tsigns = {\n" + "".join("\t\t{" + ", ".join(json.dumps(v) for v in b) + "},\n" for b in getattr(kit, "signs", [])) + "\t},\n")
            f.write("\tparked = {\n" + "".join("\t\t{" + ", ".join(json.dumps(v) for v in b) + "},\n" for b in getattr(kit, "parked", [])) + "\t},\n")
            # doors (landmarks/peaks.py): {x, y, z, name}, each an address in WorldBuilder
            f.write("\tdoors = {\n" + "".join("\t\t{" + ", ".join(json.dumps(v) for v in b) + "},\n" for b in getattr(kit, "doors", [])) + "\t},\n")
            # ground to bank up under paving (landmarks/airfield.py): like carve, filled with the ground's material
            f.write("\tfill = {\n" + "".join("\t\t{" + ", ".join(str(v) for v in b) + "},\n" for b in getattr(kit, "fill", [])) + "\t},\n")
            # gravel drives (landmarks/attractions.py): {width, x, y, z, ...} like a rural site's; spins: turning meshes
            f.write("\tdrives = {\n" + "".join("\t\t{" + ", ".join(str(v) for v in b) + "},\n" for b in getattr(kit, "drives", [])) + "\t},\n")
            f.write("\tspins = {\n" + "".join("\t\t{" + ", ".join(json.dumps(v) for v in b) + "},\n" for b in getattr(kit, "spins", [])) + "\t},\n")
            f.write("\tcarve = {\n" + "".join("\t\t{" + ", ".join(str(v) for v in b) + "},\n" for b in getattr(kit, "carve", [])) + "\t},\n}\n")


if __name__ == "__main__":
    main()
