"""Port City and Industrial buildings: chunky, colourful industry. Corrugated sheds in bold cladding on painted
steel frames, sawtooth factories, stack-and-tank works, brick harbour warehouses with loft doors, port offices with a
harbour-master lookout, and a customs house. Ported from art/assets/world.py warehouse(), container(), portacabin()
and the Docks_/Site_ props. Every loading door has hazard posts and a person door beside it (or a wicket in it).

Depths on a face (front face of each box, studs out from the wall plane), kept distinct so nothing z-fights:
ribs 0.3, corner posts 0.35, dado/eaves 0.4, strip frame 0.6, strip glass 0.7, mullions 0.85, frame columns 0.95,
boards 0.5/0.75, roller leaf 0.65, slats 0.8, door frame 0.8, door leaf 0.9, hazard bands/header 1.0."""

import math

from world_roads import to_blender

PORT_WALLS = ["brick", "brick", "rust", "navy", "blue", "skyblue", "teal", "cream", "stone", "coral", "yellow"]
CLAD = ["teal", "skyblue", "blue", "navy", "coral", "yellow", "cream", "lightgrey", "rust", "pink", "white"]
FRAMES = ["navy", "charcoal", "yellow", "white", "teal", "blue", "coral"]
LEAVES = ["lightgrey", "steel", "white", "skyblue", "navy", "teal", "coral"]
DOORS = ["navy", "teal", "coral", "skyblue", "charcoal", "blue"]
NUMBERS = ["navy", "coral", "teal", "charcoal", "blue", "yellow"]


def side_len(r, s):
    return r[2] if s < 2 else r[3]


def F(B, r, s, t, out, z, along, thick, h, col):
    """Box on face s of rect r = (u0, v0, w, d): s 0 front (v=v0), 1 back, 2 left (u=u0), 3 right. t runs along the
    face from its start; out is the box centre's distance outside the wall plane."""
    u0, v0, w, d = r
    if s == 0:
        B.box((along, thick, h), (u0 + t, v0 - out, z), col)
    elif s == 1:
        B.box((along, thick, h), (u0 + t, v0 + d + out, z), col)
    elif s == 2:
        B.box((thick, along, h), (u0 - out, v0 + t, z), col)
    else:
        B.box((thick, along, h), (u0 + w + out, v0 + t, z), col)


def grow(r, e):
    return (r[0] - e, r[1] - e, r[2] + 2 * e, r[3] + 2 * e)


def ring(B, r, e, z0, z1, col):
    """A solid box over rect r grown by e on every side, from z0 to z1."""
    B.box((r[2] + 2 * e, r[3] + 2 * e, z1 - z0), (r[0] + r[2] / 2, r[1] + r[3] / 2, (z0 + z1) / 2), col)


def slab(B, size, at, col, down, deg):
    """A box tilted deg about its across axis, falling toward `down` (as Builder.wedge): roof sheeting."""
    sign = -1.0 if down[0] == "-" else 1.0
    t = B.v if down[1] == "v" else B.u
    tx, tz = t[0] * sign, t[1] * sign
    x = B.o[0] + B.u[0] * at[0] + B.v[0] * at[1]
    z = B.o[1] + B.u[1] * at[0] + B.v[1] * at[1]
    yaw = math.degrees(math.atan2(-tx, -tz))
    B.m.box(size, to_blender((x, B.y0 + at[2], z)), col, rot=(-deg, 0, yaw), bevel=0)


# ---------------------------------------------------------------- walls


def ribs(B, r, sides, z0, z1, col, pitch=3.0):
    """Corrugated cladding: proud vertical ribs."""
    for s in sides:
        L = side_len(r, s)
        n = max(1, int((L - 3) / pitch))
        for i in range(n + 1):
            F(B, r, s, 1.5 + (L - 3) * i / n, 0.1, (z0 + z1) / 2, 0.5, 0.4, z1 - z0, col)


def strip(B, r, s, z, h, frame, t0=None, t1=None):
    """A ribbon window with mullions."""
    L = side_len(r, s)
    t0 = 2.0 if t0 is None else t0
    t1 = L - 2.0 if t1 is None else t1
    if t1 - t0 < 3:
        return
    mid, n = (t0 + t1) / 2, max(1, round((t1 - t0) / 6))
    F(B, r, s, mid, 0.35, z, t1 - t0, 0.5, h + 0.8, frame)
    F(B, r, s, mid, 0.45, z, t1 - t0 - 0.8, 0.5, h, "tintdark")
    for i in range(1, n):
        F(B, r, s, t0 + (t1 - t0) * i / n, 0.6, z, 0.4, 0.5, h, frame)


