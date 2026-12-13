"""Alpine style (pinecrest, snowpeak): chunky chalets, log cabins, outdoor/ski-hire shops and lodges.
Ported from art/assets/world.py cabin() (log courses, stone chimney, timber gable) and _window/_door/_gable."""

import math

from world_roads import to_blender

LOWER = ["cream", "white", "cream", "tan", "white"]
TIMBER = ["darkbrown", "brown", "wood", "darkbrown"]
ROOFS = {"pinecrest": ["darkgreen", "charcoal", "darkbrown", "red", "brown", "navy"],
         "snowpeak": ["charcoal", "navy", "darkbrown", "red"]}
SHUTTERS = {"pinecrest": ["red", "green", "teal", "skyblue", "yellow", "coral", "darkgreen"],
            "snowpeak": ["orange", "skyblue", "navy", "red", "blue"]}
DOORS = ["red", "darkgreen", "teal", "darkbrown", "navy", "orange"]
SKIS = ["orange", "red", "skyblue", "yellow", "lime", "magenta"]


class Face:
    """Boxes on the outside of a wall face: 'f' front (v=0), 'b' back (v=d), 'l' (u=x0), 'r' (u=x1).
    `out` is how far the box's outer face stands proud of the wall plane (plus `off` for log walls)."""

    def __init__(self, B, x0, x1, d, off):
        self.B, self.x0, self.x1, self.d, self.off = B, x0, x1, d, off

    def box(self, face, t, out, z, sa, so, h, col):
        c = self.off + out - so / 2
        if face == "f":
            self.B.box((sa, so, h), (t, -c, z), col)
        elif face == "b":
            self.B.box((sa, so, h), (t, self.d + c, z), col)
        elif face == "l":
            self.B.box((so, sa, h), (self.x0 - c, t, z), col)
        else:
            self.B.box((so, sa, h), (self.x1 + c, t, z), col)


def hcyl(B, r, length, at, colour, axis):
    """Lying cylinder (a log) along local u or v."""
    x = B.o[0] + B.u[0] * at[0] + B.v[0] * at[1]
    z = B.o[1] + B.u[1] * at[0] + B.v[1] * at[1]
    rot = (0, 90, B.yaw_b) if axis == "u" else (90, 0, B.yaw_b)
    B.m.cyl(r, length, to_blender((x, B.y0 + at[2], z)), colour, rot=rot, segments=8, bevel=0)


def window(F, face, t, z, ww, wh, frame, shutter=None):
    F.box(face, t, 0.3, z, ww + 0.8, 0.5, wh + 0.8, frame)
    F.box(face, t, 0.38, z, ww, 0.5, wh, "tint")
    F.box(face, t, 0.5, z, 0.3, 0.4, wh, frame)  # mullion
    F.box(face, t, 0.55, z + wh * 0.1, ww, 0.4, 0.3, frame)  # transom
    F.box(face, t, 0.9, z - wh / 2 - 0.55, ww + 1.4, 1.0, 0.4, frame)  # sill
    if shutter:
        sw = ww / 2 + 0.3
        for s in (-1, 1):
            F.box(face, t + s * (ww / 2 + 0.5 + sw / 2), 0.3, z, sw, 0.4, wh + 0.4, shutter)
            F.box(face, t + s * (ww / 2 + 0.5 + sw / 2), 0.4, z, sw - 0.3, 0.3, 0.4, frame)  # brace


def door_on(F, du, ground, frame, leaf, hood=None):
    F.box("f", du, 0.35, ground + 3.9, 5.2, 0.6, 8.0, frame)
    F.box("f", du, 0.45, ground + 3.5, 4.0, 0.6, 7.2, leaf)
    F.box("f", du, 0.5, ground + 5.2, 1.6, 0.3, 1.6, "tint")
    F.box("f", du, 0.5, ground + 2.2, 3.0, 0.3, 0.5, frame)  # kick plank
    F.box("f", du + 1.3, 0.65, ground + 3.4, 0.4, 0.4, 0.4, "gold")
    F.box("f", du, 2.0, ground - 0.3, 6.4, 2.2, 0.6, "stone")  # step
    if hood:
        F.B.wedge((6.4, 2.2, 1.2), (du, -(F.off + 0.9), ground + 9.0), hood, down="-v")


