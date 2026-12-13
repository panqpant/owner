"""Houses for four sheets, ported from the old-city kit (art/assets/world.py house_a/b/c, shop, _gable/_door/_window):
- suburbs: detached family houses (gable or hip roofs, porches, garage doors, bay windows, chimneys, bright paint)
- millbrook: village cottages and shops (thatch or tile roofs, timber framing, stone walls, hanging signs)
- gullhaven: weatherboard fishing cottages and harbour shops (pastels, steep roofs, lean-to with lobster pots)
- beach: pastel holiday flats (flat roofs with terraces, balconies) and beach shops/cafes (stripy awnings, surfboards)
"""

import bmesh
from mathutils import Matrix

from world_roads import to_blender

AWNS = [("red", "white"), ("navy", "white"), ("teal", "white"), ("yellow", "white"), ("coral", "white"),
        ("darkgreen", "cream"), ("skyblue", "white"), ("pink", "white"), ("orange", "white")]
DOORS = ["red", "navy", "green", "yellow", "teal", "wood", "darkgreen", "purple", "white", "orange"]
SIGNS = ["cream", "white", "navy", "black", "red", "darkgreen"]


def hull(B, pts, colour):
    """Convex hull of local (u, v, z) points: roofs that boxes and wedges can't make (hips, sloped slabs)."""
    tmp = bmesh.new()
    for cu, cv, z in pts:
        x = B.o[0] + B.u[0] * cu + B.v[0] * cv
        y = B.o[1] + B.u[1] * cu + B.v[1] * cv
        tmp.verts.new(to_blender((x, B.y0 + z, y)))
    res = bmesh.ops.convex_hull(tmp, input=tmp.verts[:])
    junk = [g for g in res["geom_interior"] + res["geom_unused"] if isinstance(g, bmesh.types.BMVert)]
    if junk:
        bmesh.ops.delete(tmp, geom=junk, context="VERTS")
    bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces)
    B.m._merge(tmp, colour, Matrix.Identity(4), 0, 1)


def faces(x0, x1, d):
    """(axis, plane, outward sign, a0, a1): front, back, left, right."""
    return [("u", 0, -1, x0, x1), ("u", d, 1, x0, x1), ("v", x0, -1, 0, d), ("v", x1, 1, 0, d)]


def fb(B, f, t, n, z, st, sn, sz, colour):
    """Box on face f at t along it, centre n proud of the wall plane."""
    if f[0] == "u":
        B.box((st, sn, sz), (t, f[1] + f[2] * n, z), colour)
    else:
        B.box((sn, st, sz), (f[1] + f[2] * n, t, z), colour)


def window(B, f, t, z, ww, wh, frame, shutters=None, mull=True):
    fb(B, f, t, 0.05, z, ww + 0.5, 0.3, wh + 0.5, frame)
    fb(B, f, t, 0.07, z, ww, 0.34, wh, "glass")
    fb(B, f, t, 0.3, z - wh / 2 - 0.3, ww + 0.9, 0.7, 0.3, frame)  # sill
    if mull:
        fb(B, f, t, 0.09, z, 0.18, 0.38, wh, frame)
    if shutters:
        for s in (-1, 1):
            fb(B, f, t + s * (ww * 0.75 + 0.4), 0.08, z + 0.05, ww * 0.5, 0.3, wh + 0.2, shutters)