def clad_block(B, r, ztop, ground, clad, frame, rng, rib_sides=(0, 1, 2, 3), columns=True):
    """A corrugated block on a painted steel frame: body, concrete dado, ribs, corner posts, eaves beam."""
    u0, v0, w, d = r
    B.box((w, d, ztop), (u0 + w / 2, v0 + d / 2, ztop / 2), clad)
    dado = rng.choice(["concrete", "grey", "brick", "charcoal"])
    ring(B, r, 0.4, 0.0, ground + 2.0, dado)
    ribs(B, r, rib_sides, ground + 1.6, ztop - 0.6, clad)
    for cu, cv in ((0.25, 0.25), (w - 0.25, 0.25), (0.25, d - 0.25), (w - 0.25, d - 0.25)):
        B.box((1.2, 1.2, ztop - 0.6), (u0 + cu, v0 + cv, (ztop - 0.6) / 2), frame)
    ring(B, r, 0.4, ztop - 1.0, ztop + 0.2, frame)
    if columns:  # portal frame columns on the sides and back
        for s in (1, 2, 3):
            if s not in rib_sides:
                continue
            L = side_len(r, s)
            n = int(L // 13)
            for i in range(1, n + 1):
                F(B, r, s, L * i / (n + 1), 0.5, (ground + 2.0 + ztop - 1.0) / 2, 0.9, 0.9, ztop - ground - 3.0, frame)


def grid(B, r, z0, z1, wall, glass, frame, pitch=6.0, win_w=3.0, win_h=5.0):
    """Punched-window walls: a glass core, a solid band between each floor's windows, piers between windows,
    painted lintels and sills, square corner piers. Returns the corner pier half-width (how far they stick out)."""
    u0, v0, w, d = r
    B.box((w - 0.6, d - 0.6, z1 - z0), (u0 + w / 2, v0 + d / 2, (z0 + z1) / 2), glass)
    nf = max(1, round((z1 - z0) / 10))
    fh = (z1 - z0) / nf
    edges = [z0]
    for k in range(nf):
        c = z0 + k * fh + fh / 2
        edges += [c - win_h / 2, c + win_h / 2]
        ring(B, r, 0.4, c - win_h / 2 - 0.2, c - win_h / 2 + 0.2, frame)  # sill
        ring(B, r, 0.1, c + win_h / 2 - 0.3, c + win_h / 2 + 0.3, frame)  # painted steel lintel
    edges.append(z1)
    for a, b in zip(edges[0::2], edges[1::2]):
        ring(B, r, 0.0, a, b, wall)
    pw = 0.0
    for s in range(4):
        L = side_len(r, s)
        n = max(1, round(L / pitch))
        pw = max(pw, L / n - win_w)
        for i in range(1, n):
            F(B, r, s, L * i / n, 0.0, (z0 + z1) / 2, L / n - win_w, 0.6, z1 - z0 + 0.6, wall)
    pw = max(1.0, min(pw, 3.0))
    for cu, cv in ((0, 0), (w, 0), (0, d), (w, d)):
        B.box((pw, pw, z1 - z0 + 0.6), (u0 + cu, v0 + cv, (z0 + z1) / 2), wall)
    return pw / 2


def board(B, r, s, t, z, bw, bh, col, num):
    """A blank number board: a panel with a bold square on it (no text)."""
    F(B, r, s, t, 0.25, z, bw, 0.5, bh, col)
    F(B, r, s, t, 0.5, z, bh * 0.6, 0.5, bh * 0.6, num)


# ---------------------------------------------------------------- doors


def person_door(B, r, t, z0, col, frame="white", canopy="charcoal"):
    F(B, r, 0, t, 0.45, z0 + 3.8, 4.6, 0.7, 7.6, frame)
    F(B, r, 0, t, 0.6, z0 + 3.5, 3.8, 0.6, 7.0, col)
    F(B, r, 0, t, 0.95, z0 + 5.0, 1.6, 0.2, 2.0, "glass")
    F(B, r, 0, t + 1.25, 0.95, z0 + 3.3, 0.3, 0.3, 1.2, "chrome")
    F(B, r, 0, t, 1.2, z0 + 8.3, 6.0, 2.6, 0.5, canopy)
    F(B, r, 0, t, 0.6, z0 + 7.85, 1.4, 0.6, 0.5, "headlight")  # door lamp


def roller(B, r, t, z0, rw, rh, leaf, wicket=None):
    """A big roller door with hazard-striped posts and header, slats, and bollards out front."""
    slat = "grey" if leaf in ("steel", "lightgrey") else "steel"
    F(B, r, 0, t, 0.4, z0 + rh / 2, rw, 0.5, rh, leaf)
    k = z0 + 1.0
    while k < z0 + rh - 0.5:
        F(B, r, 0, t, 0.7, k, rw - 0.2, 0.2, 0.25, slat)
        k += 1.3
    for sx in (-1, 1):
        pt = t + sx * (rw / 2 + 0.4)
        F(B, r, 0, pt, 0.5, z0 + (rh + 0.6) / 2, 0.8, 0.8, rh + 0.6, "yellow")
        k = z0 + 0.8
        while k < z0 + rh - 0.6:
            F(B, r, 0, pt, 0.5, k, 1.0, 1.0, 0.6, "black")
            k += 1.6
        B.cyl(0.45, 2.6, (r[0] + t + sx * (rw / 2 + 1.4), r[1] - 2.6, z0 + 1.3), "yellow", segments=8)
        B.cyl(0.5, 0.5, (r[0] + t + sx * (rw / 2 + 1.4), r[1] - 2.6, z0 + 2.0), "black", segments=8)
    hw = rw + 1.6
    F(B, r, 0, t, 0.5, z0 + rh + 0.6, hw, 1.0, 1.2, "yellow")
    n = int(hw / 1.6)
    for i in range(n):
        if i % 2 == 0:
            F(B, r, 0, t - hw / 2 + hw * (i + 0.5) / n, 0.55, z0 + rh + 0.6, hw / n, 1.2, 1.4, "black")
    if wicket:  # a person door in the roller door
        F(B, r, 0, t, 0.85, z0 + 3.6, 4.4, 0.5, 7.2, "white")
        F(B, r, 0, t, 1.0, z0 + 3.4, 3.6, 0.5, 6.8, wicket)
        F(B, r, 0, t + 1.2, 1.3, z0 + 3.3, 0.3, 0.3, 1.2, "chrome")


def loading_front(B, r, ground, top_free, rng, leaf, doorcol, frame):
    """Roller doors plus a person door across the front of rect r. top_free: highest z the doors may reach.
    Returns the z of the top of the doors."""
    w = r[2]
    rh = max(6.0, min(11.0, top_free - ground - 1.6))
    if w < 18:  # narrow: one roller door with a wicket door in it
        rw = min(w - 4.0, 9.0)
        roller(B, r, w / 2, ground, rw, rh, leaf, wicket=doorcol)
        return ground + rh + 1.2
    rw = min(12.0, max(7.0, (w - 10) * (0.45 if w > 40 else 0.6)))
    if w > 40:  # two roller doors, the person door between them
        for t in (w * 0.27, w * 0.73):
            roller(B, r, t, ground, min(rw, w * 0.27 - 4.0), rh, leaf)
        person_door(B, r, w / 2, ground, doorcol, canopy=frame)
    else:
        left = rng.random() < 0.5
        span = rw + 1.6 + 1.0 + 4.6
        start = (w - span) / 2
        rt = start + rw / 2 + 0.8 if left else w - start - rw / 2 - 0.8
        pt = rt + (rw / 2 + 0.8 + 1.0 + 2.3) * (1 if left else -1)
        roller(B, r, rt, ground, rw, rh, leaf)
        person_door(B, r, pt, ground, doorcol, canopy=frame)
    return ground + rh + 1.2


# ---------------------------------------------------------------- roofs and roof kit


def gable(B, r, top, rise, along_u, wall, roof, ov=0.8, th=0.5):
    """Gable roof on rect r. along_u: ridge along u (gable ends on the sides); else ridge along v (a gable end
    on the front). Wall-coloured wedges give the gable triangles; tilted slabs give the overhanging sheeting."""
    u0, v0, w, d = r
    if along_u:
        span, length, lo, hi, axis = d, w, "-v", "+v", "v"
    else:
        span, length, lo, hi, axis = w, d, "-u", "+u", "u"
    half = span / 2
    a = math.atan2(rise, half)
    sl = math.hypot(half, rise) + ov
    for k, down in ((0.25, lo), (0.75, hi)):
        c = (u0 + w / 2, v0 + d * k) if axis == "v" else (u0 + w * k, v0 + d / 2)
        size = (length, half, rise)
        B.wedge(size, (c[0], c[1], top + rise / 2), wall, down=down)
        sgn = -1 if down[0] == "-" else 1
        off = th / 2 - 0.1
        dn = sgn * (math.sin(a) * off + math.cos(a) * ov / 2)  # out along the slope's normal, toward the eave
        dz = math.cos(a) * off - math.sin(a) * ov / 2
        cu, cv = (c[0], c[1] + dn) if axis == "v" else (c[0] + dn, c[1])
        slab(B, (length + 2 * ov, sl, th), (cu, cv, top + rise / 2 + dz), roof, down, math.degrees(a))
    if axis == "v":
        B.box((w + 2 * ov + 0.2, 1.0, 0.8), (u0 + w / 2, v0 + d / 2, top + rise + 0.25), "charcoal")
    else:
        B.box((1.0, d + 2 * ov + 0.2, 0.8), (u0 + w / 2, v0 + d / 2, top + rise + 0.25), "charcoal")


def sawtooth(B, r, top, roof, rng):
    """North-light sawtooth: teeth along v, each tooth's steep glazed face toward the street."""
    u0, v0, w, d = r
    n = max(2, round(d / 9))
    p = d / n
    ht = min(6.0, p * 0.6)
    for i in range(n):
        B.wedge((w, p, ht), (u0 + w / 2, v0 + i * p + p / 2, top + ht / 2), roof, down="+v")
        B.box((w - 1.6, 0.4, ht - 0.8), (u0 + w / 2, v0 + i * p - 0.1, top + ht / 2 + 0.2), "glass")
        B.box((w - 1.0, 0.6, 0.5), (u0 + w / 2, v0 + i * p - 0.2, top + ht - 0.1), "charcoal")  # gutter/cap


def vents(B, r, top, n, rng):
    u0, v0, w, d = r
    for _ in range(n):
        cu, cv = u0 + rng.uniform(3, w - 3), v0 + rng.uniform(3, d - 3)
        B.cyl(0.9, 1.6, (cu, cv, top + 0.8), "steel", segments=8)
        B.cyl(1.1, 1.0, (cu, cv, top + 2.1), "chrome", r2=0.3, segments=8)


def stack(B, cu, cv, z0, h, rad, col, band):
    B.cyl(rad, h, (cu, cv, z0 + h / 2), col, r2=rad * 0.8, segments=10)
    for f in (0.62, 0.86):
        rr = rad * (1 - 0.2 * f) + 0.15
        B.cyl(rr, 1.2, (cu, cv, z0 + h * f), band, segments=10)
    B.cyl(rad * 0.8 + 0.25, 0.8, (cu, cv, z0 + h), "charcoal", segments=10)


def tank(B, cu, cv, z0, rad, h, col, band, hopper):
    if hopper:  # a hopper silo on legs
        legs = min(5.0, h * 0.3)
        for sx in (-1, 1):
            for sy in (-1, 1):
                B.box((0.6, 0.6, legs + 1), (cu + sx * rad * 0.6, cv + sy * rad * 0.6, z0 + (legs + 1) / 2), "charcoal")
        B.cyl(0.8, legs - 1.0, (cu, cv, z0 + 1.0 + (legs - 1.0) / 2), col, r2=rad, segments=12)
        z0, h = z0 + legs, h - legs
    B.cyl(rad, h, (cu, cv, z0 + h / 2), col, segments=12)
    B.cyl(rad, rad * 0.45, (cu, cv, z0 + h + rad * 0.225), col, r2=rad * 0.3, segments=12)
    for f in (0.3, 0.75):
        B.cyl(rad + 0.15, 0.7, (cu, cv, z0 + h * f), band, segments=12)
    B.box((0.9, 0.3, h), (cu, cv - rad - 0.25, z0 + h / 2), "yellow")  # ladder


def plant(B, r, top, rng):
    u0, v0, w, d = r
    B.box((min(10, w * 0.3), min(6, d * 0.3), 3.5), (u0 + w * 0.3, v0 + d * 0.65, top + 1.75), "lightgrey")
    B.box((min(6, w * 0.2), min(5, d * 0.25), 2.4), (u0 + w * 0.7, v0 + d * 0.4, top + 1.2), "grey")


def downpipes(B, r, top, ground, frame):
    for s in (2, 3):
        L = side_len(r, s)
        for t in (0.8 + 0.6, L - 1.4):
            u = r[0] - 0.7 if s == 2 else r[0] + r[2] + 0.7
            B.cyl(0.35, top - ground - 1.0, (u, r[1] + t, ground + (top - ground - 1.0) / 2), frame, segments=6)


# ---------------------------------------------------------------- building types


def shed(B, r, top, ground, rng, door, port=False):
    """Corrugated shed: frame, ribs, clerestory strips, gable roof (gable end to the street or to the sides) or
    flat with a parapet board."""
    clad, frame = rng.choice(CLAD), rng.choice(FRAMES)
    if frame == clad:
        frame = "charcoal"
    clad_block(B, r, top, ground, clad, frame, rng)
    leaf = rng.choice([c for c in LEAVES if c != clad])
    door_top = loading_front(B, r, ground, top - 2.5, rng, leaf, rng.choice(DOORS), frame)
    floors = max(1, int((top - ground) // 10))
    for f in range(floors):
        z = ground + f * 10 + 7.5
        if z + 2 > top - 1.2:
            break
        for s in (1, 2, 3):
            strip(B, r, s, z, 2.2, frame)
        if z - 1.6 > door_top + 0.5:
            strip(B, r, 0, z, 2.2, frame)
    downpipes(B, r, top, ground, frame)
    u0, v0, w, d = r
    roof = rng.choice(["steel", "charcoal", "grey", frame])
    kind = rng.choice(["front", "front", "side", "flat"])
    if kind == "front":
        rise = min(9.0, w * 0.22)
        gable(B, r, top + 0.2, rise, False, clad, roof)
        bh = rise * 0.42
        board(B, r, 0, w / 2, top + 0.2 + rise * 0.3, min(w * 0.3, 12), bh, "white", rng.choice(NUMBERS))
        board(B, r, 1, w / 2, top + 0.2 + rise * 0.3, min(w * 0.3, 12), bh, "white", rng.choice(NUMBERS))
    elif kind == "side":
        rise = min(8.0, d * 0.2)
        gable(B, r, top + 0.2, rise, True, clad, roof)
        if door_top < top - 4.8:
            board(B, r, 0, w / 2, top - 3.0, min(w * 0.5, 18), 2.8, "white", rng.choice(NUMBERS))
        vents(B, (u0 + w * 0.2, v0, w * 0.6, d), top + rise * 0.3, 2, rng)
    else:
        B.box((w - 1.0, d - 1.0, 0.4), (u0 + w / 2, v0 + d / 2, top + 0.3), roof)
        bw = min(w * 0.55, 22)
        F(B, r, 0, w / 2, -0.2, top + 2.2, bw, 0.6, 4.0, frame)  # parapet sign upstand
        board(B, (u0, v0 + 0.0, w, d), 0, w / 2, top + 2.4, bw - 2.0, 2.8, "white", rng.choice(NUMBERS))
        vents(B, r, top + 0.5, 3, rng)
        if rng.random() < 0.5:
            plant(B, r, top + 0.5, rng)
    if not port and rng.random() < 0.35:
        stack(B, u0 + w * 0.8, v0 + d * 0.75, top, rng.uniform(12, 20), 1.6, rng.choice(["brick", "steel"]), "white")


def factory(B, r, top, ground, rng, door):
    """Sawtooth-roofed factory, often with a lower office annex on one end and a chimney."""
    u0, v0, w, d = r
    clad, frame = rng.choice(CLAD), rng.choice(FRAMES)
    if frame == clad:
        frame = "charcoal"
    main = r
    if w > 30 and rng.random() < 0.55:  # office annex holds the person door
        wa = min(16.0, max(10.0, w * 0.28))
        left = rng.random() < 0.5
        ra = (u0, v0, wa, d) if left else (u0 + w - wa, v0, wa, d)
        main = (u0 + wa, v0, w - wa, d) if left else (u0, v0, w - wa, d)
        ha = min(top - 3.0, ground + 10.5) if top > 16 else top - 2.0
        wall = rng.choice(["cream", "white", "brick", "skyblue", "lightgrey"])
        B.box((wa, d, ha), (ra[0] + wa / 2, v0 + d / 2, ha / 2), wall)
        ring(B, ra, 0.4, 0.0, ground + 1.2, "concrete")
        ring(B, ra, 0.5, ha - 0.4, ha + 0.6, frame)
        for s in (0, 1, 2 if left else 3):
            strip(B, ra, s, ground + 5.5, 3.2, "white", 2.0, side_len(ra, s) - (7.5 if s == 0 else 2.0))
        person_door(B, ra, wa - 4.0, ground, rng.choice(DOORS), canopy=frame)
        leaf = rng.choice([c for c in LEAVES if c != clad])
        clad_block(B, main, top, ground, clad, frame, rng, rib_sides=(0, 1, 3 if left else 2))
        rw = min(12.0, main[2] - 6.0)
        roller(B, main, main[2] / 2, ground, rw, max(6.0, min(10.0, top - ground - 3.0)), leaf)
    else:
        clad_block(B, main, top, ground, clad, frame, rng)
        loading_front(B, main, ground, top - 2.5, rng, rng.choice([c for c in LEAVES if c != clad]), rng.choice(DOORS), frame)
    for s in (1, 2, 3):
        if top - 3.0 > ground + 9:
            strip(B, main, s, top - 3.5, 2.0, frame)
    sawtooth(B, main, top + 0.2, rng.choice(["steel", "charcoal", frame, clad]), rng)
    if rng.random() < 0.6:
        stack(B, main[0] + main[2] - 3.0, v0 + d - 3.0, top, rng.uniform(16, 26), 1.8, rng.choice(["brick", "rust", "steel"]), rng.choice(["white", "navy"]))
    downpipes(B, main, top, ground, frame)


def works(B, r, top, ground, rng, door):
    """Process works: a flat-roofed shed on the street, tanks or silos and stacks behind it, a pipe bridge."""
    u0, v0, w, d = r
    df = max(14.0, d * rng.uniform(0.5, 0.6))
    front = (u0, v0, w, df)
    clad, frame = rng.choice(CLAD), rng.choice(FRAMES)
    if frame == clad:
        frame = "charcoal"
    clad_block(B, front, top, ground, clad, frame, rng)
    loading_front(B, front, ground, top - 2.5, rng, rng.choice([c for c in LEAVES if c != clad]), rng.choice(DOORS), frame)
    for s in (2, 3):
        strip(B, front, s, top - 3.5, 2.0, frame)
    B.box((w - 1.0, df - 1.0, 0.4), (u0 + w / 2, v0 + df / 2, top + 0.3), "grey")
    vents(B, front, top + 0.5, 3, rng)
    plant(B, front, top + 0.5, rng)
    # yard behind: a concrete pad with tanks or hopper silos
    back = (u0, v0 + df, w, d - df)
    ring(B, back, -0.2, 0.0, ground + 0.6, "concrete")
    rad = min(6.0, (d - df) / 2 - 1.0)
    n = max(1, int((w - 2) // (2 * rad + 2)))
    hopper = rng.random() < 0.4
    col, band = rng.choice(["white", "lightgrey", "skyblue", "yellow", "cream", "teal"]), rng.choice(["navy", "coral", "charcoal", "blue"])
    th = top + rng.uniform(4, 12)
    for i in range(n):
        cu = u0 + w * (i + 0.5) / n
        tank(B, cu, v0 + df + (d - df) / 2, ground + 0.6, rad, th - ground, col, band, hopper)
    # pipe bridge from the shed's back wall over to the tanks
    zp = top - 3.0
    B.box((w - 4.0, 1.0, 1.0), (u0 + w / 2, v0 + df + 1.6, zp), rng.choice(["coral", "yellow", "teal", "steel"]))
    B.box((w - 4.0, 0.8, 0.8), (u0 + w / 2, v0 + df + 3.0, zp + 1.2), "steel")
    for t in (2.5, w - 2.5):
        B.box((0.8, 0.8, zp + 1.6 - ground), (u0 + t, v0 + df + 2.3, ground + (zp + 1.6 - ground) / 2), frame)
    if rng.random() < 0.7:
        stack(B, u0 + (2.5 if rng.random() < 0.5 else w - 2.5), v0 + d - 2.5, ground + 0.6, top + rng.uniform(14, 24), 1.8, rng.choice(["brick", "rust", "steel"]), "white")


def warehouse(B, r, top, ground, rng, door):
    """Harbour warehouse: brick (or painted) punched-window walls on a dark base storey, a stack of loft doors
    with a hoist beam, gable to the street or a parapet with a number board."""
    u0, v0, w, d = r
    wall = rng.choice(PORT_WALLS)
    frame = rng.choice([c for c in FRAMES if c != wall])
    base = rng.choice(["charcoal", "stone", "concrete", "navy"] if wall != "navy" else ["charcoal", "stone", "concrete"])
    z0 = ground + 10.0
    e = grid(B, r, z0, top, wall, rng.choice(["tintdark", "tintdark", "tint"]), frame, pitch=rng.choice([5.5, 6.0, 7.0]))
    rb = grow(r, e + 0.2)
    ring(B, r, e + 0.2, 0.0, z0 + 0.5, base)
    ring(B, r, e + 0.4, z0 - 0.1, z0 + 0.8, frame)  # string course
    rc = grow(r, e + 0.4)
    ring(B, r, e + 0.4, top - 0.6, top + 1.0, rng.choice(["charcoal", "white", "cream", frame]))  # cornice
    leaf = rng.choice(LEAVES)
    loading_front(B, rb, ground, z0 - 0.1, rng, leaf, rng.choice(DOORS), frame)
    for s in (1, 2, 3):
        strip(B, rb, s, ground + 6.0, 2.6, frame)
    # loft doors up the front, off the delivery doors
    lt = w * rng.choice([0.5, 0.5, 0.2, 0.8]) if w < 30 else w * rng.choice([0.38, 0.62])
    rl = grow(r, 0.3)
    nf = max(1, round((top - z0) / 10))
    fh = (top - z0) / nf
    for k in range(nf):
        zc = z0 + k * fh + fh / 2
        F(B, rl, 0, lt + 0.3, 0.45, zc, 4.4, 0.7, 7.0, frame)
        F(B, rl, 0, lt + 0.3, 0.6, zc - 0.2, 3.6, 0.6, 6.2, rng.choice(["wood", "teal", "navy", "coral", "darkbrown"]))
        F(B, rl, 0, lt + 0.3, 1.0, zc - 3.4, 4.6, 1.2, 0.3, "steel")  # guard rail bar
    F(B, rl, 0, lt + 0.3, 2.0, top - 1.2, 1.0, 4.0, 1.0, "charcoal")  # hoist beam
    B.cyl(0.15, 3.0, (u0 + lt, v0 - 3.6, top - 3.1), "steel", segments=6)
    B.box((0.8, 0.8, 0.8), (u0 + lt, v0 - 3.6, top - 5.0), "yellow")  # hook block
    if rng.random() < 0.55 and w < 44:
        rise = min(9.0, w * 0.22)
        gable(B, r, top + 0.6, rise, False, wall, rng.choice(["charcoal", "steel", "rust", "navy"]), ov=e + 0.6)
        for s in (0, 1):
            board(B, r, s, w / 2, top + 0.6 + rise * 0.3, min(w * 0.3, 10), rise * 0.4, "white", rng.choice(NUMBERS))
    else:
        for (su, sv, cu, cv) in ((rc[2], 0.8, w / 2, rc[1] + 0.4), (rc[2], 0.8, w / 2, rc[1] + rc[3] - 0.4)):
            B.box((su, sv, 1.4), (cu, cv, top + 1.7), wall)
        for cu in (rc[0] + 0.4, rc[0] + rc[2] - 0.4):
            B.box((0.8, rc[3] - 1.6, 1.4), (cu, v0 + d / 2, top + 1.7), wall)
        bw = min(w * 0.5, 20)
        B.box((bw, 0.8, 5.0), (u0 + w / 2, rc[1] + 0.4, top + 4.9), frame)  # sign upstand on the parapet
        board(B, (u0, rc[1], w, d), 0, w / 2, top + 5.0, bw - 2.0, 3.4, "white", rng.choice(NUMBERS))
        vents(B, r, top + 1.0, 3, rng)
        if rng.random() < 0.5:
            plant(B, r, top + 1.0, rng)


def office(B, r, top, ground, rng, door):
    """Port office: bright ribbon-window walls, a glazed entrance, and a harbour-master lookout on the roof."""
    u0, v0, w, d = r
    wall = rng.choice(["skyblue", "blue", "navy", "teal", "white", "cream", "coral"])
    frame = rng.choice([c for c in ("white", "navy", "charcoal", "yellow") if c != wall])
    z0 = ground + 10.0
    e = grid(B, r, z0, top, wall, rng.choice(["tint", "tintdark", "glass"]), frame, pitch=4.0, win_w=3.2, win_h=6.0)
    rb = grow(r, e + 0.2)
    ring(B, r, e + 0.2, 0.0, z0 + 0.5, rng.choice(["charcoal", "concrete", "stone"]))
    ring(B, r, e + 0.4, z0 - 0.1, z0 + 0.8, frame)
    ring(B, r, e + 0.4, top - 0.6, top + 1.2, frame)
    for s in range(4):
        L = side_len(rb, s)
        if s == 0:
            strip(B, rb, 0, ground + 5.0, 5.0, frame, 2.0, L / 2 - 5.0)
            strip(B, rb, 0, ground + 5.0, 5.0, frame, L / 2 + 5.0, L - 2.0)
        else:
            strip(B, rb, s, ground + 5.0, 5.0, frame)
    # glazed double entrance with a deep canopy
    t = rb[2] / 2
    F(B, rb, 0, t, 0.45, ground + 4.2, 7.0, 0.7, 8.4, frame)
    for sx in (-1, 1):
        F(B, rb, 0, t + sx * 1.6, 0.6, ground + 3.8, 2.9, 0.6, 7.6, "glass")
        F(B, rb, 0, t + sx * 0.5, 0.95, ground + 3.8, 0.3, 0.3, 2.0, "chrome")
    F(B, rb, 0, t, 2.0, ground + 9.0, 10.0, 4.0, 0.7, rng.choice(["navy", "white", "charcoal", "coral"]))
    F(B, rb, 0, t, 0.45, ground + 11.6, min(w * 0.6, 16), 0.7, 2.4, "white")  # blank name board
    # lookout: a glass cab with an overhanging cap, plus a mast
    cw, cd = min(w * 0.45, 16.0), min(d * 0.45, 12.0)
    cu, cv = u0 + w / 2, v0 + d * 0.45
    B.box((cw, cd, 1.0), (cu, cv, top + 1.7), wall)
    B.box((cw - 0.6, cd - 0.6, 5.0), (cu, cv, top + 4.7), "tint")
    for sx in (-1, 1):
        for sy in (-1, 1):
            B.box((0.8, 0.8, 5.0), (cu + sx * (cw / 2 - 0.4), cv + sy * (cd / 2 - 0.4), top + 4.7), frame)
    B.box((cw + 2.0, cd + 2.0, 0.8), (cu, cv, top + 7.6), wall)
    B.cyl(0.25, 9.0, (cu + cw * 0.3, cv, top + 12.5), "steel", segments=6)
    B.box((3.0, 0.4, 0.6), (cu + cw * 0.3, cv, top + 15.0), "white")  # radar bar
    B.cyl(0.4, 0.5, (cu + cw * 0.3, cv, top + 17.2), "taillight", segments=6)
    plant(B, (u0, v0 + d * 0.3, w, d * 0.7), top + 1.2, rng)


def customs(B, r, top, ground, rng, door):
    """Customs house: stately stone walls with tall windows, a columned porch with a pediment, a central lantern
    tower with a blank clock face, a flagpole."""
    u0, v0, w, d = r
    wall = rng.choice(["cream", "stone", "white", "skyblue"])
    trim = "navy" if wall != "navy" else "white"
    z0 = ground + 11.0
    e = grid(B, r, z0, top, wall, "tintdark", trim, pitch=6.5, win_w=3.0, win_h=6.5)
    rb = grow(r, e + 0.2)
    ring(B, r, e + 0.2, 0.0, z0 + 0.5, "stone" if wall != "stone" else "concrete")
    ring(B, r, e + 0.5, z0 - 0.2, z0 + 1.0, trim)
    ring(B, r, e + 0.6, top - 0.8, top + 1.4, "white" if wall != "white" else "cream")
    for s in (1, 2, 3):
        strip(B, rb, s, ground + 5.5, 4.0, trim)
    t = rb[2] / 2
    pw = min(w * 0.5, 18.0)
    strip(B, rb, 0, ground + 5.5, 4.0, trim, 2.0, t - pw / 2 - 1.0)
    strip(B, rb, 0, ground + 5.5, 4.0, trim, t + pw / 2 + 1.0, rb[2] - 2.0)
    # double door
    F(B, rb, 0, t, 0.45, ground + 4.6, 6.4, 0.7, 9.2, "white")
    F(B, rb, 0, t, 0.6, ground + 4.3, 5.4, 0.6, 8.6, rng.choice(["navy", "teal", "darkbrown"]))
    F(B, rb, 0, t, 0.95, ground + 4.3, 0.2, 0.2, 8.6, "charcoal")
    for sx in (-1, 1):
        F(B, rb, 0, t + sx * 0.7, 0.95, ground + 4.2, 0.3, 0.3, 1.4, "chrome")
    # porch: columns, entablature, pediment
    pd = 3.4
    pv = rb[1] - pd / 2
    zc = ground + 10.0
    for i in range(4):
        cu = rb[0] + t - pw / 2 + 0.8 + (pw - 1.6) * i / 3
        if abs(cu - (rb[0] + t)) < 3.6:
            continue
        B.cyl(0.75, zc - ground, (cu, pv, ground + (zc - ground) / 2), "white", segments=10)
        B.box((1.8, 1.8, 0.6), (cu, pv, ground + 0.3), "stone")
    B.box((pw + 0.6, pd + 0.4, 1.4), (rb[0] + t, rb[1] - pd / 2 + 0.2, zc + 0.7), "white")
    prise = pw * 0.18
    for k, down in ((0.25, "-u"), (0.75, "+u")):
        B.wedge((pd, pw / 2, prise), (rb[0] + t - pw / 2 + pw * k, rb[1] - pd / 2 + 0.2, zc + 1.4 + prise / 2), wall, down=down)
    B.box((pw * 0.25, 0.4, prise * 0.35), (rb[0] + t, rb[1] - pd - 0.05, zc + 1.4 + prise * 0.35), trim)
    # lantern tower with a blank clock face, flagpole
    tw = min(10.0, w * 0.3)
    tv = v0 + d * 0.4
    B.box((tw, tw, 8.0), (u0 + w / 2, tv, top + 5.0), wall)
    B.box((tw + 1.0, tw + 1.0, 0.8), (u0 + w / 2, tv, top + 9.2), "white")
    for s in range(4):
        rt = (u0 + w / 2 - tw / 2, tv - tw / 2, tw, tw)
        F(B, rt, s, tw / 2, 0.25, top + 5.0, tw * 0.6, 0.5, tw * 0.6, "white")
        F(B, rt, s, tw / 2, 0.5, top + 5.0, tw * 0.35, 0.5, tw * 0.35, trim)
    B.wedge((tw + 1.0, (tw + 1.0) / 2, tw * 0.45), (u0 + w / 2, tv - (tw + 1.0) / 4, top + 9.6 + tw * 0.225), "teal", down="-v")
    B.wedge((tw + 1.0, (tw + 1.0) / 2, tw * 0.45), (u0 + w / 2, tv + (tw + 1.0) / 4, top + 9.6 + tw * 0.225), "teal", down="+v")
    fu = u0 + w * 0.15
    B.cyl(0.25, 12.0, (fu, v0 + 3.0, top + 7.0), "white", segments=6)
    B.box((4.0, 0.3, 2.4), (fu + 2.0, v0 + 3.0, top + 11.6), rng.choice(["navy", "skyblue", "teal"]))
    plant(B, (u0, v0 + d * 0.5, w, d * 0.5), top + 1.4, rng)


# ---------------------------------------------------------------- entry point


def building(B, b, w, d, top, ground, rng, door):
    r = (0.0, 0.0, w, d)
    if b["s"] == "industrial":
        kinds = ["factory", "shed"]
        if d >= 28:
            kinds += ["works", "works"]
        kind = rng.choice(kinds)
        {"factory": factory, "shed": shed, "works": works}[kind](B, r, top, ground, rng, door)
        return
    f = b["f"]
    kinds = ["warehouse", "warehouse", "office"]
    if f <= 3:
        kinds += ["shed", "shed"]
    kind = rng.choice(kinds)
    if w >= 24 and f >= 3 and rng.random() < 0.12:  # a landmark, so rare
        kind = "customs"
    if kind == "shed":
        shed(B, r, top, ground, rng, door, port=True)
    else:
        {"warehouse": warehouse, "office": office, "customs": customs}[kind](B, r, top, ground, rng, door)