def gable(B, axis, s0, s1, a0, a1, z0, slope, roof, fill, trim, ends, snow, gwin=None):
    """Gable roof over s0..s1 (the span) and a0..a1 (along the ridge). axis: the direction the ridge runs ('u'/'v').
    Gable ends listed in `ends` ('a0', 'a1') get an infill triangle framed by the roof edge. Returns the ridge height."""
    R, sm, A, am = (s1 - s0) / 2, (s0 + s1) / 2, a1 - a0, (a0 + a1) / 2
    H = R * slope
    if axis == "v":
        P, S, lo, hi = (lambda s, a: (s, a)), (lambda ss, sa: (ss, sa)), "-u", "+u"
    else:
        P, S, lo, hi = (lambda s, a: (a, s)), (lambda ss, sa: (sa, ss)), "-v", "+v"
    for sg, dn in ((-1, lo), (1, hi)):
        B.wedge((A, R, H), (*P(sm + sg * R / 2, am), z0 + H / 2), roof, down=dn)
    bw = 0.9
    Hi = H - bw * math.sqrt(1 + slope * slope) - bw
    for e in ends:
        if Hi < 1.5:
            break
        sgn = -1 if e == "a0" else 1
        ac = (a0 if e == "a0" else a1) + sgn * 0.05
        Ri = Hi / slope
        for sg, dn in ((-1, lo), (1, hi)):
            B.wedge((0.3, Ri, Hi), (*P(sm + sg * Ri / 2, ac), z0 + bw + Hi / 2), fill, down=dn)
        beam_a = ac + sgn * 0.25
        B.box((*S(2 * Ri - 0.8 / slope, 0.3), 0.6), (*P(sm, beam_a), z0 + bw + 0.6), trim)  # tie beam
        if Hi > 7:
            ws = min(3.0, Ri * 0.6)
            wz = z0 + bw + Hi * 0.38
            B.box((*S(ws + 0.8, 0.3), ws + 0.8), (*P(sm, ac + sgn * 0.2), wz), trim)
            B.box((*S(ws, 0.3), ws), (*P(sm, ac + sgn * 0.25), wz), "tint")
            B.box((*S(0.3, 0.3), ws), (*P(sm, ac + sgn * 0.35), wz), trim)
    if snow:
        e = 0.6
        rs = R - e
        for sg, dn in ((-1, lo), (1, hi)):
            base = z0 + e * slope + 0.5
            B.wedge((A - 0.6, rs, rs * slope), (*P(sm + sg * rs / 2, am), base + rs * slope / 2), "white", down=dn)
            B.box((*S(1.3, A - 0.4), 1.4), (*P(sm + sg * (R - 0.45), am), z0 + 0.6), "white")  # drip lip
        B.box((*S(1.6, A - 0.4), 1.0), (*P(sm, am), z0 + H + 0.45), "white")
    else:
        B.box((*S(1.0, A + 0.3), 0.8), (*P(sm, am), z0 + H - 0.05), trim)  # ridge cap
        for s in (s0 + 0.3, s1 - 0.3):
            B.box((*S(0.6, A + 0.2), 0.9), (*P(s, am), z0 + 0.25), trim)  # fascia
    return H


def chimney(B, axis, s, a, z0, roof_h, snow):
    at = (s, a) if axis == "v" else (a, s)
    h = roof_h + 5
    B.box((2.8, 2.8, h), (*at, z0 - 1 + h / 2), "stone")
    B.box((3.4, 3.4, 0.6), (*at, z0 - 1 + h + 0.3), "charcoal")
    B.box((1.6, 1.6, 0.6), (*at, z0 - 1 + h + 0.9), "charcoal")
    if snow:
        B.box((3.0, 3.0, 0.5), (*at, z0 - 1 + h + 0.75), "white")


def balcony(B, bx0, bx1, zf, trim, accent, snow):
    L, mid = bx1 - bx0, (bx0 + bx1) / 2
    B.box((L, 2.8, 0.6), (mid, -1.2, zf - 0.3), trim)
    B.box((L, 0.4, 0.5), (mid, -2.4, zf + 3.0), trim)
    B.box((L, 0.4, 0.4), (mid, -2.4, zf + 0.3), trim)
    for u in (bx0 + 0.2, bx1 - 0.2):
        B.box((0.4, 2.5, 0.45), (u, -1.15, zf + 3.0), trim)
        B.wedge((0.6, 2.4, 2.2), (u + (0.3 if u < mid else -0.3), -1.0, zf - 1.7), trim, down="-v")  # corbel
    n = max(2, int(L / 1.5))
    for i in range(n):
        t = bx0 + (i + 0.5) * L / n
        B.box((0.8, 0.3, 2.4), (t, -2.4, zf + 1.65), trim)
        B.box((1.3, 0.25, 0.7), (t, -2.4, zf + 1.65), accent)  # carved bulge
    if snow:
        B.box((L + 0.2, 0.6, 0.35), (mid, -2.4, zf + 3.35), "white")