def row(B, f, z, ww, wh, frame, pitch, blocked=(), shutters=None, mull=True):
    """Windows along a face, spread through the gaps left between blocked (door, garage...) intervals."""
    span = ww + (ww * 1.1 + 0.8 if shutters else 0.5)
    free = [(f[3] + 0.6, f[4] - 0.6)]
    for b0, b1 in sorted(blocked):
        free = [p for a, c in free for p in ((a, min(c, b0)), (max(a, b1), c)) if p[1] - p[0] > 0.1]
    out = []
    for a, c in free:
        n = int((c - a) // pitch)
        if n == 0 and c - a >= span + 0.6:
            n = 1
        for i in range(n):
            t = a + (c - a) * (i + 0.5) / n
            window(B, f, t, z, ww, wh, frame, shutters, mull)
            out.append(t)
    return out


def body(B, x0, x1, d, top, ground, wall, plinth):
    B.box((x1 - x0, d, top), ((x0 + x1) / 2, d / 2, top / 2), wall)
    pz = max(ground + 0.6, 0.8)
    B.box((x1 - x0 + 0.4, d + 0.4, pz + 1.5), ((x0 + x1) / 2, d / 2, (pz - 1.5) / 2), plinth)


def band(B, x0, x1, d, z, colour, t=0.5):
    B.box((x1 - x0 + 0.3, d + 0.3, t), ((x0 + x1) / 2, d / 2, z), colour)


def door(B, u, ground, colour, frame="white", w=3.6, h=7.0, step=True):
    f = ("u", 0, -1)
    fb(B, f, u, 0.05, ground + (h + 0.2) / 2, w + 0.8, 0.4, h + 0.6, frame)
    fb(B, f, u, 0.1, ground + h / 2, w, 0.45, h, colour)
    fb(B, f, u + w * 0.32, 0.45, ground + h * 0.48, 0.4, 0.3, 0.4, "gold")
    fb(B, f, u, 0.1, ground + h - 1.0, w - 1.2, 0.5, 1.0, "glass")  # light in the door
    if step:
        B.box((w + 1.6, 1.8, ground + 1.0), (u, -0.7, (ground - 1) / 2), "concrete")


def garage(B, u, ground, frame, colour):
    f = ("u", 0, -1)
    fb(B, f, u, 0.05, ground + 3.4, 9.0, 0.4, 7.2, frame)
    fb(B, f, u, 0.1, ground + 3.2, 8.2, 0.45, 6.4, colour)
    for k in range(5):
        fb(B, f, u, 0.12, ground + 0.8 + k * 1.2, 8.0, 0.5, 0.14, "grey")
    B.box((9.4, 1.8, ground + 1.0), (u, -0.7, (ground - 1) / 2), "concrete")  # apron


def awning(B, x0, x1, z, c1, c2, depth=3.2):
    """Stripy awning on the front, its bottom at z."""
    n = max(2, round((x1 - x0) / 1.6))
    sw = (x1 - x0) / n
    for i in range(n):
        c = c1 if i % 2 == 0 else c2
        t = x0 + sw * (i + 0.5)
        B.wedge((sw, depth, 1.2), (t, 0.2 - depth / 2, z + 0.6), c, down="-v")
        B.box((sw, 0.15, 0.7), (t, 0.2 - depth + 0.075, z - 0.35), c)  # valance


def shopfront(B, x0, x1, ground, trim, door_colour, awn, door_here=True):
    """Shop window, glazed door at the right end, stripy awning over the window. Returns the door's u."""
    f = ("u", 0, -1)
    du = x1 - 2.6
    g0, g1 = x0 + 0.4, (du - 2.5 if door_here else x1 - 0.4)
    if g1 - g0 > 2:
        gm, gl = (g0 + g1) / 2, g1 - g0
        fb(B, f, gm, 0.05, ground + 3.9, gl, 0.5, 6.2, trim)
        fb(B, f, gm, 0.08, ground + 4.0, gl - 0.8, 0.55, 5.2, "glass")
        fb(B, f, gm, 0.1, ground + 0.4, gl, 0.6, 0.8, trim)  # stall riser
        awning(B, g0 - 0.2, g1 + 0.2, ground + 7.7, *awn)
    if door_here:
        door(B, du, ground, door_colour, trim)
    return du


def hanging_sign(B, u, ground, colour):
    B.box((0.3, 2.4, 0.3), (u, -1.0, ground + 8.2), "black")  # bracket
    B.box((0.25, 1.8, 1.6), (u, -1.4, ground + 7.2), colour)


def gable(B, x0, x1, d, top, s, roof, wall, o=1.2, og=0.6, thick=0.9, along="u", attic=None):
    """Gable roof: two sloped slabs over a wall-coloured attic prism. along = ridge direction. Returns ridge z."""
    if along == "u":
        L, D = x1 - x0, d

        def P(a, b, z):
            return (x0 + a, b, z)
    else:
        L, D = d, x1 - x0

        def P(a, b, z):
            return (x0 + b, a, z)

    R = s * D / 2
    hull(B, [P(a, b, z) for a in (0, L) for b, z in ((0, top), (D, top), (D / 2, top + R))], wall)
    for side in (0, 1):
        b0, b1 = (-o, D / 2) if side == 0 else (D / 2, D + o)
        pts = []
        for a in (-og, L + og):
            for b in (b0, b1):
                pz = top + s * (b if side == 0 else D - b)
                pts += [P(a, b, pz - 0.3), P(a, b, pz + thick - 0.3)]
        hull(B, pts, roof)
    cz = top + R + thick - 0.3
    if along == "u":
        B.box((L + 2 * og + 0.2, 0.9, 0.7), (x0 + L / 2, d / 2, cz), "darkbrown")
    else:
        B.box((0.9, L + 2 * og + 0.2, 0.7), (x0 + D / 2, d / 2, cz), "darkbrown")
    if attic and along == "v" and 0.65 * R > 2.4 + 1.6 * s:  # a window in the street-facing gable
        for f in faces(x0, x1, d)[:2]:
            window(B, f, x0 + D / 2, top + R * 0.33, 2.4, 2.6, attic, mull=False)
    return top + R


def hip(B, x0, x1, d, top, s, roof, o=1.2):
    w = x1 - x0
    ze = top - o * s
    pts = []
    for u, v in ((x0 - o, -o), (x1 + o, -o), (x1 + o, d + o), (x0 - o, d + o)):
        pts += [(u, v, ze), (u, v, ze - 0.5)]
    m = min(w, d) / 2
    R = s * m
    if abs(w - d) < 0.3:
        pts.append((x0 + w / 2, d / 2, top + R))
    elif w > d:
        pts += [(x0 + m, d / 2, top + R), (x1 - m, d / 2, top + R)]
    else:
        pts += [(x0 + w / 2, m, top + R), (x0 + w / 2, d - m, top + R)]
    hull(B, pts, roof)
    return top + R


def parapet(B, x0, x1, d, top, colour, h=1.6):
    """A rim round a flat roof (four boxes, side ones tucked between the front and back ones)."""
    w = x1 - x0
    cz = top - 0.4 + h / 2
    for v in (0.1, d - 0.1):
        B.box((w + 0.6, 0.8, h), ((x0 + x1) / 2, v, cz), colour)
    for u in (x0 + 0.1, x1 - 0.1):
        B.box((0.8, d - 0.8, h), (u, d / 2, cz), colour)
    return top - 0.4 + h


def chimney(B, u, v, top, ridge, colour="brick"):
    hh = ridge + 2.5 - (top - 1)
    B.box((2.2, 2.2, hh), (u, v, top - 1 + hh / 2), colour)
    B.box((2.8, 2.8, 0.5), (u, v, ridge + 2.5), "charcoal")
    B.cyl(0.4, 1.2, (u + 0.5, v, ridge + 3.3), "rust", segments=6)


def roof_for(B, rng, x0, x1, d, top, s, roof, wall, kind, attic, **kw):
    """Pitched roof of the given kind; returns (ridge z, chimney spot)."""
    w = x1 - x0
    if kind == "hip":
        return hip(B, x0, x1, d, top, s, roof, kw.get("o", 1.2)), (x0 + w * 0.3, d * 0.6)
    along = "u" if w >= d else "v"
    if 0.75 < w / d < 1.33 and rng.random() < 0.3:
        along = "v" if along == "u" else "u"
    ridge = gable(B, x0, x1, d, top, s, roof, wall, along=along, attic=attic, **kw)
    if along == "u":
        return ridge, (rng.choice((x0 + 2.0, x1 - 2.0)), d / 2 + 1.4)
    return ridge, (x0 + w / 2 + 1.4, d - 2.0)


def floors(b, top, ground):
    f = max(1, b["f"])
    return f, (top - ground) / f


# ---------------------------------------------------------------------------------------------------- suburbs


def suburbs(B, b, w, d, top, ground, rng, has_door):
    wall = rng.choice(["coral", "skyblue", "yellow", "pink", "teal", "cream", "white", "lime", "orange", "lightgrey",
                       "brick", "tan"])
    roof = rng.choice(["red", "charcoal", "brown", "navy", "darkgreen", "darkbrown", "teal", "rust"])
    trim = "white" if wall not in ("white", "cream", "lightgrey") else rng.choice(["navy", "charcoal", "teal"])
    f, fh = floors(b, top, ground)
    body(B, 0, w, d, top, ground, wall, rng.choice(["stone", "brick", "concrete"]))
    F = faces(0, w, d)
    blocked = []
    if w >= 20 and rng.random() < 0.55:
        left = rng.random() < 0.5
        gu = 5.4 if left else w - 5.4
        garage(B, gu, ground, trim, rng.choice(["lightgrey", "white", "wood", "grey"]))
        blocked.append((gu - 4.8, gu + 4.8))
        lo, hi = (10.2, w - 1) if left else (1, w - 10.2)
        du = (lo + hi) / 2 + rng.uniform(-0.2, 0.2) * (hi - lo)
    else:
        du = w * rng.uniform(0.35, 0.65)
    porch = has_door and rng.random() < 0.55
    if has_door:
        door(B, du, ground, rng.choice(DOORS), trim, step=not porch)
        blocked.append((du - 2.6, du + 2.6))
    if porch:
        pz = min(ground + 7.7, top - 2.2)
        B.box((7.0, 3.6, ground + 1.0), (du, -1.6, (ground - 1) / 2), rng.choice(["wood", "concrete", "stone"]))
        B.wedge((7.2, 3.6, 1.0), (du, -1.6, pz + 0.5), roof, down="-v")
        for sx in (-1, 1):
            B.cyl(0.25, pz - ground, (du + sx * 3.0, -2.9, (pz + ground) / 2), trim, segments=8)
        blocked[-1] = (du - 3.6, du + 3.6)
    # bay window in the widest free stretch of the ground-floor front
    gaps = [(0.6, w - 0.6)]
    for b0, b1 in sorted(blocked):
        gaps = [p for a, c in gaps for p in ((a, min(c, b0)), (max(a, b1), c)) if p[1] - p[0] > 0.1]
    wide = max(gaps, key=lambda p: p[1] - p[0], default=None)
    if wide and wide[1] - wide[0] >= 7.5 and rng.random() < 0.5:
        bu = (wide[0] + wide[1]) / 2
        z0 = ground + 1.2
        B.box((5.4, 1.8, 5.0), (bu, -0.7, z0 + 2.5), trim)
        B.box((4.4, 0.2, 3.6), (bu, -1.65, z0 + 2.6), "glass")
        for sx in (-1, 1):
            B.box((0.2, 1.0, 3.6), (bu + sx * 2.75, -0.9, z0 + 2.6), "glass")
        B.wedge((5.8, 2.2, 1.2), (bu, -1.0, z0 + 5.6), roof, down="-v")
        blocked.append((bu - 3.0, bu + 3.0))
    for k in range(f):
        z = ground + k * fh + min(4.6, fh * 0.48)
        for i, fc in enumerate(F):
            row(B, fc, z, 2.8, 3.4, trim, 7.0, blocked if (k == 0 and i == 0) else ())
        if k:
            band(B, 0, w, d, ground + k * fh, trim)
    kind = rng.choice(["gable", "gable", "hip"])
    ridge, spot = roof_for(B, rng, 0, w, d, top, rng.uniform(0.5, 0.75), roof, wall, kind, trim)
    if rng.random() < 0.6:
        chimney(B, spot[0], spot[1], top, ridge, rng.choice(["brick", "stone"]))


# ---------------------------------------------------------------------------------------------------- millbrook


def millbrook(B, b, w, d, top, ground, rng, has_door):
    stone = rng.random() < 0.3
    wall = "stone" if stone else rng.choice(["cream", "cream", "white", "tan", "yellow", "brick"])
    timber = not stone and wall != "brick" and rng.random() < 0.7
    thatch = rng.random() < 0.5
    roof = rng.choice(["tan", "sand", "wood"]) if thatch else rng.choice(["brick", "brown", "charcoal", "red", "darkbrown"])
    trim = "darkbrown" if timber else rng.choice(["white", "darkgreen", "navy", "wood"])
    shutters = rng.choice([None, "darkgreen", "navy", "red", "wood"]) if not timber else None
    f, fh = floors(b, top, ground)
    body(B, 0, w, d, top, ground, wall, "stone")
    F = faces(0, w, d)
    shop = has_door and (f >= 2 or w >= 15) and rng.random() < 0.45
    blocked = []
    if shop:
        du = shopfront(B, 0.8, w - 0.8, ground, trim, rng.choice(DOORS), rng.choice(AWNS))
        hanging_sign(B, w - 0.6, ground, rng.choice(SIGNS))
        blocked.append((0, w))
    elif has_door:
        du = w * rng.uniform(0.35, 0.65)
        door(B, du, ground, rng.choice(DOORS), trim, w=3.4, h=6.8)
        B.wedge((5.0, 1.8, 0.8), (du, -0.7, min(ground + 8.0, top - 2.0)), roof, down="-v")  # door hood
        blocked.append((du - 2.5, du + 2.5))
    rows = []
    for k in range(f):
        z = ground + k * fh + min(4.4, fh * 0.48)
        rows.append([row(B, fc, z, 2.6, 3.0, trim, 6.5, blocked if (k == 0 and i == 0) else (), shutters)
                     for i, fc in enumerate(F)])
        if k:
            band(B, 0, w, d, ground + k * fh, trim if timber else "stone")
    if timber:  # posts between windows, corner posts, rails at each floor
        band(B, 0, w, d, ground + 0.9, "darkbrown")
        band(B, 0, w, d, top - 0.5, "darkbrown")
        for cu in (-0.1, w + 0.1):
            for cv in (-0.1, d + 0.1):
                B.box((0.6, 0.6, top - ground), (cu, cv, (top + ground) / 2), "darkbrown")
        for k, per in enumerate(rows):
            for i, ts in enumerate(per):
                for a, c in zip(ts, ts[1:]):
                    m = (a + c) / 2
                    if k == 0 and i == 0 and any(b0 - 0.5 < m < b1 + 0.5 for b0, b1 in blocked):
                        continue
                    fb(B, F[i], m, 0.1, ground + (k + 0.5) * fh, 0.5, 0.4, fh, "darkbrown")
    kind = rng.choice(["gable", "gable", "hip"]) if thatch else rng.choice(["gable", "gable", "gable", "hip"])
    o = 1.6 if thatch else 1.0
    ridge, spot = roof_for(B, rng, 0, w, d, top, rng.uniform(0.8, 1.1), roof, wall, kind, trim, o=o,
                           thick=1.6 if thatch else 0.8)
    if rng.random() < 0.8:
        chimney(B, spot[0], spot[1], top, ridge, "stone" if stone or thatch else "brick")


# ---------------------------------------------------------------------------------------------------- gullhaven


def gullhaven(B, b, w, d, top, ground, rng, has_door):
    wall = rng.choice(["skyblue", "pink", "yellow", "lime", "teal", "coral", "white", "cream", "orange", "skyblue"])
    roof = rng.choice(["charcoal", "navy", "red", "darkgreen", "grey", "teal"])
    trim = "white" if wall not in ("white", "cream") else rng.choice(["navy", "teal", "red"])
    f, fh = floors(b, top, ground)
    lean = w >= 15 and rng.random() < 0.55
    bw = w - 4.5 if lean else w
    body(B, 0, bw, d, top, ground, wall, "stone")
    F = faces(0, bw, d)
    z = ground + 1.3
    while z < top - 0.5:  # weatherboard: one ledge round the whole house every 1.3
        band(B, 0, bw, d, z, wall, t=0.45)
        z += 1.3
    for cu in (-0.1, bw + 0.1):
        for cv in (-0.1, d + 0.1):
            B.box((0.7, 0.7, top - ground), (cu, cv, (top + ground) / 2), trim)
    shop = has_door and bw >= 12 and rng.random() < 0.45
    blocked = []
    du = bw * rng.uniform(0.35, 0.65)
    if shop:
        du = shopfront(B, 0.8, bw - 0.8, ground, trim, rng.choice(DOORS), rng.choice(AWNS))
        if f >= 2:
            fb(B, F[0], bw / 2, 0.35, ground + 9.8, bw * 0.7, 0.5, 1.6, rng.choice(SIGNS))
        else:
            hanging_sign(B, bw - 0.6, ground, rng.choice(SIGNS))
        blocked.append((0, bw))
    elif has_door:
        door(B, du, ground, rng.choice(DOORS), trim, w=3.4, h=6.8)
        blocked.append((du - 2.4, du + 2.4))
    for k in range(f):
        zc = ground + k * fh + min(4.4, fh * 0.48)
        for i, fc in enumerate(F):
            row(B, fc, zc, 2.4, 3.4, trim, 6.0, blocked if (k == 0 and i == 0) else ())
    if lean:  # open lean-to on the right with lobster pots, crates and buoys
        lz = min(ground + 7.6, top - 2.5)
        B.box((4.5, d + 0.2, ground + 1.2), (bw + 2.25, d / 2, (ground - 1) / 2 + 0.1), "concrete")
        B.wedge((d + 0.8, 5.1, 1.4), (bw + 2.25, d / 2, lz + 0.7), roof, down="+u")
        for cv in (0.5, d - 0.5):
            B.cyl(0.25, lz - ground, (w - 0.4, cv, (lz + ground) / 2), "wood", segments=8)
        v = 0.9
        while v < d - 1.5:
            n = rng.randint(1, 3)
            for k in range(n):
                c = rng.choice(["rust", "orange", "teal", "wood", "darkgreen"])
                B.box((1.5, 1.5, 1.1), (bw + 1.4 + (k % 2) * 0.3, v + 0.75, ground + 0.75 + k * 1.1), c)
            v += 2.0
        for cv in (d * 0.3, d * 0.6):
            B.cyl(0.5, 1.0, (bw + 0.6, cv, ground + 5.0), rng.choice(["orange", "red", "yellow"]), segments=8)
    along = "v" if bw <= 18 or rng.random() < 0.3 else "u"
    s = rng.uniform(1.0, 1.35) if along == "v" else rng.uniform(0.8, 1.0)
    if along == "v":
        ridge = gable(B, 0, bw, d, top, s, roof, wall, along="v", attic=trim)
        spot = (bw / 2 + 1.4, d - 2.0)
    else:
        ridge = gable(B, 0, bw, d, top, s, roof, wall, along="u")
        spot = (rng.choice((2.0, bw - 2.0)), d / 2 + 1.4)
    if rng.random() < 0.5:
        chimney(B, spot[0], spot[1], top, ridge, rng.choice(["brick", "stone", "white"]))


# ---------------------------------------------------------------------------------------------------- beach


def terrace(B, w, d, top, rng, trim):
    """Rooftop terrace: glass rail, stair hut, umbrellas, loungers, sometimes a pool."""
    rim = parapet(B, 0, w, d, top, trim, h=1.4)
    for v in (0.1, d - 0.1):
        B.box((w + 0.2, 0.3, 1.0), (w / 2, v, rim + 0.5), "tint")
    for u in (0.1, w - 0.1):
        B.box((0.3, d - 1.0, 1.0), (u, d / 2, rim + 0.5), "tint")
    B.box((5, 4.5, 3.4), (w - 3.5, d - 3.2, top + 1.7), trim)  # stair hut
    B.box((5.6, 5.1, 0.5), (w - 3.5, d - 3.2, top + 3.6), "charcoal")
    pool = min(w, d) > 22 and rng.random() < 0.5
    if pool:
        pw, pd = w * 0.4, d * 0.35
        B.box((pw + 1.2, pd + 1.2, 0.6), (w * 0.35, d * 0.4, top + 0.3), "white")
        B.box((pw, pd, 0.5), (w * 0.35, d * 0.4, top + 0.4), "water")
    n = rng.randint(1, 3)
    for i in range(n):
        u = w * (0.2 + 0.3 * i) if not pool else w * 0.78
        v = 3.5 if not pool else 3.5 + i * 5
        if v > d - 8:
            break
        B.cyl(0.15, 3.0, (u, v, top + 1.5), "white", segments=6)
        B.cyl(2.4, 1.0, (u, v, top + 3.3), rng.choice(["red", "yellow", "teal", "pink", "orange"]), r2=0.2, segments=8)
        B.box((1.4, 3.4, 0.6), (u + 2.6, v + 0.5, top + 0.3), "white")  # lounger


def beach_shop(B, b, w, d, top, ground, rng, has_door, wall, trim):
    F = faces(0, w, d)
    bays = max(1, int(w // 14))
    awn = rng.choice(AWNS)
    du = None
    for i in range(bays):
        x0, x1 = i * w / bays + 0.4, (i + 1) * w / bays - 0.4
        here = has_door and i == bays - 1
        r = shopfront(B, x0, x1, ground, trim, rng.choice(DOORS), awn, door_here=True)
        if here:
            du = r
    rim = parapet(B, 0, w, d, top, trim)
    for fc in F[1:]:
        row(B, fc, ground + min(4.4, (top - ground) * 0.48), 2.8, 3.4, trim, 7.0)
    kind = rng.choice(["surf", "cafe", "sign"])
    if kind == "surf":  # boards stood against the front and a giant one on the roof
        for k in range(3):
            u = 0.9 + k * 1.4
            fb(B, F[0], u, 0.5, ground + 2.8, 1.1, 0.3, 5.6, rng.choice(["yellow", "teal", "coral", "skyblue", "lime"]))
        B.box((2.0, 0.6, 9), (w * 0.5, 1.2, rim + 4.5), rng.choice(["yellow", "teal", "coral", "pink"]))
        B.box((0.4, 0.7, 7.0), (w * 0.5, 1.2, rim + 4.5), "white")  # stringer
    elif kind == "cafe":  # an ice cream on the roof
        B.cyl(0.2, 4.0, (w * 0.5, 1.6, rim + 2.0), "tan", r2=1.5, segments=10)
        B.cyl(1.6, 1.8, (w * 0.5, 1.6, rim + 4.9), rng.choice(["pink", "cream", "lime", "brown"]), r2=0.7, segments=10)
    B.box((w * 0.6, 0.6, 2.6), (w / 2, 0.1, rim + 1.3), rng.choice(SIGNS))  # sign board on the parapet


def beach(B, b, w, d, top, ground, rng, has_door):
    wall = rng.choice(["pink", "skyblue", "yellow", "teal", "white", "cream", "coral", "lime", "orange", "white"])
    trim = "white" if wall not in ("white", "cream") else rng.choice(["teal", "navy", "coral", "skyblue"])
    f, fh = floors(b, top, ground)
    body(B, 0, w, d, top, ground, wall, rng.choice(["sand", "concrete", "white"]))
    if f == 1:
        return beach_shop(B, b, w, d, top, ground, rng, has_door, wall, trim)
    F = faces(0, w, d)
    blocked = []
    balc = rng.choice(["strip", "each", "each", None])
    shop = has_door and rng.random() < 0.6
    if shop:
        du = shopfront(B, 0.8, w - 0.8, ground, trim, rng.choice(DOORS), rng.choice(AWNS))
        blocked.append((0, w))
        if balc is None:
            fb(B, F[0], w / 2, 0.35, ground + 9.6, w * 0.6, 0.5, 1.8, rng.choice(SIGNS))
    elif has_door:
        du = w * rng.uniform(0.35, 0.65)
        door(B, du, ground, rng.choice(["glass", "tint"] + DOORS[:3]), trim, w=4.4, h=7.0)
        B.box((7.0, 3.0, 0.5), (du, -1.3, ground + 7.9), trim)  # canopy
        blocked.append((du - 3.6, du + 3.6))
    rail = rng.choice(["tint", "white", "glass"])
    for k in range(f):
        z = ground + k * fh + min(4.6, fh * 0.48)
        ts = []
        for i, fc in enumerate(F):
            r = row(B, fc, z, 3.0, 4.4, trim, 6.5, blocked if (k == 0 and i == 0) else (), mull=(i == 0))
            if i == 0:
                ts = r
        if k == 0 or balc is None:
            continue
        zf = ground + k * fh
        spans = [(w / 2, w - 1.0)] if balc == "strip" else [(t, 4.6) for t in ts]
        for cu, bw in spans:
            B.box((bw, 2.6, 0.5), (cu, -1.1, zf - 0.25), "white")
            B.box((bw, 0.2, 1.3), (cu, -2.25, zf + 0.65), rail)
            B.box((bw + 0.2, 0.3, 0.2), (cu, -2.25, zf + 1.4), trim)
    if rng.random() < 0.25:  # a low terracotta hip for some
        hip(B, 0, w, d, top, 0.35, rng.choice(["orange", "coral", "red"]))
    else:
        terrace(B, w, d, top, rng, trim)


def building(B, b, w, d, top, ground, rng, door):
    {"suburbs": suburbs, "millbrook": millbrook, "gullhaven": gullhaven, "beach": beach}[b["s"]](
        B, b, w, d, top, ground, rng, door)
