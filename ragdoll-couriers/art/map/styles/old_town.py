"""Old Town: terraced townhouses shoulder to shoulder, ported from art/assets/world.py townhouse() and shop().

Each footprint is split into one or two house bays (a terrace), every bay with its own render or brick colour and
roof: a side gable (an M of gables on deep plots) with dormers and a chimney, a front-facing parapet gable (some
with a clock), or a slate mansard with dormers. Sash windows with sills, lintels and keystones, shutters or window
boxes or an iron balcony on some; stone quoins, string course and cornice. The door bay is a shop (striped awning,
blank sign board, hanging blade sign on some) or a front door with a fanlight, hood or pediment and a step.
"""

from styles.houses import hull


WALLS = ["brick", "brick", "brick", "cream", "yellow", "pink", "skyblue", "coral", "teal", "tan", "white", "orange"]
ROOFS = ["charcoal", "charcoal", "charcoal", "darkbrown", "rust", "rust", "grey", "teal"]
DOORS = ["navy", "darkgreen", "teal", "coral", "wood", "darkbrown", "black", "red", "skyblue"]
SHUTTERS = ["darkgreen", "navy", "teal", "skyblue", "wood", "coral", "charcoal"]
AWNINGS = ["red", "navy", "darkgreen", "teal", "coral", "yellow", "skyblue", "pink", "darkbrown"]
SIGNS = ["navy", "black", "darkgreen", "darkbrown", "red", "teal", "cream"]
FLOWERS = ["pink", "red", "yellow", "magenta", "coral", "white"]


def _face(B, w, d, face, t, out, st, so, h, z, col):
    """Box on a wall face: t along the face, centred `out` studs outside it (st along, so out of the wall, h up)."""
    if face == "front":
        B.box((st, so, h), (t, -out, z), col)
    elif face == "back":
        B.box((st, so, h), (t, d + out, z), col)
    elif face == "left":
        B.box((so, st, h), (-out, t, z), col)
    else:
        B.box((so, st, h), (w + out, t, z), col)


def _window(B, w, d, face, t, z, trim, ww=2.8, wh=5.2, full=True):
    """Sash window: frame, glass, sill; the street side also gets the meeting rail, mullion, lintel and keystone."""
    _face(B, w, d, face, t, 0.1, ww + 0.6, 0.4, wh + 0.6, z, trim)
    _face(B, w, d, face, t, 0.2, ww, 0.4, wh, z, "glass")
    _face(B, w, d, face, t, 0.3, ww + 1.0, 0.8, 0.35, z - wh / 2 - 0.45, trim)  # sill
    if full:
        _face(B, w, d, face, t, 0.3, ww, 0.3, 0.3, z, trim)  # meeting rail
        _face(B, w, d, face, t, 0.32, 0.2, 0.3, wh, z, trim)
        _face(B, w, d, face, t, 0.2, ww + 1.0, 0.5, 0.6, z + wh / 2 + 0.5, trim)  # lintel
        _face(B, w, d, face, t, 0.25, 0.8, 0.6, 0.9, z + wh / 2 + 0.5, trim)  # keystone


