"""Hub set pieces: each hub's whole block, built as one site so every join is designed, not patched.

- A level deck fills the block out to the pavement's outer edge at pavement height; on a slope (Ridge Hub) the
  block steps up in terraces with stone retaining walls, railings and a flight of steps.
- Wobble Works (the approved Hub_Garage, art/assets/landmarks.py _garage, at 1.5x) stands on the flattest straight
  stretch of street, its doors facing it, a car park in front: an aisle with marked bays either side.
- The way in is a dropped kerb: a short ramp off the road, a zebra crossing where the pavement runs across it.
- The rest is a plaza: paving, a fountain, trees in planters, benches.
WorldBuilder skips the hub's old plaza fans and neon disc, clears terrain above the deck (`kit.carve`), and turns
`kit.bays` into GarageBaySpot parts (the tuning prompt, vault: Tuning Garage)."""

import math

from shapely.geometry import LineString, Point, Polygon
from shapely.ops import polylabel, unary_union

S = 1.5
W, D, H = 40 * S, 24 * S, 14 * S  # garage: along the street, deep, tall
APRON = 20 * S  # car-park aisle in front of the doors
BAY = 14 * S  # the bay spot's distance in front of the door wall
EDGE = 5.0  # town pavement width past the asphalt (world_roads: kerb 0.6 at +0.5, pavement at +0.4)
TOP = 0.55  # deck top above the road surface: level with the kerb's top, a hair over the pavement
MOUTH = 32  # dropped-kerb width
SIDE_BAYS, BAY_W, BAY_L = 2, 10, 18  # parking bays each side of the garage, along its flanks


def _line(r):
    return LineString([(p[0], p[2]) for p in r.pts])


def _rect(cx, cz, ux, uz, nx, nz, lu, ln):
    """Plan rectangle centred (cx, cz): lu along u, ln along n."""
    a, b = lu / 2, ln / 2
    return Polygon([(cx + ux * su * a + nx * sn * b, cz + uz * su * a + nz * sn * b) for su, sn in ((-1, -1), (1, -1), (1, 1), (-1, 1))])


def _block(ctx, x, z):
    """The hub plaza nearest (x, z): its deck outline (the block grown out to the pavements) and the roads round it."""
    hubs = {}
    for q in ctx.plan["plazas"]:
        if q["n"].endswith(" Hub"):
            hubs.setdefault(q["n"], []).append(Polygon(list(zip(q["p"][0::2], q["p"][1::2]))))
    name, tris = min(hubs.items(), key=lambda kv: unary_union(kv[1]).distance(Point(x, z)))
    block = unary_union(tris)
    near = [r for r in ctx.roads if _line(r).distance(block) < 40]
    paved = unary_union([_line(r).buffer(r.hw + (EDGE if r.town and r.kind != "trail" else 3.0)) for r in near]
                        + [Polygon(list(zip(s["p"][0::2], s["p"][1::2]))).buffer(EDGE) for s in ctx.plan["squares"]])
    deck = block.buffer(12, join_style=2).difference(paved)  # out over any verge to the pavement's edge
    if deck.geom_type != "Polygon":
        deck = max(deck.geoms, key=lambda g: g.intersection(block).area)
    return name, Polygon(deck.exterior).simplify(0.2), near


def _site(ctx, deck, near):
    """Where the garage stands: on a town street along the deck's edge, the frontage straight and level, the mouth
    clear of junctions, the whole footprint (garage and flank bays) on the deck. Tight blocks get fewer flank bays."""
    for bays in range(SIDE_BAYS, -1, -1):
        best = _site_with(ctx, deck, near, bays)
        if best:
            return (*best, bays)
    return None


REJECT = {}  # why frontages were turned down, printed when a hub gets none


