"""Downtown's look (the remaster): a skyline of seven tower shapes and, at street level, five kinds of city block. Every
building keeps its plan footprint at the foot and its height, because the invisible boxes you hit and the rooftop drops
come from the plan. Roofs are never white: from the hills you mostly see roofs.

building(B, b, w, d, top, ground, rng, door) as the other styles; B is world_buildings.Builder (u along the front, v in)."""

import math

from world_roads import to_blender

# towers: (frame, glass, accent). A few materials used together, so the skyline reads as one city
TOWERS = [("white", "tintdark", "gold"), ("white", "tint", "teal"), ("charcoal", "tintdark", "neonorange"), ("cream", "tintdark", "gold"),
          ("lightgrey", "tint", "neonblue"), ("stone", "navy", "gold"), ("tan", "tintdark", "cream"), ("white", "teal", "white"),
          ("charcoal", "steel", "taillight"), ("navy", "tint", "neonblue"), ("brick", "tintdark", "cream"), ("concrete", "navy", "neongreen")]
# blocks: (wall, trim, roof)
WALLS = [("brick", "cream", "charcoal"), ("cream", "stone", "brick"), ("tan", "white", "brown"), ("coral", "white", "charcoal"), ("skyblue", "white", "navy"),
         ("yellow", "white", "brick"), ("teal", "cream", "charcoal"), ("stone", "white", "charcoal"), ("pink", "cream", "brown"), ("rust", "cream", "charcoal"),
         ("white", "navy", "brick"), ("orange", "cream", "brown"), ("lightgrey", "charcoal", "charcoal")]
AWNINGS = ["coral", "red", "yellow", "teal", "navy", "pink", "green", "orange"]
SIDES = (0, 1, 2, 3)  # front, back, left, right


def F(B, r, k, t, out, z, sa, so, h, col):
    """A box on face k of rectangle r = (u0, v0, w, d): t along the face, `out` from it, sa long, so thick, h high."""
    u0, v0, w, d = r
    at = ((u0 + t, v0 - out), (u0 + t, v0 + d + out), (u0 - out, v0 + t), (u0 + w + out, v0 + t))[k]
    B.box((sa, so, h) if k < 2 else (so, sa, h), (at[0], at[1], z), col)


def rect(B, r, z0, z1, col, grow=0.0):
    u0, v0, w, d = r
    B.box((w + 2 * grow, d + 2 * grow, z1 - z0), (u0 + w / 2, v0 + d / 2, (z0 + z1) / 2), col)


def inset(r, e):
    return (r[0] + e, r[1] + e, r[2] - 2 * e, r[3] - 2 * e)


def long(r, k):
    return r[2] if k < 2 else r[3]


def tube(B, a, b, rad, col, seg=6):
    def P(p):
        return to_blender((B.o[0] + B.u[0] * p[0] + B.v[0] * p[1], B.y0 + p[2], B.o[1] + B.u[1] * p[0] + B.v[1] * p[1]))
    B.m.tube(P(a), P(b), rad, col, segments=seg)


# ------------------------------------------------------------------ street level, shared by both