def _shop(B, x0, x1, ground, rng, trim, door_u=None):
    """Ground-floor shopfront between x0 and x1 (door at door_u, or a display window only): pilasters, glazing,
    stall riser, striped awning, blank sign board, and on some a hanging blade sign."""
    w = x1 - x0
    mid = (x0 + x1) / 2
    shopcol = rng.choice(["white", "cream", "darkgreen", "navy", "darkbrown", "black", "wood", "teal"])
    for x in (x0 + 0.5, x1 - 0.5):  # pilasters
        B.box((1.0, 0.9, 8.6), (x, -0.25, ground + 4.3), trim)
    B.box((w - 2.0, 0.4, 6.4), (mid, -0.1, ground + 4.0), shopcol)  # window frame
    B.box((w - 2.2, 0.6, 1.2), (mid, -0.25, ground + 0.6), rng.choice(["charcoal", "wood", shopcol]))  # stall riser
    if door_u is None:
        B.box((w - 3.0, 0.5, 4.6), (mid, -0.15, ground + 4.2), "glass")
    else:
        du = min(max(door_u, x0 + 3.2), x1 - 3.2)
        B.box((4.4, 0.5, 7.4), (du, -0.15, ground + 3.7), shopcol)  # door case
        B.box((3.4, 0.6, 6.6), (du, -0.2, ground + 3.3), "glass")
        B.box((3.4, 0.7, 0.5), (du, -0.25, ground + 3.3), shopcol)  # push bar
        B.box((0.3, 0.8, 1.6), (du + 1.1, -0.3, ground + 3.3), "gold")
        for a, b in ((x0 + 1.5, du - 2.4), (du + 2.4, x1 - 1.5)):  # display glass either side
            if b - a > 1.2:
                B.box((b - a, 0.5, 4.6), ((a + b) / 2, -0.15, ground + 4.2), "glass")
    # awning: sloping stripes (a valance flap under each), the high edge buried in the wall
    a, b = rng.sample(AWNINGS, 2) if rng.random() < 0.3 else (rng.choice(AWNINGS), rng.choice(["white", "cream"]))
    n = max(3, round((w - 0.8) / 1.8))
    sw = (w - 0.8) / n
    for i in range(n):
        u = x0 + 0.4 + sw * (i + 0.5)
        col = a if i % 2 == 0 else b
        B.wedge((sw, 3.4, 1.6), (u, -1.6, ground + 7.0), col, down="-v")
        B.box((sw, 0.2, 0.7), (u, -3.35, ground + 5.9), col)
    # sign board (blank, for a SurfaceGui) in a frame
    B.box((w * 0.8 + 0.4, 0.4, 2.2), (mid, -0.25, ground + 8.9), trim)
    B.box((w * 0.8, 0.5, 1.8), (mid, -0.35, ground + 8.9), rng.choice(SIGNS))
    if rng.random() < 0.35:  # blade sign on an iron bracket
        x = x0 + 1.0 if rng.random() < 0.5 else x1 - 1.0
        B.box((0.3, 2.9, 0.3), (x, -1.5, ground + 12.6), "black")
        B.box((0.4, 2.2, 2.2), (x, -1.9, ground + 11.2), rng.choice(SIGNS))


def _house_door(B, du, ground, rng, trim):
    """Front door: case, panelled leaf, fanlight, a hood or a pediment, knob and a step."""
    col = rng.choice(DOORS)
    B.box((5.0, 0.4, 9.0), (du, -0.1, ground + 4.5), trim)
    B.box((3.8, 0.5, 7.0), (du, -0.15, ground + 3.5), col)
    B.box((2.6, 0.5, 2.0), (du, -0.25, ground + 4.9), col)  # raised panel
    B.box((3.8, 0.5, 1.2), (du, -0.15, ground + 7.9), "glass")  # fanlight
    B.box((0.4, 0.6, 0.4), (du + 1.3, -0.35, ground + 3.4), "gold")
    if rng.random() < 0.5:  # pediment
        for s, down in ((-1, "-u"), (1, "+u")):
            B.wedge((1.2, 3.0, 1.6), (du + s * 1.5, -0.5, ground + 9.8), trim, down=down)
        B.box((6.4, 1.4, 0.5), (du, -0.5, ground + 9.2), trim)
    else:  # flat hood on brackets
        B.box((6.0, 1.6, 0.6), (du, -0.7, ground + 9.3), rng.choice([trim, "charcoal", col]))
        for s in (-1, 1):
            B.box((0.5, 1.2, 1.2), (du + s * 2.6, -0.5, ground + 8.5), trim)
    B.box((5.6, 1.4, ground + 0.3), (du, -0.6, (ground + 0.3) / 2), "stone")  # step