def _site_with(ctx, deck, near, bays):
    depth = APRON + 2 + D + 2  # deck edge to the plinth's back
    span = W + 4 + 2 * (bays * BAY_W + 2)
    best = None
    for r in near:
        if r.kind in ("trail", "motorway"):
            continue
        edge = EDGE if r.town else 3.0  # pavement in town, a stone shoulder out of it (world_roads edges)
        for k in range(2, len(r.pts) - 2):
            (px, py, pz), (lx, lz) = r.frame(k)
            for side in (1, -1):
                nx, nz = lx * side, lz * side  # road -> deck
                ux, uz = -nz, nx
                ex, ez = px + nx * (r.hw + edge), pz + nz * (r.hw + edge)  # deck edge, the frontage's middle
                cx, cz = ex + nx * depth / 2, ez + nz * depth / 2
                if Point(cx, cz).distance(deck) > 1:
                    continue
                if not deck.buffer(0.6).contains(_rect(cx, cz, ux, uz, nx, nz, span, depth)):
                    REJECT["off the deck"] = REJECT.get("off the deck", 0) + 1
                    continue
                ys = []
                for s in (-1, 0, 1):  # the mouth meets the street: asphalt 1 stud past the edge across its width
                    qx, qz = ex + ux * s * MOUTH / 2 - nx * (edge + 1), ez + uz * s * MOUTH / 2 - nz * (edge + 1)
                    hit = ctx.index.covering(qx, qz, None, 0.0)
                    if r in hit:
                        ys.append(hit[r][1])
                    elif not ctx.under_junction(qx, qz, py, 0.0):  # a junction's surface carries on the street
                        REJECT["street bends away"] = REJECT.get("street bends away", 0) + 1
                        break
                else:
                    if any(ctx.under_junction(px + ux * t, pz + uz * t, py, 0.0) for t in (-MOUTH / 2, 0, MOUTH / 2)):
                        REJECT["mouth in a junction"] = REJECT.get("mouth in a junction", 0) + 1
                        continue
                    if not ys:
                        continue
                    score = (max(ys) - min(ys)) * 4 + Point(cx, cz).distance(deck.centroid) * 0.01
                    if best is None or score < best[0]:
                        best = (score, r, k, nx, nz, ux, uz, ex, ez, py, max(ys) - min(ys), edge)
    return best


def _terraces(ctx, deck, T0, ex, ez, nx, nz, keep):
    """The deck in level bands back from the frontage: one band if the block is flat, else the garage's band at T0
    and bands 36 deep behind it at their ground's mean height (merged where they'd differ by under 1.5)."""
    x0, z0, x1, z1 = deck.bounds
    samples = [(x, z, ctx.ground(x, z)) for x in range(int(x0), int(x1), 5) for z in range(int(z0), int(z1), 5) if deck.contains(Point(x, z))]
    gs = [g for *_, g in samples]
    if max(gs) - min(gs) < 4:
        return [(deck, T0)]
    ux, uz = -nz, nx
    far = max((x - ex) * nx + (z - ez) * nz for x, z, _ in samples) + 5
    cuts = [-50, APRON + 2 + D + 2 + 8]  # from behind the frontage: curving roads leave deck at small negative v
    while cuts[-1] < far:
        cuts.append(cuts[-1] + 36)
    bands = []
    for a, b in zip(cuts, cuts[1:]):
        strip = Polygon([(ex + ux * su * 2000 + nx * v, ez + uz * su * 2000 + nz * v) for su, v in ((-1, a - 0.01), (1, a - 0.01), (1, b), (-1, b))])
        poly = deck.intersection(strip)
        if poly.is_empty:
            continue
        if not bands:
            bands.append([poly, T0])
            continue
        inside = [g for x, z, g in samples if a <= (x - ex) * nx + (z - ez) * nz < b]
        level = round((sum(inside) / len(inside) if inside else bands[-1][1]) * 2) / 2
        if abs(level - bands[-1][1]) < 1.5:
            bands[-1][0] = bands[-1][0].union(poly)
        else:
            bands.append([poly, level])
    out = []
    for poly, level in bands:
        # where the ground rises along the street the band would sit in a trench: give that back to the hillside
        high = [Polygon([(x - 3, z - 3), (x + 3, z - 3), (x + 3, z + 3), (x - 3, z + 3)]) for x, z, g in samples if g > level + 3]
        if high:
            kept = poly.intersection(keep)  # never the car park: it must stay level whatever the ground does
            poly = poly.difference(unary_union(high).buffer(2)).buffer(-4, join_style=2).buffer(4, join_style=2).intersection(poly).union(kept)
        for g in getattr(poly, "geoms", [poly]):
            if g.geom_type == "Polygon" and g.area > 20:
                out.append((Polygon(g.exterior).simplify(0.2), level))
    return out