def log_pile(B, u0, u1, zp, d, snow):
    L = min(d - 2, 9)
    rows = 4
    for k in range(rows):
        n = 3 if k % 2 == 0 else 2
        for i in range(n):
            u = (u0 + u1) / 2 + (i - (n - 1) / 2) * 0.9
            hcyl(B, 0.45, L, (u, 0.8 + L / 2, zp + 0.45 + 0.8 * k), "wood" if (i + k) % 2 else "brown", "v")
    if snow:
        B.box((1.6, L - 0.4, 0.5), ((u0 + u1) / 2, 0.8 + L / 2, zp + 0.45 + 0.8 * (rows - 1) + 0.55), "white")


KINDS = {}  # (sheet, kind) -> count, printed by world_buildings


def building(B, b, w, d, top, ground, rng, door):
    sheet = b["s"]
    snow = sheet == "snowpeak"
    area = w * d
    if w >= 34 or area >= 900:
        kind = "lodge"
    elif b["f"] == 1 and top - ground <= 16 and area < 450 and rng.random() < 0.6:
        kind = "cabin"
    elif rng.random() < 0.35:
        kind = "shop"
    else:
        kind = "chalet"
    KINDS[(sheet, kind)] = KINDS.get((sheet, kind), 0) + 1
    roof = rng.choice(ROOFS[sheet])
    shutter = rng.choice(SHUTTERS[sheet]) if rng.random() < 0.85 else None
    lower = "stone" if kind == "lodge" else rng.choice(LOWER)
    upper = rng.choice(TIMBER)
    trim = "cream" if upper == "darkbrown" and rng.random() < 0.5 else ("wood" if upper == "darkbrown" else "darkbrown")
    frame = "white" if upper in ("darkbrown", "brown") else "darkbrown"
    accent = shutter if shutter and rng.random() < 0.4 else trim

    # a woodpile in one side of the footprint, under the eave
    x0, x1 = 0.0, w
    pile = None
    if w >= 20 and d >= 10 and kind != "lodge" and rng.random() < 0.55:
        if rng.random() < 0.5:
            x0, pile = 3.2, (0.2, 3.0)
        else:
            x1, pile = w - 3.2, (w - 3.0, w - 0.2)
    W = x1 - x0
    off = 0.75 if kind == "cabin" else 0.0
    F = Face(B, x0, x1, d, off)

    zp = max(ground, 0.0) + 0.4 if ground > 0 else 0.6
    B.box((w + 0.6, d + 0.6, zp), (w / 2, d / 2, zp / 2), "stone")  # plinth / basement
    fl = max(1, round((top - ground) / 11))
    fh = (top - ground) / fl
    z1 = ground + fh

    if kind == "cabin":
        B.box((W, d, top), ((x0 + x1) / 2, d / 2, top / 2), "darkbrown")
        z, k = zp + 0.75, 0
        while z <= top - 0.4:
            col = "wood" if k % 2 else "brown"
            for v in (0.0, d):
                hcyl(B, 0.75, W + 1.6, ((x0 + x1) / 2, v, z), col, "u")
            if z + 0.75 <= top - 0.4:
                for u in (x0, x1):
                    hcyl(B, 0.75, d + 1.6, (u, d / 2, z + 0.75), "brown" if k % 2 else "wood", "v")
            z += 1.5
            k += 1
        fill = "wood"
    else:
        B.box((W, d, z1), ((x0 + x1) / 2, d / 2, z1 / 2), lower)
        B.box((W, d, top - z1), ((x0 + x1) / 2, d / 2, (z1 + top) / 2), upper)
        B.box((W + 0.6, d + 0.6, 0.8), ((x0 + x1) / 2, d / 2, z1), trim)  # belt beam
        fill = upper

    du = (x0 + x1) / 2
    has_balc = kind != "cabin" and fl >= 2 and top - z1 >= 7 and (kind in ("shop", "lodge") or rng.random() < 0.8)

    # windows
    for face, t0, t1 in (("f", x0, x1), ("b", x0, x1), ("l", 0, d), ("r", 0, d)):
        length = t1 - t0
        n = max(1, int((length - 2) / 7))
        for row in range(fl):
            wh = 4.0 if row == 0 else (5.5 if fh >= 11 else 4.5)
            zc = ground + row * fh + (4.8 if row == 0 else 2.0 + wh / 2 + 1.2)
            if zc + wh / 2 + 0.8 > top - 0.3:
                break
            for i in range(n):
                t = t0 + 1 + (length - 2) * (i + 0.5) / n
                if face == "f" and row == 0 and (abs(t - du) < 5.0 or kind in ("shop", "lodge")):
                    continue
                window(F, face, t, zc, 3.0, wh, frame, shutter if face == "f" else None)

    # ground floor front
    if kind in ("shop", "lodge"):
        for a, c in ((x0 + 1, du - 3.4), (du + 3.4, x1 - 1)):
            ww = c - a
            if ww < 3:
                continue
            m = (a + c) / 2
            F.box("f", m, 0.3, ground + 3.6, ww, 0.5, 5.8, frame)
            F.box("f", m, 0.38, ground + 3.8, ww - 0.8, 0.5, 5.0, "tint")
            F.box("f", m, 0.6, ground + 0.6, ww, 0.8, 1.2, trim)  # stall riser
            if fh > 9.6:
                B.wedge((ww + 0.6, 2.2, 1.2), (m, -(off + 1.0), ground + 7.6), roof, down="-v")  # awning
        if kind == "shop" and snow and x1 - du > 6:  # ski rack
            for i in range(4):
                F.box("f", du + 4.6 + i * 0.6, 0.95, ground + 2.8, 0.4, 0.2, 5.5, rng.choice(SKIS))
            F.box("f", du + 5.5, 0.7, ground + 4.6, 3.0, 0.3, 0.4, "charcoal")
    door_on(F, du, ground, frame if kind != "cabin" else "wood", rng.choice(DOORS),
            hood=None if has_balc or kind == "lodge" else roof)

    # balconies (lodge: two, flanking the porch)
    if has_balc:
        if kind == "lodge":
            spans = [(x0 + 0.4, du - 7.5), (du + 7.5, x1 - 0.4)]
        else:
            spans = [(x0 + 0.4, x1 - 0.4)]
        for a, c in spans:
            if c - a >= 5:
                balcony(B, a, c, z1, trim, accent, snow)
        if kind == "shop":
            F.box("f", du, 2.9, z1 + 1.6, min(W * 0.5, 12), 0.3, 2.2, rng.choice(["cream", "red", "navy", "orange"]))
    elif kind == "shop" and top - ground > 11:
        F.box("f", du, 0.4, ground + 9.2, min(W * 0.5, 12), 0.4, 1.8, rng.choice(["cream", "red", "navy", "orange"]))
    if kind == "lodge":
        F.box("f", du, 0.5, ground + 9.2, 9, 0.4, 2.0, "wood")  # lodge board
        F.box("f", du, 0.6, ground + 9.2, 7.6, 0.3, 1.2, "darkbrown")

    # roof
    slope = rng.uniform(1.0, 1.35)
    if kind in ("lodge", "shop"):
        front_gable = False
    elif abs(W - d) < 6:
        front_gable = rng.random() < 0.6
    else:
        front_gable = W <= d + 4 and W <= 30
    if front_gable:
        oh, ohg = 2.4, (3.2 if has_balc else 2.2)
        R = W / 2 + oh
        slope = min(slope, 22 / R)
        H = gable(B, "v", x0 - oh, x1 + oh, -ohg, d + ohg, top, slope, roof, fill, trim, ("a0", "a1"), snow)
        axis, sm, R_, amin, amax = "v", du, R, 1.5, d - 1.5
    else:
        oh, ohg = 3.0 if has_balc else 2.4, 2.2
        R = d / 2 + oh
        slope = min(slope, 22 / R)
        H = gable(B, "u", -oh, d + oh, x0 - ohg, x1 + ohg, top, slope, roof, fill, trim, ("a0", "a1"), snow)
        axis, sm, R_, amin, amax = "u", d / 2, R, x0 + 1.5, x1 - 1.5
        if W >= 18 and H > 5:  # cross gable over the door
            cw = max(10.0, min(16.0, W * 0.4))
            ohc = 3.8 if kind == "lodge" else max(oh, 2.6)
            sc = min(slope, (H - 1.5) / (cw / 2))
            gable(B, "v", du - cw / 2, du + cw / 2, -ohc, d / 2, top - 0.05, sc, roof, fill, trim, ("a0",), snow)
            if kind == "lodge":
                for s in (-1, 1):
                    B.cyl(0.6, top - 0.1 - ground, (du + s * (cw / 2 - 1.0), -(ohc - 0.8), (top - 0.1 + ground) / 2), "wood", segments=8)
    # chimneys
    for _ in range(2 if kind == "lodge" else (1 if rng.random() < 0.85 else 0)):
        frac = rng.uniform(0.25, 0.5)
        s = sm + rng.choice((-1, 1)) * R_ * frac
        a = rng.uniform(amin, amax) if amax > amin else (amin + amax) / 2
        chimney(B, axis, s, a, top, H * (1 - frac), snow)

    if pile:
        log_pile(B, pile[0], pile[1], zp, d, snow)