def _gable_side(B, x0, x1, d, z0, rng, roof, wall, trim, dormers, ends=()):
    """Ridge along the front (an M of ridges on deep plots); dormers on the front slope; chimney by the ridge."""
    bw = x1 - x0
    nr = max(1, round(d / 20))
    rd = d / nr
    ov = 0.9
    rise = min(rd * 0.45, 9.0)
    for r in range(nr):
        vs = r * rd
        f_ov = ov if r == 0 else 0.0
        b_ov = ov if r == nr - 1 else 0.0
        B.wedge((bw, rd / 2 + f_ov, rise), (x0 + bw / 2, vs + rd / 4 - f_ov / 2, z0 + rise / 2), roof, down="-v")
        B.wedge((bw, rd / 2 + b_ov, rise), (x0 + bw / 2, vs + 3 * rd / 4 + b_ov / 2, z0 + rise / 2), roof, down="+v")
        B.box((bw, 0.8, 0.6), (x0 + bw / 2, vs + rd / 2, z0 + rise + 0.05), "darkbrown")  # ridge cap
        for u in ends:  # wall-coloured gable end, 0.15 proud of the roof's end and tucked under its slope
            for s, down in ((-1, "-v"), (1, "+v")):
                B.wedge((0.6, rd / 2, rise - 0.3), (u, vs + rd / 2 + s * rd / 4, z0 + (rise - 0.3) / 2), wall, down=down)
    k = rise / (rd / 2 + ov)  # front slope: height per stud inwards
    fv = 1.2
    depth = min(4.3 / k + 0.4, rd / 2 - fv - 0.3)
    hd = min(3.8, k * depth - 0.4)
    if dormers and hd >= 2.4:
        n = max(1, int(bw // 7))
        for i in range(n):
            u = x0 + bw * (i + 0.5) / n
            zb = z0 + k * (fv + ov) - 0.3
            B.box((3.4, depth, hd), (u, fv + depth / 2, zb + hd / 2), wall)
            B.box((2.2, 0.5, hd - 1.2), (u, fv - 0.1, zb + hd / 2), "glass")
            B.box((2.8, 0.4, hd - 0.6), (u, fv, zb + hd / 2), trim)
            for s, down in ((-1, "-u"), (1, "+u")):
                B.wedge((depth + 0.6, 2.0, 1.6), (u + s * 1.0, fv + depth / 2 - 0.3, zb + hd + 0.75), roof, down=down)
    _chimney(B, x0 + 1.2, rd / 2 + 1.6, z0, rise + 3.5, rng)


def _gable_front(B, x0, x1, d, z0, rng, roof, wall, trim, clock):
    """Ridge running back from the street: a wall-coloured parapet gable on the front, a clock or attic window."""
    bw = x1 - x0
    rise = min(bw * 0.5, 9.5)
    for s, down in ((-1, "-u"), (1, "+u")):
        B.wedge((d + 0.2, bw / 2, rise), (x0 + bw / 2 + s * bw / 4, (d + 1.0) / 2, z0 + rise / 2), roof, down=down)
    B.box((0.8, d + 0.4, 0.6), (x0 + bw / 2, (d + 1.0) / 2, z0 + rise + 0.05), "darkbrown")  # ridge cap
    for s, down in ((-1, "-u"), (1, "+u")):  # parapet gable, standing proud of the roof slope
        B.wedge((1.0, bw / 2, rise + 0.8), (x0 + bw / 2 + s * bw / 4, 0.4, z0 + (rise + 0.8) / 2), wall, down=down)
    B.box((1.4, 1.2, 1.6), (x0 + bw / 2, 0.4, z0 + rise + 1.4), trim)  # finial block
    zc = z0 + rise * 0.38
    if clock and rise >= 6:
        B.box((3.4, 0.3, 3.4), (x0 + bw / 2, -0.2, zc), "gold")
        B.box((2.8, 0.3, 2.8), (x0 + bw / 2, -0.3, zc), "white")
        B.box((0.3, 0.2, 1.2), (x0 + bw / 2, -0.5, zc + 0.5), "black")
        B.box((0.9, 0.2, 0.3), (x0 + bw / 2 + 0.4, -0.55, zc), "black")
    elif rise >= 5:
        B.box((2.4, 0.4, 2.8), (x0 + bw / 2, -0.15, zc), trim)
        B.box((1.8, 0.5, 2.2), (x0 + bw / 2, -0.2, zc), "glass")
    _chimney(B, x0 + bw * 0.3, d * 0.7, z0, rise * 0.6 + 3.5, rng)


def _mansard(B, x0, x1, d, z0, rng, roof, wall, trim):
    """Steep slate slopes on all four sides, a flat lead top, dormers on the front slope."""
    bw = x1 - x0
    ms, mh = 3.0, 7.0
    # one mitred frustum (four wedges left their vertical end triangles showing at the corners)
    lo = [(x0, -0.4), (x1, -0.4), (x0, d + 0.4), (x1, d + 0.4)]
    hi = [(x0 + ms, ms - 0.4), (x1 - ms, ms - 0.4), (x0 + ms, d + 0.4 - ms), (x1 - ms, d + 0.4 - ms)]
    hull(B, [(u, v, z0) for u, v in lo] + [(u, v, z0 + mh) for u, v in hi], roof)
    cw, cd = bw - 2 * ms + 0.2, d + 0.8 - 2 * ms + 0.2
    B.box((cw + 0.6, cd + 0.6, 0.5), (x0 + bw / 2, d / 2, z0 + mh + 0.2), "grey")  # lead top
    n = max(1, int(bw // 6.5))
    for i in range(n):
        u = x0 + bw * (i + 0.5) / n
        B.box((3.0, ms, 4.2), (u, 0.6 + ms / 2, z0 + 3.7), wall)
        B.box((2.4, 0.4, 3.4), (u, 0.5, z0 + 3.9), trim)
        B.box((1.8, 0.5, 2.8), (u, 0.45, z0 + 3.9), "glass")
        B.box((3.6, ms + 0.4, 0.5), (u, 0.5 + ms / 2, z0 + 6.0), "grey")
    _chimney(B, x0 + bw / 2 + 0.6, d * 0.6, z0 + mh, 3.5, rng)


def _chimney(B, u, v, z0, h, rng):
    """Brick stack from z0 up h studs, a stone cap and two pots."""
    B.box((1.8, 2.8, h), (u, v, z0 + h / 2), "brick")
    B.box((2.3, 3.3, 0.5), (u, v, z0 + h + 0.2), "stone")
    for s in (-0.7, 0.7):
        B.cyl(0.4, 1.3, (u, v + s, z0 + h + 1.0), rng.choice(["rust", "rust", "orange"]), segments=6)


def building(B, b, w, d, top, ground, rng, door):
    # where the plan's delivery door is along the front
    du = w / 2
    if door:
        dx, dz = b["door"][0] - B.o[0], b["door"][2] - B.o[1]
        du = dx * B.u[0] + dz * B.u[1]
    du = min(max(du, 3.2), w - 3.2)
    nb = 1 if w < 15 else 2
    cut = w / 2 + rng.uniform(-1.5, 1.5) if nb == 2 else w
    bays = [(0.0, cut)] if nb == 1 else [(0.0, cut), (cut, w)]
    floors = max(2, round((top - ground) / 10))
    stone = rng.choice(["stone", "stone", "cream", "white"])

    # bodies (a different render or brick per bay), plinth, string course, cornice
    walls = []
    for x0, x1 in bays:
        wall = rng.choice(WALLS)
        while walls and wall == walls[-1]:
            wall = rng.choice(WALLS)
        walls.append(wall)
        B.box((x1 - x0, d, top), ((x0 + x1) / 2, d / 2, top / 2), wall)
    trims = [stone if wl in ("brick", "orange", "coral", "teal") else ("white" if wl not in ("white", "cream") else "stone") for wl in walls]
    B.box((w - 0.1, d + 0.3, ground + 0.8), (w / 2, d / 2, (ground + 0.8) / 2), "stone")
    B.box((w - 0.1, d + 0.4, 0.5), (w / 2, d / 2, ground + 10.0), trims[0])
    B.box((w + 0.1, d + 1.4, 1.0), (w / 2, d / 2, top), trims[0])  # cornice
    B.box((w - 0.1, d + 0.8, 0.5), (w / 2, d / 2, top - 1.0), trims[0])
    # quoins up the two front corners, long and short blocks
    z = ground + 1.4
    k = 0
    while z < top - 2.2:
        q = 1.8 if k % 2 == 0 else 1.1
        for x, sgn in ((0.0, 1), (w, -1)):
            B.box((q, q, 1.1), (x + sgn * (q / 2 - 0.2), q / 2 - 0.2, z + 0.55), stone)
        z += 1.35
        k += 1
    if nb == 2:  # party pilaster
        B.box((1.0, 0.6, top - ground - 2.2), (cut, -0.1, (ground + 0.8 + top - 1.4) / 2), stone)

    z0 = top + 0.4  # roofs sit on the cornice (sunk 0.1 into it)
    for i, (x0, x1) in enumerate(bays):
        bw = x1 - x0
        wall, trim = walls[i], trims[i]
        has_door = door and x0 <= du <= x1
        a, c = x0 + (0.6 if i == 0 else 0.7), x1 - (0.6 if i == nb - 1 else 0.7)
        n = max(1, int((c - a + 1) / 5))
        pitch = (c - a) / n
        slots = [a + pitch * (j + 0.5) for j in range(n)]
        shutters = pitch >= 6.8 and rng.random() < 0.45
        boxes = not shutters and rng.random() < 0.45
        balcony = rng.random() < 0.25 and floors >= 3
        flower = rng.choice(FLOWERS)
        scol = rng.choice(SHUTTERS)

        # ground floor
        if has_door and bw >= 11 and rng.random() < 0.55:
            _shop(B, x0 + (0.6 if i == 0 else 0.7), x1 - (0.6 if i == nb - 1 else 0.7), ground, rng, trim, du)
        elif has_door:
            _house_door(B, du, ground, rng, trim)
            for t in slots:
                if abs(t - du) > 4.6:
                    _window(B, w, d, "front", t, ground + 4.8, trim, wh=4.8)
        elif bw >= 11 and rng.random() < 0.4:
            _shop(B, x0 + 0.7, x1 - (0.6 if i == nb - 1 else 0.7), ground, rng, trim)
        else:
            for t in slots:
                _window(B, w, d, "front", t, ground + 4.8, trim, wh=4.8)

        # upper floors on the street side
        for f in range(1, floors):
            zc = ground + f * 10 + 5.0
            if zc + 3.4 > top - 1.5:
                break
            for t in slots:
                _window(B, w, d, "front", t, zc, trim)
                if shutters:
                    for s in (-1, 1):
                        B.box((1.3, 0.3, 5.6), (t + s * 2.4, -0.15, zc), scol)
                elif boxes and not (balcony and f == 1):
                    B.box((3.6, 0.8, 0.8), (t, -0.75, zc - 2.5), "darkgreen")
                    B.box((3.2, 0.6, 0.5), (t, -0.75, zc - 1.9), flower)
            if balcony and f == 1:  # iron balcony across the bay
                lo, hi = x0 + 1.2, x1 - 1.2
                zb = ground + 10.5
                B.box((hi - lo, 1.9, 0.4), ((lo + hi) / 2, -0.85, zb), "stone")
                B.box((hi - lo + 0.2, 0.25, 0.3), ((lo + hi) / 2, -1.65, zb + 3.0), "black")
                B.box((hi - lo + 0.2, 0.2, 0.25), ((lo + hi) / 2, -1.65, zb + 0.7), "black")
                m = max(2, int((hi - lo) / 1.4))
                for j in range(m + 1):
                    B.box((0.2, 0.16, 2.6), (lo + 0.1 + (hi - lo - 0.2) * j / m, -1.65, zb + 1.6), "black")

        # back: plain sash windows on every floor
        for f in range(floors):
            zc = ground + f * 10 + 5.0
            if zc + 3.4 > top - 1.5:
                break
            for t in slots:
                _window(B, w, d, "back", t, zc, trim, full=False)

        # roof
        pick = rng.random()
        if pick < 0.3 and bw <= 17:
            _gable_front(B, x0, x1, d, z0, rng, rng.choice(ROOFS), wall, trim, rng.random() < 0.25)
        elif pick < 0.62:
            _mansard(B, x0, x1, d, z0, rng, rng.choice(["charcoal", "charcoal", "grey", "navy"]), wall, trim)
        else:
            ends = ([x0 + 0.15] if i == 0 else []) + ([x1 - 0.15] if i == nb - 1 else [])
            _gable_side(B, x0, x1, d, z0, rng, rng.choice(ROOFS), wall, trim, rng.random() < 0.7, ends)

    # the two ends: a few windows up the side walls (blank where a neighbour leans on them)
    m = max(1, int((d - 4) // 9))
    for face in ("left", "right"):
        if rng.random() < 0.15:
            continue
        trim = trims[0] if face == "left" else trims[-1]
        for f in range(1, floors):
            zc = ground + f * 10 + 5.0
            if zc + 3.4 > top - 1.5:
                break
            for j in range(m):
                _window(B, w, d, face, 2 + (d - 4) * (j + 0.5) / m, zc, trim, full=False)