def _slab(kit, ctx, poly, top):
    """A level slab: mesh down to below the lowest ground, collision rows on top, terrain cleared above."""
    x0, z0, x1, z1 = poly.bounds
    low = min(ctx.ground(x, z) for x in range(int(x0), int(x1) + 1, 6) for z in range(int(z0), int(z1) + 1, 6))
    kit.check()
    kit.m.prism([(x, -z) for x, z in poly.exterior.coords[:-1]], top, "concrete", thickness=max(top - low + 3, 2))
    z = z0 + 1
    while z < z1:
        cut = poly.intersection(LineString([(x0 - 1, z), (x1 + 1, z)]))
        for seg in getattr(cut, "geoms", [cut]):
            if seg.geom_type != "LineString" or seg.length < 0.5:
                continue
            (ax, _), (bx, _) = seg.coords[0], seg.coords[-1]
            a, b = min(ax, bx), max(ax, bx)
            kit.boxes.append([round(v, 3) for v in ((a + b) / 2, top - 1, z, 2, 2, b - a, 1, 0, 0)])
            kit.carve.append([round(v, 3) for v in ((a + b) / 2, top + 28, z, 4.4, 62, b - a + 2, 1, 0, 0)])  # voxels are 4: wide, and from 3 under the top so no part-filled voxel shows
        z += 2


def _tree(kit, x, y, z, i):
    kit.box((x, y + 0.5, z), (5, 1, 5), (1, 0, 0), "lightgrey", collide=True, bevel=0.15)  # planter
    kit.box((x, y + 1.02, z), (4.2, 0.1, 4.2), (1, 0, 0), "darkbrown", collide=False)
    kit.cyl((x, y + 3.5, z), 0.5, 5, "brown", collide=True, segments=8)
    kit.check()
    kit.m.sphere(3.4, (x, -z, y + 7.6), ("green", "darkgreen")[i % 2], scale=(1, 1, 0.85), segments=8, rings=5)
    kit.m.sphere(2.2, (x + 1.2, -z - 0.8, y + 9.6), "lime" if i % 2 == 0 else "green", segments=7, rings=4)


def _bench(kit, x, y, z, fx, fz):
    ux, uz = -fz, fx
    kit.box((x, y + 1.1, z), (4.5, 0.3, 1.4), (ux, 0, uz), "wood", collide=False)  # seat: length along u
    kit.box((x - fx * 0.75, y + 1.9, z - fz * 0.75), (4.5, 1.2, 0.25), (ux, 0, uz), "wood", collide=False)
    for s in (-1, 1):
        kit.box((x + ux * s * 1.8, y + 0.5, z + uz * s * 1.8), (1.2, 1, 0.3), (ux, 0, uz), "charcoal", collide=False)
    kit.boxes.append([round(v, 3) for v in (x, y + 1, z, 1.6, 2, 4.5, ux, 0, uz)])


def _flowers(kit, x, y, z, i):
    kit.box((x, y + 0.5, z), (5, 1, 5), (1, 0, 0), "lightgrey", collide=True, bevel=0.15)
    kit.box((x, y + 1.02, z), (4.2, 0.1, 4.2), (1, 0, 0), "darkbrown", collide=False)
    cols = ("red", "yellow", "pink", "purple", "white", "coral")
    for a in (-1.3, 0, 1.3):
        for b in (-1.3, 0, 1.3):
            kit.box((x + a, y + 1.45, z + b), (0.8, 0.7, 0.8), (1, 0, 0), cols[(i + int(a * 3 + b * 7)) % len(cols)], collide=False)
            kit.box((x + a, y + 1.15, z + b), (1.0, 0.25, 1.0), (1, 0, 0), "green", collide=False)


def _lamp(kit, x, y, z):
    kit.cyl((x, y + 4.5, z), 0.25, 9, "charcoal", segments=8)
    kit.box((x, y + 9.2, z), (1.5, 0.5, 1.5), (1, 0, 0), "charcoal", collide=False, bevel=0.1)
    kit.box((x, y + 8.92, z), (1.1, 0.08, 1.1), (1, 0, 0), "headlight", collide=False)
    kit.boxes.append([round(v, 3) for v in (x, y + 4.5, z, 0.6, 9, 0.6, 1, 0, 0)])


def _fountain(kit, x, y, z):
    kit.cyl((x, y + 0.6, z), 7.5, 1.2, "lightgrey", collide=True, segments=24)  # basin rim
    kit.cyl((x, y + 0.5, z), 6.7, 1.0, "water", segments=24)  # water, 0.2 under the rim
    kit.cyl((x, y + 2.5, z), 1.0, 4, "stone", segments=12)
    kit.cyl((x, y + 4.6, z), 2.8, 0.5, "lightgrey", segments=16)  # upper bowl
    kit.cyl((x, y + 4.7, z), 2.3, 0.2, "water", segments=16)
    a = math.radians(25)  # a cardboard parcel sits on the top bowl, the couriers' emblem
    kit.box((x, y + 6.05, z), (2.4, 2.4, 2.4), (math.cos(a), 0, math.sin(a)), "cardboard", collide=False, bevel=0.1)
    kit.box((x, y + 6.05, z), (0.7, 2.46, 2.46), (math.cos(a), 0, math.sin(a)), "tape", collide=False)
    kit.box((x, y + 7.27, z), (2.46, 0.02, 0.7), (math.cos(a), 0, math.sin(a)), "tape", collide=False)