def shop(B, r, k, t0, t1, ground, rng, h=9.0):
    """A shopfront on face k between t0 and t1: glass between posts, a striped awning on brackets, a lit fascia."""
    w, mid = t1 - t0, (t0 + t1) / 2
    F(B, r, k, mid, 0.05, ground + h / 2 - 0.6, w - 1.0, 0.5, h - 1.6, "tint")
    F(B, r, k, mid, 0.15, ground + 0.6, w - 0.6, 0.6, 1.2, "charcoal")
    F(B, r, k, mid - w * 0.22, 0.3, ground + 3.2, 3.2, 0.4, 6.0, "darkbrown")
    F(B, r, k, mid, 0.35, ground + h - 0.3, w - 0.4, 0.8, 2.0, rng.choice(("navy", "charcoal", "cream", "red", "darkgreen", "white")))
    F(B, r, k, mid, 0.85, ground + h - 0.3, w * 0.55, 0.3, 0.9, rng.choice(("headlight", "gold", "neonblue", "neonorange", "white")))  # the name, in lights
    if rng.random() < 0.75:
        c, n = rng.choice(AWNINGS), max(3, int(w // 2.6))
        for i in range(n):
            F(B, r, k, t0 + 0.5 + (w - 1) * (i + 0.5) / n, 1.9, ground + h - 1.7, (w - 1) / n, 3.4, 0.4, "white" if i % 2 else c)
        F(B, r, k, mid, 3.5, ground + h - 2.2, w - 1, 0.25, 1.0, c)


def street(B, r, ground, rng, door, base, h=11.0):
    """The ground floor all the way round: shops on the front, display windows, doors and lamps on the other sides."""
    rect(B, r, 0, ground + 1.0, "charcoal", 0.35)
    for k in SIDES:
        L = long(r, k)
        if k == 0:
            n = max(1, int(L // 15))
            for i in range(n):
                shop(B, r, k, i * L / n + 0.5, (i + 1) * L / n - 0.5, ground, rng, h - 2)
            continue
        n = max(1, int(L // 9))
        for i in range(n):
            t = L * (i + 0.5) / n
            if rng.random() < 0.18:  # a back door under a lamp
                F(B, r, k, t, 0.1, ground + 3.2, 3.6, 0.5, 6.4, rng.choice(("darkbrown", "navy", "darkgreen", "red")))
                F(B, r, k, t, 0.7, ground + 7.4, 1.0, 1.0, 0.8, "headlight")
            else:
                F(B, r, k, t, 0.0, ground + 4.6, L / n - 2.2, 0.5, 5.6, "tintdark")
                F(B, r, k, t, 0.25, ground + 1.7, L / n - 1.8, 0.7, 0.5, base)
        F(B, r, k, L / 2, 0.3, ground + h - 0.6, L, 0.8, 1.0, base)


# ------------------------------------------------------------------ roofs


def garden(B, r, z, rng):
    rect(B, inset(r, 2.2), z, z + 0.7, "grass")
    for _ in range(max(2, int(r[2] * r[3] / 170))):
        u, v = r[0] + rng.uniform(4, max(4.1, r[2] - 4)), r[1] + rng.uniform(4, max(4.1, r[3] - 4))
        s = rng.uniform(0.7, 1.2)
        B.cyl(0.35 * s, 3 * s, (u, v, z + 1.8 * s), "darkbrown", segments=5)
        B.cyl(2.4 * s, 4.6 * s, (u, v, z + 5.0 * s), rng.choice(("green", "darkgreen")), r2=0.5 * s, segments=7)


def water_tower(B, u, v, z, s=1.0):
    for a in (-1, 1):
        for b in (-1, 1):
            B.box((0.4, 0.4, 5 * s), (u + a * 1.9 * s, v + b * 1.9 * s, z + 2.5 * s), "charcoal")
    B.cyl(2.9 * s, 5.4 * s, (u, v, z + 7.6 * s), "wood", segments=10)
    B.cyl(3.1 * s, 0.5 * s, (u, v, z + 6.0 * s), "darkbrown", segments=10)
    B.cyl(3.3 * s, 2.6 * s, (u, v, z + 11.5 * s), "darkbrown", r2=0.2, segments=10)


def billboard(B, r, k, z, rng):
    """A lit hoarding on posts at the roof's edge: bold shapes, no words (a courier's parcel, a star, stripes)."""
    L = min(long(r, k) * 0.7, 26)
    t, c = long(r, k) / 2, rng.choice(("coral", "blue", "purple", "teal", "yellow", "pink"))
    for o in (-0.4, 0.4):
        F(B, r, k, t + o * L, -1.4, z + 3, 0.6, 0.6, 6, "charcoal")
    F(B, r, k, t, -1.2, z + 9, L + 1, 0.9, 9, "charcoal")
    F(B, r, k, t, -0.7, z + 9, L, 0.4, 8, c)
    F(B, r, k, t - L * 0.28, -0.4, z + 9, 5, 0.4, 5, "cardboard")
    F(B, r, k, t - L * 0.28, -0.15, z + 9, 1.1, 0.4, 5, "tape")
    for i in range(3):
        F(B, r, k, t + L * 0.16, -0.4, z + 11.2 - i * 2.2, L * (0.5 - i * 0.11), 0.4, 1.2, "white")
    F(B, r, k, t, 0.1, z + 4.2, L * 0.9, 0.3, 0.4, "headlight")


def roof_kit(B, r, z, rng, wall, clear=False):
    """What stands on a flat roof. clear: leave the middle open (the rooftop run rides across it)."""
    u0, v0, w, d = r
    hut = (u0 + w * 0.2, v0 + d * 0.78)
    if min(w, d) > 15 and not clear:
        B.box((6, 6, 6), (hut[0], hut[1], z + 3), wall)
        B.box((6.8, 6.8, 0.6), (hut[0], hut[1], z + 6.2), "charcoal")
        B.box((2.6, 0.3, 4.6), (hut[0], hut[1] - 3.1, z + 2.4), "darkbrown")
    if clear or min(w, d) < 13:
        return
    pick = rng.random()
    if pick < 0.3:
        garden(B, (u0 + w * 0.36, v0 + 1.5, w * 0.62, d * 0.62), z, rng)
    elif pick < 0.62:
        water_tower(B, u0 + w * 0.7, v0 + d * 0.62, z, rng.uniform(0.85, 1.25))
        for i in range(3):
            B.box((3.4, 2.4, 2), (u0 + w * 0.3 + i * 4.4, v0 + d * 0.3, z + 1), "grey")
            B.cyl(0.9, 0.4, (u0 + w * 0.3 + i * 4.4, v0 + d * 0.3, z + 2.2), "charcoal", segments=8)
    else:
        for i in range(4):  # solar panels in a row
            B.wedge((w * 0.16, 4, 2), (u0 + w * (0.38 + i * 0.16), v0 + d * 0.35, z + 1), "screen", down="-v")
        B.cyl(1.1, 2.4, (u0 + w * 0.7, v0 + d * 0.75, z + 1.2), "steel", segments=8)
    if rng.random() < 0.22 and w > 22:
        billboard(B, r, rng.choice((0, 2, 3)), z, rng)


# ------------------------------------------------------------------ city blocks


def cornice(B, r, top, trim, deep=1.2):
    rect(B, r, top - 1.0, top + 0.6, trim, deep)  # under the roof deck's +0.9: level with it, they flicker
    rect(B, r, top - 2.6, top - 1.9, trim, 0.5)


def loft(B, r, top, g1, rng, c):
    """Brick piers between big factory windows, a bracketed cornice, a fire escape."""
    wall, trim, _ = c
    rect(B, inset(r, 0.9), g1, top, "tintdark")
    z = g1
    while z < top - 4:
        rect(B, r, z, z + 2.2, wall)  # the spandrel under each floor's windows
        rect(B, r, z + 2.2, z + 2.6, trim, 0.25)
        z += 10
    for k in SIDES:
        L = long(r, k)
        n = max(2, round(L / 9))
        for i in range(n + 1):
            t = min(max(L * i / n, 0.9), L - 0.9)
            F(B, r, k, t, -0.45, (g1 + top) / 2, 1.8, 1.5, top - g1, wall)
        for i in range(n):  # one glazing bar up the middle of each bay
            F(B, r, k, L * (i + 0.5) / n, -0.8, (g1 + top) / 2, 0.35, 0.5, top - g1, trim)
    rect(B, r, top - 3.2, top, wall, 0.1)
    cornice(B, r, top, trim, 1.5)
    k = rng.choice((0, 2, 3))
    if top - g1 > 18 and long(r, k) > 16:
        t = long(r, k) * 0.5
        z, s = g1 + 10, 1
        while z < top - 4:
            F(B, r, k, t, 1.7, z, 9, 3, 0.3, "charcoal")
            F(B, r, k, t, 3.1, z + 1.5, 9, 0.2, 0.25, "charcoal")
            for o in (-4.4, 0, 4.4):
                F(B, r, k, t + o, 3.1, z + 0.8, 0.2, 0.2, 1.6, "charcoal")
            z, s = z + 10, -s


def deco(B, r, top, g1, rng, c):
    """Smooth walls in long horizontal bands, a round corner tower with a little dome."""
    wall, trim, roof = c
    rect(B, r, g1, top, wall)
    z = g1 + 3
    while z + 5 < top:
        for k in SIDES:
            F(B, r, k, long(r, k) / 2, -0.1, z + 2.4, long(r, k) - 5, 0.9, 4.6, "tintdark")
            n = max(1, int(long(r, k) // 8))
            for i in range(1, n):
                F(B, r, k, 2.5 + (long(r, k) - 5) * i / n, 0.2, z + 2.4, 0.6, 0.7, 4.6, trim)
        rect(B, r, z + 5.0, z + 5.6, trim, 0.7)
        z += 10
    cornice(B, r, top, trim, 0.8)
    rad = min(6.5, r[2] * 0.22, r[3] * 0.22)
    u, v = r[0] + rad * 0.55, r[1] + rad * 0.55
    if rng.random() < 0.5:
        u = r[0] + r[2] - rad * 0.55
    B.cyl(rad, top + 7 - g1, (u, v, (top + 7 + g1) / 2), wall, segments=16)
    z = g1 + 5.4
    while z < top + 5:
        B.cyl(rad + 0.15, 4.6, (u, v, z), "tintdark", segments=16)
        B.cyl(rad + 0.6, 0.6, (u, v, z + 2.9), trim, segments=16)
        z += 10
    B.cyl(rad + 0.9, 1.0, (u, v, top + 7.4), trim, segments=16)
    B.cyl(rad * 0.98, rad * 0.55, (u, v, top + 7.9 + rad * 0.27), roof, r2=rad * 0.68, segments=16)
    B.cyl(rad * 0.68, rad * 0.42, (u, v, top + 7.9 + rad * 0.76), roof, r2=0.4, segments=16)
    B.cyl(0.25, 5, (u, v, top + 9.5 + rad), "gold", segments=6)


def flats(B, r, top, g1, rng, c):
    """Modern flats: two tones, wide balconies with coloured panels stepping across the front."""
    wall, trim, _ = c
    rect(B, r, g1, top, "white" if wall != "white" else "lightgrey")
    accent = wall if wall not in ("white", "lightgrey") else "teal"
    floors = max(1, int((top - g1) // 10))
    for k in SIDES:
        L = long(r, k)
        n = max(1, round(L / 12))
        for i in range(n):
            t = L * (i + 0.5) / n
            F(B, r, k, t - L / n * 0.36, 0.1, (g1 + top) / 2, L / n * 0.2, 0.6, top - g1, accent)  # a tall coloured panel
            for f in range(floors):
                z = g1 + f * 10 + 4.8
                F(B, r, k, t + L / n * 0.1, 0.0, z, L / n * 0.6, 0.6, 7.0, "tintdark")
                if k == 0 or (i + f) % 2 == 0:
                    F(B, r, k, t + L / n * 0.1, 1.7, z - 4.0, L / n * 0.68, 3.6, 0.5, "concrete")
                    F(B, r, k, t + L / n * 0.1, 3.4, z - 2.5, L / n * 0.68, 0.25, 2.6, "glass" if (i + f) % 3 else accent)
    rect(B, r, top - 0.6, top + 0.6, trim, 0.5)


def mansard(B, r, top, g1, rng, c):
    """Tall shuttered windows, iron balconies, and a steep slate roof with dormers in its top storey."""
    wall, trim, _ = c
    eaves = top - 9 if top - g1 > 17 else top
    slate = rng.choice(("navy", "charcoal", "darkgreen", "brown"))
    rect(B, r, g1, eaves, wall)
    floors = max(1, int((eaves - g1) // 10))
    shut = rng.choice(("teal", "navy", "darkgreen", "white", "coral"))
    for k in SIDES:
        L = long(r, k)
        n = max(1, round((L - 2) / 8.5))
        for i in range(n):
            t = 1 + (L - 2) * (i + 0.5) / n
            for f in range(floors):
                z = g1 + f * 10 + 5
                F(B, r, k, t, 0.1, z, 3.6, 0.5, 7.4, trim)
                F(B, r, k, t, 0.2, z, 2.7, 0.5, 6.6, "tintdark")
                if k == 0 or f == 0:
                    for o in (-2.6, 2.6):
                        F(B, r, k, t + o, 0.15, z, 1.4, 0.4, 7.0, shut)
        F(B, r, k, L / 2, 1.1, g1 + 0.6, L - 2, 2.2, 0.5, trim)  # one long balcony over the shops
        F(B, r, k, L / 2, 2.1, g1 + 2.2, L - 2, 0.2, 0.3, "charcoal")
        for i in range(int(L // 3)):
            F(B, r, k, 1.5 + i * 3, 2.1, g1 + 1.5, 0.2, 0.2, 1.6, "charcoal")
    rect(B, r, eaves - 0.8, eaves + 0.6, trim, 1.1)
    if eaves < top:
        for e, z0, z1 in ((0.8, 0.6, 3.4), (1.7, 3.4, 6.2), (2.8, 6.2, 9)):  # steps read as a steep slope
            rect(B, inset(r, e), eaves + z0, eaves + z1, slate)
        for k in SIDES:
            n = max(1, round(long(r, k) / 11))
            for i in range(n):
                t = long(r, k) * (i + 0.5) / n
                F(B, r, k, t, -1.4, eaves + 4.2, 3.8, 3.2, 5.6, trim)
                F(B, r, k, t, 0.25, eaves + 4.2, 2.6, 0.3, 4.2, "tintdark")
                F(B, r, k, t, -1.2, eaves + 7.3, 4.6, 3.8, 0.7, slate)
        rect(B, inset(r, 2.2), top - 0.3, top + 0.6, trim)


def arcade(B, r, top, g1, rng, c):
    """Classical: columns two floors tall, a pediment-like attic, evenly punched windows above."""
    wall, trim, _ = c
    rect(B, inset(r, 1.2), g1, top, wall)
    for k in SIDES:
        L = long(r, k)
        n = max(2, round(L / 10))
        for i in range(n + 1):
            t = min(max(L * i / n, 1.1), L - 1.1)
            F(B, r, k, t, -0.4, (g1 + top - 5) / 2, 2.0, 1.8, top - 5 - g1, trim)
            F(B, r, k, t, -0.2, top - 5.4, 3.0, 2.4, 1.0, trim)
            F(B, r, k, t, -0.2, g1 + 0.7, 3.0, 2.4, 1.4, trim)
        for i in range(n):
            t = L * (i + 0.5) / n
            z = g1 + 5
            while z + 4 < top - 5:
                F(B, r, k, t, -1.1, z, 4.6, 0.5, 6.4, "tintdark")
                F(B, r, k, t, -0.9, z - 3.6, 5.4, 0.9, 0.6, trim)
                z += 10
    rect(B, r, top - 5, top, wall, 0.2)
    rect(B, r, top - 5, top - 4.2, trim, 0.9)
    cornice(B, r, top, trim, 1.4)


BLOCKS = [(loft, 4), (deco, 2.5), (flats, 2.5), (mansard, 3), (arcade, 1.5)]


def block(B, w, d, top, ground, rng, door, clear):
    c = rng.choice(WALLS)
    r = (0.0, 0.0, w, d)
    g1 = ground + 11 if top - ground > 18 else ground + min(11, (top - ground) * 0.6)
    kinds = [(f, s) for f, s in BLOCKS if not (f in (deco, mansard) and (clear or min(w, d) < 16))]
    rect(B, r, 0, g1, c[0] if rng.random() < 0.5 else c[1])
    street(B, r, ground, rng, door, c[1], g1 - ground)
    kind = rng.choices([k[0] for k in kinds], [k[1] for k in kinds])[0]
    kind(B, r, top, g1, rng, c)
    top_steps = kind is mansard  # its roof has stepped in by here
    rect(B, inset(r, 2.6 if top_steps else 1.0), top + 0.3, top + 0.9, c[2])  # the roof deck, dark: the rooftop run's bridges meet it at +0.9
    roof_kit(B, inset(r, 3) if top_steps else r, top + 0.9, rng, c[0], clear)


# ------------------------------------------------------------------ towers


def bands(B, r, z0, z1, frame, pitch=10.0, h=1.2, grow=0.25):
    z = z0
    while z <= z1 - 2:
        rect(B, r, z, z + h, frame, grow)
        z += pitch


def fins(B, r, z0, z1, frame, pitch=8.0, thick=0.7, out=0.5):
    for k in SIDES:
        n = max(2, round(long(r, k) / pitch))
        for i in range(n + 1):
            t = min(max(long(r, k) * i / n, thick / 2), long(r, k) - thick / 2)
            F(B, r, k, t, out / 2 - 0.1, (z0 + z1) / 2, thick, out + 0.4, z1 - z0, frame)


def spire(B, u, v, z, h, col="steel"):
    B.cyl(1.0, h * 0.5, (u, v, z + h * 0.25), col, r2=0.6, segments=8)
    B.cyl(0.45, h * 0.5, (u, v, z + h * 0.75), col, r2=0.15, segments=6)
    B.cyl(0.9, 1.6, (u, v, z + h), "taillight", segments=8)


def helipad(B, r, z):
    u, v, s = r[0] + r[2] / 2, r[1] + r[3] / 2, min(r[2], r[3])
    B.cyl(s * 0.42, 1.4, (u, v, z + 0.7), "charcoal", segments=20)
    B.cyl(s * 0.36, 0.2, (u, v, z + 1.5), "yellow", segments=20)
    B.cyl(s * 0.32, 0.25, (u, v, z + 1.55), "charcoal", segments=20)
    for o in (-1, 1):
        B.box((s * 0.06, s * 0.3, 0.3), (u + o * s * 0.09, v, z + 1.6), "white")
    B.box((s * 0.18, s * 0.06, 0.3), (u, v, z + 1.6), "white")


def t_curtain(B, r, z0, z1, rng, c, big):
    """Two sheer glass slabs, one taller, slipped past a solid core."""
    frame, glass, accent = c
    u, v, w, d = r
    lo = z0 + round((z1 - z0) * rng.uniform(0.72, 0.86) / 10) * 10
    a, b = (u, v, w * 0.56, d * 0.88), (u + w * 0.44, v + d * 0.12, w * 0.56, d * 0.88)
    for q, top in ((a, z1), (b, lo)):
        rect(B, q, z0, top, glass)
        bands(B, q, z0, top, frame, 10, 0.9)
        fins(B, q, z0, top, frame, 9, 0.5, 0.4)
        rect(B, q, top, top + 1.6, frame, 0.3)
        rect(B, inset(q, 1.4), top + 1.6, top + 2.2, "charcoal")
    rect(B, (u + w * 0.44, v + d * 0.34, w * 0.12, d * 0.32), z0, z1 + 10, "stone" if frame in ("white", "cream") else frame, 0)
    F(B, r, 0, w * 0.5, -0.4 - d * 0.0, (z0 + z1) / 2, 1.6, 1.2, z1 - z0, accent)
    if big:
        spire(B, u + w * 0.5, v + d * 0.5, z1 + 12, 38)


def t_round(B, r, z0, z1, rng, c, big):
    """A glass cylinder in rings, with a lit ring round its crown."""
    frame, glass, accent = c
    u, v, R = r[0] + r[2] / 2, r[1] + r[3] / 2, min(r[2], r[3]) / 2
    B.cyl(R - 0.6, z1 - z0, (u, v, (z0 + z1) / 2), glass, segments=24)
    z = z0
    while z < z1:
        B.cyl(R, 2.0, (u, v, z + 1.0), frame, segments=24)
        z += 10
    for i in range(12):
        a = i * math.tau / 12
        tube(B, (u + math.cos(a) * (R - 0.4), v + math.sin(a) * (R - 0.4), z0), (u + math.cos(a) * (R - 0.4), v + math.sin(a) * (R - 0.4), z1), 0.35, frame, 4)
    B.cyl(R + 1.4, 1.4, (u, v, z1 + 0.7), frame, segments=24)
    B.cyl(R * 0.72, 9, (u, v, z1 + 5.6), glass, segments=20)
    B.cyl(R * 0.76, 1.2, (u, v, z1 + 9), accent, segments=20)
    B.cyl(R * 0.9, 1.6, (u, v, z1 + 10.8), frame, segments=24)
    if big or rng.random() < 0.4:
        spire(B, u, v, z1 + 11, 24)


def t_octagon(B, r, z0, z1, rng, c, big):
    """An eight-sided shaft with heavy corner ribs that lean in to a point."""
    frame, glass, accent = c
    u, v, a, b = r[0] + r[2] / 2, r[1] + r[3] / 2, r[2] / 2, r[3] / 2
    k = 0.34
    pts = [(u + sx * a * p, v + sy * b * q) for sx, sy, p, q in ((-1, -1, k, 1), (1, -1, k, 1), (1, -1, 1, k), (1, 1, 1, k), (1, 1, k, 1), (-1, 1, k, 1), (-1, 1, 1, k), (-1, -1, 1, k))]
    rect(B, (u - a * k, v - b, a * 2 * k, b * 2), z0, z1, glass)
    rect(B, (u - a, v - b * k, a * 2, b * 2 * k), z0, z1, glass)
    s = (1 + k) / 2
    B.m.bm.verts.ensure_lookup_table()
    for z in range(int(z0), int(z1 - 2), 10):
        rect(B, (u - a * k, v - b, a * 2 * k, b * 2), z, z + 1.2, frame, 0.3)
        rect(B, (u - a, v - b * k, a * 2, b * 2 * k), z, z + 1.2, frame, 0.3)
        rect(B, (u - a * s, v - b * s, a * 2 * s, b * 2 * s), z, z + 1.2, frame, 0.0)
    rect(B, (u - a * s, v - b * s, a * 2 * s, b * 2 * s), z0, z1, glass)
    tip = (u, v, z1 + min(a, b) * 1.7)
    for p in pts:
        tube(B, (*p, z0), (*p, z1), 0.9, frame, 6)
        tube(B, (*p, z1), tip, 0.7, frame, 6)
    B.cyl(min(a, b) * 0.86, min(a, b) * 1.3, (u, v, z1 + min(a, b) * 0.65), glass, r2=min(a, b) * 0.2, segments=8)
    rect(B, (u - a, v - b, a * 2, b * 2), z1 - 0.4, z1 + 0.6, accent, -a * 0.12)
    if big:
        spire(B, *tip, 26)


def t_deco(B, r, z0, z1, rng, c, big):
    """Art deco: tight piers, four setbacks, and a lantern on top."""
    frame, glass, accent = c
    H = z1 - z0
    q, z = r, z0
    for i, share in enumerate((0.45, 0.24, 0.18, 0.13)):
        z2 = z1 if i == 3 else z + max(10, round(H * share / 10) * 10)
        rect(B, inset(q, 0.6), z, z2, glass)
        fins(B, q, z, z2, frame, 5.2, 1.7, 0.7)
        bands(B, inset(q, 0.4), z + 8, z2, frame, 10, 1.6, 0.1)
        rect(B, q, z2 - 2.4, z2 + 0.8, frame, 0.5)
        rect(B, q, z2 - 1.4, z2 - 0.8, accent, 0.75)
        z = z2
        if i < 3:
            e = min(q[2], q[3]) * 0.11
            for su in (0, 1):  # corner blocks on each shelf
                for sv in (0, 1):
                    B.box((e * 0.9, e * 0.9, 5), (q[0] + e * 0.6 + su * (q[2] - e * 1.2), q[1] + e * 0.6 + sv * (q[3] - e * 1.2), z2 + 3), frame)
            q = inset(q, e)
    u, v, m = q[0] + q[2] / 2, q[1] + q[3] / 2, min(q[2], q[3]) / 2
    B.cyl(m * 0.8, 9, (u, v, z1 + 5), "headlight" if accent == "gold" else glass, segments=8)
    B.cyl(m * 0.95, 1.2, (u, v, z1 + 9.8), frame, segments=8)
    B.cyl(m * 0.85, 12, (u, v, z1 + 16.2), accent if accent in ("gold", "teal", "cream", "white") else frame, r2=0.6, segments=8)
    spire(B, u, v, z1 + 21, 30 if big else 14)


def t_stack(B, r, z0, z1, rng, c, big):
    """Blocks of floors stacked and nudged out of line, trees on the ledges."""
    frame, glass, accent = c
    n = max(2, round((z1 - z0) / 45))
    e = min(r[2], r[3]) * 0.09
    for i in range(n):
        a, b = z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n
        q = (r[0] + (0 if i % 2 else 2 * e), r[1] + (2 * e if i % 4 < 2 else 0), r[2] - 2 * e, r[3] - 2 * e)
        rect(B, inset(q, 2.4), a, a + 4, "charcoal")
        rect(B, inset(q, 0.5), a + 4, b, glass)
        bands(B, q, a + 4, b, frame, 10, 2.6, 0.15)
        fins(B, inset(q, 0.3), a + 4, b, frame, 11, 0.8, 0.2)
        rect(B, q, b - 1.4, b, frame, 0.5)
        for j in range(3):  # greenery round the gap
            t = q[0] + q[2] * (0.2 + 0.3 * j)
            B.cyl(1.7, 3.2, (t, q[1] + 1.3, b + 1.8), "green", r2=0.7, segments=6)
        F(B, q, 0, q[2] / 2, 0.4, a + 4.5, q[2], 0.4, 0.7, accent)
    rect(B, inset(q, 1.5), z1, z1 + 0.5, "charcoal")
    if min(q[2], q[3]) > 24 and not big:
        helipad(B, q, z1 + 0.4)
    else:
        garden(B, q, z1 + 0.4, rng)
        if big:
            spire(B, q[0] + q[2] / 2, q[1] + q[3] / 2, z1, 40)


def t_sail(B, r, z0, z1, rng, c, big):
    """A slab whose roof is one long glass slope, with a solid blade up its back."""
    frame, glass, accent = c
    u, v, w, d = r
    rise = min(d * 1.1, 34)
    rect(B, inset(r, 0.5), z0, z1, glass)
    bands(B, r, z0, z1, frame, 10, 1.4, 0.1)
    for k in (0, 1):
        n = max(2, round(w / 7))
        for i in range(n + 1):
            F(B, r, k, min(max(w * i / n, 0.5), w - 0.5), 0.1, (z0 + z1) / 2, 0.6, 1.0, z1 - z0, frame)
    B.box((w - 1, d - 1, rise), (u + w / 2, v + d / 2, z1 - rise / 2 - 2), glass)
    B.wedge((w - 1, d - 1, rise), (u + w / 2, v + d / 2, z1 + rise / 2), glass, down="-v")
    for i in range(5):  # ribs up the slope
        t = u + 0.8 + (w - 1.6) * i / 4
        tube(B, (t, v + 0.4, z1 + 0.3), (t, v + d - 0.6, z1 + rise + 0.2), 0.5, frame, 5)
    for o in (0, 1):
        B.box((1.6, d * 0.34, z1 + rise + 5 - z0), (u + 0.4 + o * (w - 0.8), v + d * 0.8, (z0 + z1 + rise + 5) / 2), "stone" if frame in ("white", "cream") else frame)
    F(B, r, 1, w / 2, 0.5, (z0 + z1 + rise) / 2, w * 0.3, 1.0, z1 + rise - z0, accent)
    if big:
        spire(B, u + w / 2, v + d - 1, z1 + rise, 30)


def t_braced(B, r, z0, z1, rng, c, big):
    """A dark glass box in a steel exoskeleton of big X braces, twin masts on the roof."""
    frame, glass, accent = c
    rect(B, inset(r, 1.4), z0, z1, glass)
    bands(B, inset(r, 1.2), z0, z1, frame, 10, 0.8, 0.1)
    u, v, w, d = r
    corners = [(u, v), (u + w, v), (u + w, v + d), (u, v + d)]
    for x, y in corners:
        B.box((2.4, 2.4, z1 - z0), (x + (1 if x == u else -1), y + (1 if y == v else -1), (z0 + z1) / 2), frame)
    n = max(1, round((z1 - z0) / (max(w, d) * 1.15)))
    for i in range(n):
        a, b = z0 + (z1 - z0) * i / n, z0 + (z1 - z0) * (i + 1) / n
        for (x0, y0), (x1, y1) in zip(corners, corners[1:] + corners[:1]):
            tube(B, (x0, y0, a), (x1, y1, b), 0.8, frame, 5)
            tube(B, (x1, y1, a), (x0, y0, b), 0.8, frame, 5)
        rect(B, r, b - 1.6, b, frame, 0.2)
    rect(B, r, z1 - 0.5, z1 + 1.2, frame, 0.4)
    rect(B, inset(r, 2), z1 + 1.2, z1 + 1.7, "charcoal")
    rect(B, inset(r, min(w, d) * 0.24), z1 + 1.2, z1 + 9, glass)
    rect(B, inset(r, min(w, d) * 0.23), z1 + 7, z1 + 8, accent)
    for o in (0.32, 0.68) if big or rng.random() < 0.5 else ():
        spire(B, u + w * o, v + d * 0.5, z1 + 9, 34 if big else 16)


SHAPES = [(t_curtain, 3), (t_round, 2), (t_octagon, 2), (t_deco, 3), (t_stack, 2.5), (t_sail, 2), (t_braced, 2)]
_last = []  # the last few shapes used: neighbours come one after another in the plan, so no two alike side by side


def tower(B, w, d, top, ground, rng, big):
    c = rng.choice(TOWERS)
    r = (0.0, 0.0, w, d)
    podium = ground + (21 if min(w, d) > 30 and top > 130 else 11)
    base = c[0] if c[0] not in ("charcoal", "navy") else "stone"
    rect(B, r, 0, podium, base)
    street(B, r, ground, rng, True, "concrete", 11)
    if podium > ground + 15:
        for k in SIDES:
            F(B, r, k, long(r, k) / 2, 0.0, ground + 15.6, long(r, k) - 3, 0.5, 6, "tintdark")
            n = max(1, int(long(r, k) // 8))
            for i in range(1, n):
                F(B, r, k, long(r, k) * i / n, 0.3, ground + 15.6, 0.7, 0.8, 6, base)
    rect(B, r, podium - 1.2, podium + 0.5, c[0], 0.5)
    e = 2.6 if min(w, d) > 26 else 0.8
    if e > 2:
        for k in (0, 2, 3):  # planting round the podium
            for i in range(int(long(r, k) // 9)):
                t = 4 + i * 9
                F(B, r, k, t, -1.2, podium + 1.2, 6, 1.6, 1.6, rng.choice(("green", "darkgreen")))
    ok = [(f, s) for f, s in SHAPES if f not in _last and not (f is t_round and abs(w - d) > min(w, d) * 0.45) and not (f is t_sail and top > 330)]
    f = rng.choices([k[0] for k in ok], [k[1] for k in ok])[0]
    _last.append(f)
    del _last[:-3]
    f(B, inset(r, e), podium + 0.5, top, rng, c, big)


def building(B, b, w, d, top, ground, rng, door):
    clear = b.get("_run", False)
    if b["f"] >= 7 and not clear and not (b["f"] <= 12 and rng.random() < 0.45):
        tower(B, w, d, top, ground, rng, top > 320)
    else:
        block(B, w, d, top, ground, rng, door, clear)