def _railing(kit, a, b, y):
    """Posts and a top rail along a-b (plan points) standing on level y."""
    ln = math.dist(a, b)
    if ln < 1:
        return
    dx, dz = (b[0] - a[0]) / ln, (b[1] - a[1]) / ln
    kit.box(((a[0] + b[0]) / 2, y + 3.0, (a[1] + b[1]) / 2), (0.3, 0.3, ln), (dx, 0, dz), "steel", collide=False)
    kit.box(((a[0] + b[0]) / 2, y + 1.6, (a[1] + b[1]) / 2), (0.2, 0.2, ln), (dx, 0, dz), "steel", collide=False)
    kit.boxes.append([round(v, 3) for v in ((a[0] + b[0]) / 2, y + 1.6, (a[1] + b[1]) / 2, 0.4, 3.2, ln, dx, 0, dz)])
    for i in range(int(ln // 3) + 1):
        t = min(i * 3, ln)
        kit.box((a[0] + dx * t, y + 1.5, a[1] + dz * t), (0.3, 3, 0.3), (dx, 0, dz), "steel", collide=False)


def _walk(poly_line, step):
    """Points every `step` studs along a line or ring, with their direction."""
    out, n = [], int(poly_line.length // step)
    for i in range(n + 1):
        d = min(i * step, poly_line.length)
        p, q = poly_line.interpolate(max(d - 0.5, 0)), poly_line.interpolate(min(d + 0.5, poly_line.length))
        ln = math.hypot(q.x - p.x, q.y - p.y) or 1
        c = poly_line.interpolate(d)
        out.append((c.x, c.y, (q.x - p.x) / ln, (q.y - p.y) / ln))
    return out


def hub_site(kit, l, ctx):
    kit.carve = getattr(kit, "carve", [])
    kit.bays = getattr(kit, "bays", [])
    kit.signs = getattr(kit, "signs", [])
    kit.parked = getattr(kit, "parked", [])
    rides = ("Traffic_Car", "Traffic_Van", "Traffic_Taxi", "Traffic_Car")
    x0, _, z0 = l["p"]
    REJECT.clear()
    name, deck, near = _block(ctx, x0, z0)
    site = _site(ctx, deck, near)
    if site is None:
        print(f"  {name}: no straight, level street frontage for Wobble Works: {REJECT}")
        return
    _, road, k, nx, nz, ux, uz, ex, ez, road_y, fall, edge, side_bays = site
    lift = TOP if road.town else 0.1  # the kerb's top in town; just over the shoulder out of it
    fx, fz = -nx, -nz  # the garage's front faces the street
    T0 = road_y + lift
    lot_keep = _rect(ex + nx * ((APRON + 2) / 2 + D / 2), ez + nz * ((APRON + 2) / 2 + D / 2), -nz, nx, nx, nz, 2 * (W / 2 + 4 + side_bays * BAY_W) + 8, APRON + 2 + D + 8)
    terraces = _terraces(ctx, deck, T0, ex, ez, nx, nz, lot_keep)
    print(f"  {name}: Wobble Works on {road.name} (falls {fall:.1f} along the frontage, {side_bays} flank bays a side), {len(terraces)} level(s) {[round(t, 1) for _, t in terraces]}")

    # deck: each level a slab
    for poly, top in terraces:
        _slab(kit, ctx, poly, top)

    # the garage and its car park, on the front level
    y = T0 - 0.4  # the approved model's floor sits 0.4 over y
    bx, bz = ex + nx * (APRON + 2 + D / 2), ez + nz * (APRON + 2 + D / 2)

    def at(u, h, v):  # u along the street, v toward it (front), h up from y; centred on the building
        return (bx + ux * u + fx * v, y + h, bz + uz * u + fz * v)

    def box(u, h, v, size_u, size_h, size_v, col, collide=True, bevel=0.0):
        kit.box(at(u, h, v), (size_v, size_h, size_u), (ux, 0, uz), col, collide, bevel)

    aisle_v = D / 2 + (APRON + 2) / 2  # the aisle's middle, door wall to deck edge
    flank = W / 2 + 2 + side_bays * BAY_W + 2
    box(0, 0.43, aisle_v, 2 * flank, 0.06, APRON + 2, "asphalt", collide=False)  # aisle tarmac
    for s in (-1, 1) if side_bays else ():  # flank bays: beside the building, noses to the back, opening onto the aisle
        cu = s * (W / 2 + 3 + side_bays * BAY_W / 2)
        for i in range(side_bays):
            if (i + (s > 0)) % 3 != 2:  # most bays taken
                pu = s * (W / 2 + 3 + (i + 0.5) * BAY_W)
                kit.parked.append([*[round(v, 3) for v in at(pu, 0.46, D / 2 - BAY_L / 2 + 1)], round(-fx, 3), round(-fz, 3), rides[(i * 2 + (s > 0)) % 4]])
        box(cu, 0.43, D / 2 - BAY_L / 2, side_bays * BAY_W + 2, 0.06, BAY_L, "asphalt", collide=False)
        for i in range(side_bays + 1):
            lu = s * (W / 2 + 3 + i * BAY_W)
            box(lu, 0.47, D / 2 - BAY_L / 2 + 1, 0.4, 0.05, BAY_L - 2, "white", collide=False)
        box(cu, 0.47, D / 2 - BAY_L + 0.6, side_bays * BAY_W, 0.05, 0.4, "white", collide=False)  # bay ends
    # body (the approved Paint box, blue) and the white roof band
    box(0, H / 2 + 0.4, 0, W, H, D, "blue", bevel=0.3 * S)
    box(0, H + 0.4 + 0.75, 0, W + 1.5, 1.5, D + 1.5, "white", bevel=0.3 * S)
    for bu in (-12 * S, 0, 12 * S):  # three bays: frame, dark door, neon strip
        box(bu, 0.4 + 4.5 * S, D / 2 + 0.3, 10.5 * S, 9 * S, 0.6, "charcoal", collide=False, bevel=0.1)
        box(bu, 0.4 + 4.2 * S, D / 2 + 0.65, 9.6 * S, 8.4 * S, 0.3, "black", collide=False)
        for i in range(1, 6):  # roller-door slats
            box(bu, 0.4 + i * 1.5 * S, D / 2 + 0.85, 9.4 * S, 0.12, 0.1, "charcoal", collide=False)
        box(bu, 0.4 + 9.2 * S, D / 2 + 0.5, 10.5 * S, 0.8 * S, 0.8, "neonblue", collide=False, bevel=0.1)
        for s in (-1, 1):  # bay lines either side of each door
            box(bu + s * 5.25 * S, 0.47, D / 2 + APRON / 2, 0.6 * S, 0.05, APRON - 4, "white", collide=False)
    box(0, 0.4 + 11.6 * S, D / 2 + 0.5, 26 * S, 3.4 * S, 0.8 * S, "navy", collide=False, bevel=0.2)  # sign board
    box(0, 0.4 + 11.6 * S, D / 2 + 0.5 + 0.45 * S, 24 * S, 2.6 * S, 0.1, "white", collide=False)  # blank sign face
    for au in (-W / 4, W / 4):  # rooftop: AC units and a beacon, so it reads from the air too
        box(au, H + 2.9, -D / 6, 6, 2.6, 5, "lightgrey", collide=False, bevel=0.3)
    kit.cyl(at(0, H + 2.3, -D / 4), 0.6, 3, "steel")
    kit.cyl(at(0, H + 4.1, -D / 4), 1.1, 1.2, "neonorange")
    box(0, H + 0.2, D / 2 + 0.25, W, 0.35, 0.35, "neonorange", collide=False)  # neon under the roof band
    # a giant wrench standing on the roof: reads from the street and the air
    wy = H + 1.9
    box(0, wy + 6, 0, 1.8, 12, 0.9, "orange", collide=False, bevel=0.2)  # handle
    box(0, wy + 12.6, 0, 5.2, 1.6, 0.9, "orange", collide=False, bevel=0.2)  # jaw's bridge
    for s in (-1, 1):
        box(s * 1.9, wy + 14.6, 0, 1.4, 2.6, 0.9, "orange", collide=False, bevel=0.2)  # jaw prongs
    box(0, wy + 0.6, 0, 3.4, 1.2, 1.6, "steel", collide=False, bevel=0.2)  # foot
    for s in (-1, 1):  # tyre stacks at the front corners
        for h in range(3):
            kit.cyl(at(s * (W / 2 - 2.5), 0.85 + h * 0.95, D / 2 + 2.6), 1.6, 0.9, "rubber", collide=(h == 0), segments=14)
            kit.cyl(at(s * (W / 2 - 2.5), 0.85 + h * 0.95, D / 2 + 2.6), 0.8, 0.92, "steel", segments=10)
    kit.signs.append([*[round(v, 3) for v in at(0, 0.4 + 11.6 * S, D / 2 + 0.5 + 0.45 * S + 0.12)], round(fx, 3), round(fz, 3), round(23 * S, 2), round(2.4 * S, 2), "WOBBLE WORKS", "23306b"])
    bay = at(0, 0.5, D / 2 + BAY)  # the drive-in bay: in front of the middle door, facing it
    kit.bays.append([round(v, 3) for v in (*bay, -fx, -fz)])

    # the way in: off the road up onto the kerb's height (a dropped kerb), then across the pavement to the deck,
    # in 4-stud strips that follow the street's own height, so a sloping street meets the level deck without a step
    hw = road.hw

    def street(u, d):  # plan point d studs from the road's centreline (toward the deck), u along it
        return ex + ux * u - nx * (hw + edge) + nx * d, ez + uz * u - nz * (hw + edge) + nz * d

    def road_at(u):
        hit = ctx.index.covering(*street(u, hw - 1), None, 0.5)
        return hit[road][1] if road in hit else road_y

    # a steep street gets a single-lane mouth: its ends then sit within ~1 stud of the deck's level
    fall = abs(road_at(MOUTH / 2) - road_at(-MOUTH / 2))
    mouth = max(14, min(MOUTH, MOUTH * 1.2 / max(fall, 0.01)))
    mouth = 2 * round(mouth / 2)
    us = [-mouth / 2 + i * mouth / round(mouth / 4) for i in range(round(mouth / 4) + 1)]
    for ua, ub in zip(us, us[1:]):
        ya, yb = road_at(ua), road_at(ub)
        rows = [(hw - 3, ya + 0.02, yb + 0.02), (hw, ya + lift, yb + lift), (hw + edge, T0, T0)]
        for (d0, a0, b0), (d1, a1, b1) in zip(rows, rows[1:]):
            quad = [(*street(ua, d0), a0), (*street(ub, d0), b0), (*street(ub, d1), b1), (*street(ua, d1), a1)]
            kit.check()
            kit.m.cap([(qx, -qz, qy) for qx, qz, qy in quad], "concrete", thickness=0.6)
            cx, cz = street((ua + ub) / 2, (d0 + d1) / 2)
            dy = (a1 + b1 - a0 - b0) / 2
            ln = math.hypot(d1 - d0, dy)
            kit.boxes.append([round(v, 3) for v in (cx, (a0 + b0 + a1 + b1) / 4 - 0.3, cz, ub - ua, 0.6, ln, nx * (d1 - d0) / ln, dy / ln, nz * (d1 - d0) / ln)])
    # flares: either side, the footway ramps between the drive's edge and its own height, so no slab edge stands
    # proud of the pavement where the street falls away (or the deck where it rises)
    foot = 0.4 if road.town else -0.05  # the pavement's (or the shoulder's) height over the road
    flares = []
    for s in (-1, 1):
        ue = s * mouth / 2
        drop = abs(road_at(ue) + foot - T0)
        L = max(4.0, min(12.0, drop * 4))
        flares.append(L)
        uf = ue + s * L
        ye, yf = road_at(ue), road_at(uf)
        quad = [(*street(ue, hw), ye + lift), (*street(uf, hw), yf + max(lift, foot + 0.1)), (*street(uf, hw + edge), yf + foot + 0.02), (*street(ue, hw + edge), T0)]
        kit.check()
        kit.m.cap([(qx, -qz, qy) for qx, qz, qy in quad], "concrete", thickness=0.6)
        cx, cz = street((ue + uf) / 2, hw + edge / 2)
        kit.boxes.append([round(v, 3) for v in (cx, (ye + lift + yf + foot + T0) / 3 - 0.3, cz, edge, 0.6, L, ux * s, 0, uz * s)])
    if road.town:  # a zebra where the pavement crosses the way in
        n = int(mouth // 2.4)
        for i in range(n):
            u = -mouth / 2 + 1.2 + i * 2.4 + (mouth - 2.4 * n) / 2
            zx, zz = street(u, hw + edge / 2 + 0.2)
            zy = (road_at(u) + lift + T0) / 2
            kit.box((zx, zy + 0.03, zz), (1.2, 0.05, edge - 0.8), (nx, 0, nz), "white", collide=False)

    # edges: a railing where the deck stands over the street, a stone face where the pavement stands over the deck
    mouth_zone = _rect(*street(0, hw + edge / 2), ux, uz, nx, nz, mouth + 2 * max(flares) + 2, edge + 8)
    # a name totem: just past the car park on the garage's level, else standing in the hedge line by the way in
    gap = mouth / 2 + max(flares) + 1.5
    totem = None
    for su, sn in [(s * (flank + du), edge + dn) for du, dn in ((8, 4), (16, 4), (8, 10), (16, 10)) for s in (-1, 1)]:
        tx, tz = street(su, hw + sn)
        if any(top == T0 and poly.contains(_rect(tx, tz, ux, uz, nx, nz, 14, 5)) for poly, top in terraces):
            totem = (su, sn)
            break
    else:
        for s in (-1, 1):
            su = s * (gap + 8)
            tx, tz = street(su, hw + edge + 1.9)
            if abs(su) < flank - 7 and T0 - (road_at(su) + foot) <= 1.2 and deck.contains(_rect(tx, tz, ux, uz, nx, nz, 13, 3)):
                totem = (su, edge + 1.9)
                break
    if totem:
        tx, tz = street(totem[0], hw + totem[1])
        kit.box((tx, T0 + 0.3, tz), (3.4, 0.6, 12.4), (ux, 0, uz), "stone", collide=True)
        kit.box((tx, T0 + 4.6, tz), (1.0, 8, 11.6), (ux, 0, uz), "navy", collide=True, bevel=0.2)
        kit.box((tx, T0 + 8.9, tz), (1.2, 0.6, 12.0), (ux, 0, uz), "neonorange", collide=False, bevel=0.1)
        sx2, sz2 = tx - nx * 0.56, tz - nz * 0.56
        kit.signs.append([round(sx2, 3), round(T0 + 4.8, 3), round(sz2, 3), round(-nx, 3), round(-nz, 3), 11.0, 7.0, name.upper().replace(" ", "\n"), "ffffff"])
    else:
        print(f"  {name}: no spot for the name totem")
    # a low hedge on a kerb along the car park's front, either side of the way in, where the deck meets the
    # pavement about level (where it stands higher, the railing below does the job)
    u = -flank + 1.5
    while u < flank - 1.4:
        clear = not totem or abs(u - totem[0]) > 7.5
        if clear and abs(u) > gap and T0 - (road_at(u) + foot) <= 1.2:
            hx, hz = street(u, hw + edge + 1.4)
            kit.box((hx, T0 + 0.2, hz), (2.2, 0.4, 3.0), (ux, 0, uz), "lightgrey", collide=True)
            kit.box((hx, T0 + 1.1, hz), (1.6, 1.4, 3.0), (ux, 0, uz), "darkgreen", collide=False, bevel=0.3)
        u += 3
    for poly, top in terraces:
        for x, z, dx, dz in _walk(poly.exterior, 3):
            if deck.exterior.distance(Point(x, z)) > 0.3 or mouth_zone.contains(Point(x, z)):
                continue
            r = min(near, key=lambda rr: _line(rr).distance(Point(x, z)))
            kk = min(range(len(r.pts)), key=lambda i: (r.pts[i][0] - x) ** 2 + (r.pts[i][2] - z) ** 2)
            pave = r.pts[kk][1] + (0.4 if r.town else 0.0)
            a, b = (x - dx * 1.5, z - dz * 1.5), (x + dx * 1.5, z + dz * 1.5)
            if top - pave > 1.2:
                _railing(kit, a, b, top)
            elif pave - top > 0.6:
                kit.box((x, (top + pave) / 2, z), (0.6, pave - top, 3.05), (dx, 0, dz), "stone", collide=False)

    # between levels: a stone face on the wall, a railing along the top, and a flight of steps
    stairs = []
    for (pa, ta), (pb, tb) in zip(terraces, terraces[1:]):
        seam = pa.buffer(0.3).intersection(pb.buffer(0.3)).intersection(pa.exterior.buffer(0.3))
        if seam.is_empty:
            continue
        rc = list(seam.minimum_rotated_rectangle.exterior.coords)
        line = max((LineString(rc[0:2]), LineString(rc[1:3])), key=lambda s: s.length)  # the seam's long side
        hi, lo = (ta, tb) if ta > tb else (tb, ta)
        low_poly = pa if ta < tb else pb
        pts = _walk(line, 3)
        mid = max(pts[2:-2] or pts, key=lambda p: abs((p[0] - bx) * ux + (p[1] - bz) * uz))  # the end away from the garage
        for x, z, dx, dz in pts:
            if math.hypot(x - mid[0], z - mid[1]) < 6:
                continue  # the stairs' gap
            # into the low side: which normal points into it
            ox, oz = -dz, dx
            if not low_poly.contains(Point(x + ox * 2, z + oz * 2)):
                ox, oz = -ox, -oz
            kit.box((x + ox * 0.3, (hi + lo) / 2, z + oz * 0.3), (0.6, hi - lo, 3.05), (dx, 0, dz), "stone", collide=False)
            _railing(kit, (x - dx * 1.5 - ox * 0.6, z - dz * 1.5 - oz * 0.6), (x + dx * 1.5 - ox * 0.6, z + dz * 1.5 - oz * 0.6), hi)
        x, z, dx, dz = mid
        ox, oz = -dz, dx
        if not low_poly.contains(Point(x + ox * 2, z + oz * 2)):
            ox, oz = -ox, -oz
        n = max(2, math.ceil((hi - lo) / 0.75))
        rise, run = (hi - lo) / n, 1.2
        for i in range(n):  # step i: top at hi - rise*(i+1), i+1 runs out from the wall
            d = run * (i + 0.5)
            top = hi - rise * (i + 1)
            kit.box((x + ox * d, (top + lo) / 2 - 0.05, z + oz * d), (8, top - lo + 0.1, run), (ox, 0, oz), "stone", collide=False)
        L = n * run
        slope = math.atan2(hi - lo, L)
        kit.boxes.append([round(v, 3) for v in (x + ox * L / 2, (hi + lo) / 2 - 0.4, z + oz * L / 2, 8, 0.6, math.hypot(L, hi - lo), -ox * math.cos(slope), math.sin(slope), -oz * math.cos(slope))])
        stairs.append(_rect(x + ox * L / 2, z + oz * L / 2, dx, dz, ox, oz, 12, L + 6))

    # the plaza: paving, a fountain, trees in planters with benches between, away from the car park and the way in
    lot = _rect(bx + fx * (APRON + 2) / 2, bz + fz * (APRON + 2) / 2, ux, uz, nx, nz, 2 * flank + 8, APRON + 2 + D + 8)
    keep_out = unary_union([lot, mouth_zone.buffer(4), *stairs])
    fountain_done = False
    trees = 0
    for poly, top in terraces:
        zone = poly.buffer(-2).difference(keep_out.buffer(2))
        for g in getattr(zone, "geoms", [zone]):
            if g.geom_type != "Polygon" or g.area < 150:
                continue
            kit.check()
            kit.m.prism([(x, -z) for x, z in g.exterior.coords[:-1]], top + 0.06, "cream", thickness=0.1)
            inner = g.buffer(-0.6)
            for (ax, az), (bx2, bz2) in (((ux, uz), (nx, nz)), ((nx, nz), (ux, uz))):  # paving joints, square to the garage
                for j in range(-30, 31):
                    ox, oz = ex + bx2 * j * 8, ez + bz2 * j * 8
                    cut = inner.intersection(LineString([(ox - ax * 400, oz - az * 400), (ox + ax * 400, oz + az * 400)]))
                    for seg in getattr(cut, "geoms", [cut]):
                        if seg.geom_type == "LineString" and seg.length > 1:
                            (p0x, p0z), (p1x, p1z) = seg.coords[0], seg.coords[-1]
                            kit.box(((p0x + p1x) / 2, top + 0.08, (p0z + p1z) / 2), (0.35, 0.04, seg.length), (ax, 0, az), "lightgrey", collide=False)
            centre = polylabel(g, 1.0)
            room = g.exterior.distance(centre)
            if not fountain_done and room > 14:
                _fountain(kit, centre.x, top, centre.y)
                fountain_done = True
            ring = g.buffer(-5)
            for rg in getattr(ring, "geoms", [ring]):
                if rg.geom_type != "Polygon" or rg.length < 20:
                    continue
                for i, (x, z, dx, dz) in enumerate(_walk(rg.exterior, 9)):
                    if fountain_done and math.hypot(x - centre.x, z - centre.y) < 12:
                        continue
                    if i % 4 == 0:
                        _tree(kit, x, top, z, trees)
                        trees += 1
                    elif i % 4 == 2:
                        _flowers(kit, x, top, z, i)
                    elif i % 8 == 3:
                        _lamp(kit, x, top, z)
                    else:  # a bench facing into the plaza
                        ix, iz = -dz, dx
                        if not rg.contains(Point(x + ix * 2, z + iz * 2)):
                            ix, iz = -ix, -iz
                        _bench(kit, x, top, z, ix, iz)
    print(f"  {name}: mouth {mouth} wide, deck {deck.area:.0f} sq studs, {trees} trees, fountain {fountain_done}")


PIECES = {"Wobble Works": hub_site}
