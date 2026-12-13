"""Dust Creek: a chunky desert-canyon frontier town. Two families:
- wooden false-front stores and saloons (a tall front board over a lower roof, a covered boardwalk with posts, a
  gallery balcony on two-floor ones, swing doors on saloons, blank sign boards);
- adobe houses (rounded corners and parapets, protruding vigas, bright painted trim, a portal porch or a stepped
  pueblo upper floor with a ladder).
A few carry a wooden water tower on a stand on the roof."""

BOARDS = ["wood", "tan", "cardboard", "sand", "cream", "brown", "lightgrey"]  # sun-bleached planks
PAINTED = ["red", "teal", "yellow", "coral", "skyblue", "cream", "green", "orange"]
TRIMS = ["red", "teal", "yellow", "skyblue", "white", "orange", "green", "navy", "coral", "blue"]
ROOFS = ["rust", "brown", "darkbrown", "steel", "red"]
ADOBE = ["sand", "tan", "coral", "orange", "cream", "cardboard", "sand"]
SIGNS = ["cream", "white", "black", "navy", "red", "darkgreen"]


def fbox(B, w, d, face, t, out, z, sa, so, sz, col, f0=0.0):
    """A box on a wall face: t along the face, `out` = centre distance outside the wall plane. Faces: f (front, plane
    v=-f0), b (back), l (u=0), r (u=w)."""
    if face == "f":
        B.box((sa, so, sz), (t, -f0 - out, z), col)
    elif face == "b":
        B.box((sa, so, sz), (t, d + out, z), col)
    elif face == "l":
        B.box((so, sa, sz), (-out, t, z), col)
    else:
        B.box((so, sa, sz), (w + out, t, z), col)


def window(B, w, d, face, t, z, ww, wh, trim, f0=0.0, shutters=None):
    fbox(B, w, d, face, t, 0.15, z, ww + 0.8, 0.5, wh + 0.8, trim, f0)  # frame: 0.4 proud
    fbox(B, w, d, face, t, 0.25, z, ww, 0.5, wh, "tintdark", f0)  # glass: 0.5 proud
    fbox(B, w, d, face, t, 0.3, z, 0.25, 0.7, wh, trim, f0)  # mullion: 0.65 proud
    fbox(B, w, d, face, t, 0.4, z - wh / 2 - 0.45, ww + 1.4, 0.8, 0.35, trim, f0)  # sill
    if shutters:
        for s in (-1, 1):
            fbox(B, w, d, face, t + s * (ww / 2 + 0.4 + 0.75), 0.22, z, 1.5, 0.45, wh + 0.6, shutters, f0)


def door(B, du, ground, trim, leaf, f0=0.0, saloon=False):
    fbox(B, 0, 0, "f", du, 0.15, ground + 3.9, 5.0, 0.5, 7.8, trim, f0)
    if saloon:  # dark doorway with half-height swing doors in front
        fbox(B, 0, 0, "f", du, 0.25, ground + 3.5, 4.0, 0.5, 7.0, "charcoal", f0)
        for s in (-1, 1):
            fbox(B, 0, 0, "f", du + s * 1.0, 0.75, ground + 3.8, 1.8, 0.3, 3.2, leaf, f0)
            fbox(B, 0, 0, "f", du + s * 1.0, 0.95, ground + 5.2, 1.6, 0.15, 0.6, trim, f0)  # top rail
    else:
        fbox(B, 0, 0, "f", du, 0.25, ground + 3.5, 4.0, 0.5, 7.0, leaf, f0)
        fbox(B, 0, 0, "f", du, 0.4, ground + 5.0, 2.6, 0.4, 2.2, "glass", f0)  # glass light
        fbox(B, 0, 0, "f", du + 1.3, 0.6, ground + 3.4, 0.4, 0.5, 0.4, "gold", f0)  # handle


def water_tower(B, cu, cv, z0, legs, r, rng):
    """Wooden tank on four legs; z0 = foot of the legs, legs = their height."""
    for su in (-1, 1):
        for sv in (-1, 1):
            B.box((0.6, 0.6, legs), (cu + su * r * 0.7, cv + sv * r * 0.7, z0 + legs / 2), "darkbrown")
    B.box((r * 1.4 + 0.8, 0.4, 0.5), (cu, cv - r * 0.7, z0 + legs * 0.55), "darkbrown")  # cross braces
    B.box((0.4, r * 1.4 + 0.8, 0.5), (cu + r * 0.7, cv, z0 + legs * 0.55), "darkbrown")
    B.box((r * 2 + 0.6, r * 2 + 0.6, 0.5), (cu, cv, z0 + legs + 0.25), "wood")  # deck
    th = 5.0
    tank = rng.choice(["wood", "wood", "brown", "tan"])
    B.cyl(r, th, (cu, cv, z0 + legs + 0.5 + th / 2), tank)
    for k in (0.25, 0.75):
        B.cyl(r + 0.12, 0.4, (cu, cv, z0 + legs + 0.5 + th * k), "steel")
    B.cyl(r + 0.5, 2.0, (cu, cv, z0 + legs + 0.5 + th + 1.0), rng.choice(["rust", "red", "darkbrown"]), r2=0.3)


def false_front(B, w, d, top, ground, rng, door_on):
    wall = rng.choice(BOARDS)
    face = wall if rng.random() < 0.4 else rng.choice(PAINTED)
    trim = rng.choice([t for t in TRIMS if t != face])
    roofc = rng.choice(ROOFS)
    saloon = rng.random() < 0.4
    two = top > 17
    rise = rng.uniform(4.5, 7.5)
    H = top + rise
    f0 = 0.7  # the front board's face is 0.7 in front of the body
    B.box((w, d, top), (w / 2, d / 2, top / 2), wall)
    # the roof behind stays below the front board
    rr = min(rise - 1.4, w * 0.22)
    if rng.random() < 0.6:  # gable, ridge running back from the front board
        side = w / 2 + 0.6
        B.wedge((d + 0.6, side, rr), (w / 2 - side / 2, (d + 0.6) / 2, top + rr / 2), roofc, down="-u")
        B.wedge((d + 0.6, side, rr), (w / 2 + side / 2, (d + 0.6) / 2, top + rr / 2), roofc, down="+u")
        B.box((0.8, d + 0.8, 0.6), (w / 2, (d + 0.6) / 2, top + rr), "darkbrown")
    else:  # lean-to falling to the back
        B.wedge((w + 0.6, d + 0.6, rr), (w / 2, (d + 0.6) / 2, top + rr / 2), roofc, down="+v")
    # front board, shaped on top
    shape = rng.choice(["stepped", "round", "pediment", "flat"])
    W = w + 0.4
    if shape == "stepped":
        tiers = [(W, top + rise * 0.45), (W * 0.62, top + rise * 0.78), (W * 0.3, H)]
    elif shape == "round":
        base = top + rise * 0.35
        tiers = [(W, base)] + [(W * (1 - (k / 4) ** 2) ** 0.5, base + (H - base) * k / 3) for k in (1, 2, 3)]
    elif shape == "pediment":
        tiers = [(W, top + rise * 0.55)]
    else:
        tiers = [(W, H - 1.0)]
    z = 0.0
    for k, (tw, tz) in enumerate(tiers):
        depth = 0.8 - 0.1 * k
        B.box((tw, depth, tz - z), (w / 2, -0.3, (z + tz) / 2), face)
        B.box((tw + 0.8, depth + 0.6, 0.6), (w / 2, -0.3, tz), trim)  # cap board
        z = tz
    hb = tiers[0][1]
    if shape == "pediment":
        ph = H - hb
        B.wedge((0.8, W / 2, ph), (w / 2 - W / 4, -0.3, hb + ph / 2), face, down="-u")
        B.wedge((0.8, W / 2, ph), (w / 2 + W / 4, -0.3, hb + ph / 2), face, down="+u")
        B.box((1.2, 1.2, 1.2), (w / 2, -0.3, H + 0.3), trim)  # finial
    elif shape == "flat":  # deep bracketed cornice
        B.box((W + 1.6, 1.8, 1.0), (w / 2, -0.6, H - 0.5), trim)
        for t in (1.0, w / 2, w - 1.0):
            B.box((0.6, 1.0, 1.4), (t, -1.0, H - 1.7), trim)
    for t in (0.2, w - 0.2):  # corner boards
        B.box((0.8, 1.0, hb - 0.3), (t, -0.6, (hb - 0.3) / 2), trim)
    # boardwalk, posts and porch roof (a gallery balcony on two-floor ones)
    B.box((w + 0.4, 4.0, ground + 0.6), (w / 2, -1.9, (ground - 0.6) / 2), "wood")
    roof_z = top - 1.8 if two else ground + 8.2
    posts = max(2, round(w / 6)) + 1
    for i in range(posts):
        B.box((0.6, 0.6, roof_z - ground), (0.5 + (w - 1) * i / (posts - 1), -3.3, (ground + roof_z) / 2), trim)
    B.box((w + 0.4, 0.8, 0.6), (w / 2, -3.3, roof_z - 0.3), trim)
    B.wedge((w + 0.8, 4.0, 1.2), (w / 2, -1.9, roof_z + 0.6), roofc, down="-v")
    if two:
        gz = ground + 9.6
        B.box((w + 0.4, 3.9, 0.5), (w / 2, -2.3, gz), "wood")
        B.box((w + 0.1, 0.25, 1.3), (w / 2, -3.6, gz + 0.9), face if face != wall else trim)
        B.box((w + 0.4, 0.5, 0.35), (w / 2, -3.6, gz + 1.7), trim)
        n = max(1, int(w // 7))
        for i in range(n):
            window(B, w, d, "f", w * (i + 0.5) / n, ground + 15.2, 2.6, 4.2, trim, f0)
    # sign board between the porch roof and the top of the front board
    s0, s1 = roof_z + 1.5, hb - 0.7
    sz = max(2.0, min(3.4, s1 - s0))
    sw = w * rng.uniform(0.55, 0.75)
    sc = (s0 + s1) / 2 if s1 - s0 >= 2.0 else s0 + 1.0
    fbox(B, w, d, "f", w / 2, 0.2, sc, sw + 0.6, 0.3, sz + 0.6, trim, f0)
    fbox(B, w, d, "f", w / 2, 0.25, sc, sw, 0.4, sz, rng.choice([s for s in SIGNS if s != face]), f0)
    # ground floor: door with a window either side
    du = w / 2 + (rng.uniform(-0.12, 0.12) * w if w > 16 else 0)
    if door_on:
        door(B, du, ground, trim, rng.choice(["darkbrown", "wood", trim, "red"]), f0, saloon)
    for a, b in ((0.8, du - 3.0), (du + 3.0, w - 0.8)):
        span = b - a
        if span < 3.2:
            continue
        ww = min(span - 1.6, 3.2 if saloon else 6.0)
        window(B, w, d, "f", (a + b) / 2, ground + (4.2 if saloon else 3.9), ww, 4.0 if saloon else 4.6, trim, f0)
    # side and back windows
    floors = 2 if two else 1
    shut = rng.choice([None, trim, "darkbrown"])
    for fc, length in (("l", d), ("r", d), ("b", w)):
        n = max(1, int((length - 2) // 8))
        for f in range(floors):
            for i in range(n):
                window(B, w, d, fc, 1 + (length - 2) * (i + 0.5) / n, ground + 5 + 10 * f, 2.4, 3.6, trim, 0, shut)
    # extras: barrels or crates on the boardwalk, a stovepipe, a water tower
    for t in (1.6, w - 1.6):
        if rng.random() < 0.5:
            if saloon or rng.random() < 0.5:
                B.cyl(0.85, 2.4, (t, -2.0, ground + 1.2), "wood")
                B.cyl(0.95, 0.3, (t, -2.0, ground + 1.7), "steel")
            else:
                B.box((1.8, 1.8, 1.8), (t, -2.0, ground + 0.9), "cardboard")
    if rng.random() < 0.6:
        B.cyl(0.35, rr + 3.5, (w * 0.3, d * 0.78, top + (rr + 3.5) / 2), "charcoal", segments=8)
        B.cyl(0.7, 0.6, (w * 0.3, d * 0.78, top + rr + 3.6), "charcoal", r2=0.2, segments=8)
    if rng.random() < 0.06 and min(w, d) >= 9:
        r = min(w * 0.22, d * 0.28, 3.0)
        water_tower(B, w * 0.72, d * 0.68, top, rr + 4.0, r, rng)


def parapet(B, u0, v0, uw, vd, z, h, col):
    """A ring of parapet walls round a flat roof (outer faces 0.1-0.2 proud; corner pieces never share a plane)."""
    for v in (v0 + 0.3, v0 + vd - 0.3):
        B.box((uw + 0.4, 0.8, h), (u0 + uw / 2, v, z + h / 2), col)
    for u in (u0 + 0.3, u0 + uw - 0.3):
        B.box((0.8, vd, h - 0.2), (u, v0 + vd / 2, z + (h - 0.2) / 2), col)


def adobe_block(B, u0, v0, uw, vd, z0, z1, wall, beam, rng, hump, vigas, r):
    B.box((uw, vd, z1 - z0), (u0 + uw / 2, v0 + vd / 2, (z0 + z1) / 2), wall)
    ph = 2.0
    parapet(B, u0, v0, uw, vd, z1, ph, wall)
    for cu in (u0, u0 + uw):  # rounded buttress corners
        for cv in (v0, v0 + vd):
            B.cyl(r, z1 + ph - 0.4 - z0, (cu, cv, (z0 + z1 + ph - 0.4) / 2), wall, segments=8)
    if hump:  # rounded rise in the middle of the front parapet
        for k, (fw, fh) in enumerate(((uw * 0.45, 1.2), (uw * 0.28, 2.2))):
            B.box((fw, 0.6 - 0.1 * k, fh + 0.5), (u0 + uw / 2, v0 + 0.3, z1 + ph - 0.5 + (fh + 0.5) / 2), wall)
    if vigas:
        n = max(2, int((uw - 2) / 2.8))
        for i in range(n):
            B.box((0.8, 1.8, 0.8), (u0 + 1 + (uw - 2) * (i + 0.5) / n, v0 - 0.7, z1 - 1.6), beam)


def adobe(B, w, d, top, ground, rng, door_on):
    wall = rng.choice(ADOBE)
    trim = rng.choice(["teal", "skyblue", "blue", "green", "red", "yellow", "navy"])
    beam = rng.choice(["darkbrown", "brown", "wood"])
    two = top > 17
    portal = rng.random() < 0.5 and w >= 13
    du = w / 2 + (rng.uniform(-0.15, 0.15) * w if w > 16 else 0)
    if two:
        z1 = round(top / 2 + 0.5)
        adobe_block(B, 0, 0, w, d, 0, z1, wall, beam, rng, False, not portal, 1.0)
        if d >= 10:  # pueblo step: the upper floor sits back with a roof terrace in front
            sv = min(max(d * 0.4, 3.5), d - 5)
            uw = w if rng.random() < 0.5 else w * rng.uniform(0.6, 0.8)
            u0 = 0 if rng.random() < 0.5 else w - uw
        else:  # too shallow: step it sideways instead
            sv, uw = 0.0, w * rng.uniform(0.5, 0.65)
            u0 = 0 if du > w / 2 else w - uw
        adobe_block(B, u0, sv, uw, d - sv, z1, top, wall, beam, rng, rng.random() < 0.5, True, 0.85)
        n = max(1, int(uw // 7))
        for i in range(n):
            window(B, w, d, "f", u0 + uw * (i + 0.5) / n, z1 + 5, 2.4, 3.4, trim, -sv)
        if sv >= 3.5:  # ladder up to the upper roof
            lu = u0 + uw * rng.choice((0.2, 0.8))
            lh = top - z1 + 3.0
            for s in (-1, 1):
                B.box((0.3, 0.3, lh), (lu + s * 0.75, sv - 1.0, z1 + lh / 2), beam)
            k = 1.2
            while k < lh - 0.5:
                B.box((1.5, 0.25, 0.25), (lu, sv - 1.0, z1 + k), "wood")
                k += 1.5
        roof = (u0 + uw * 0.5, sv + (d - sv) * 0.6, top)
    else:
        adobe_block(B, 0, 0, w, d, 0, top, wall, beam, rng, rng.random() < 0.6, not portal, 1.0)
        roof = (w * 0.65, d * 0.6, top)
    B.box((w + 0.2, d + 0.2, ground + 1.6), (w / 2, d / 2, (ground + 1.6) / 2 - 0.4), trim)  # painted base band
    if portal:
        pw = min(w - 2, rng.uniform(10, 16))
        pc = min(max(du, pw / 2 + 1), w - pw / 2 - 1)
        pz = ground + 8.4
        B.box((pw + 1.0, 4.0, ground + 0.5), (pc, -1.8, (ground - 0.5) / 2), "stone")  # porch floor
        n = 3 if pw < 13 else 4
        for i in range(n):
            pu = pc - pw / 2 + 0.5 + (pw - 1) * i / (n - 1)
            B.box((0.7, 0.7, pz - ground), (pu, -3.0, (ground + pz) / 2), beam)
            B.box((1.9, 0.9, 0.5), (pu, -3.0, pz - 0.25), beam)  # corbel
        B.box((pw + 0.6, 3.6, 0.8), (pc, -1.6, pz + 0.4), wall)
        k = pc - pw / 2 + 0.8
        while k < pc + pw / 2 - 0.5:
            B.box((0.6, 0.8, 0.6), (k, -3.65, pz + 0.4), beam)  # beam ends
            k += 2.2
        n = max(2, int((d - 2) / 2.8))  # vigas move to the sides when the porch takes the front
        for fc in ("l", "r"):
            for i in range(n):
                fbox(B, w, d, fc, 1 + (d - 2) * (i + 0.5) / n, 0.7, (round(top / 2 + 0.5) if two else top) - 1.6,
                     0.8, 1.8, 0.8, beam)
    elif door_on:
        B.box((6.6, 1.0, 0.9), (du, -0.3, ground + 8.3), beam)  # lintel beam
    if door_on:
        door(B, du, ground, trim, rng.choice(["wood", "darkbrown", trim]))
        B.box((5.4, 1.4, ground + 0.4), (du, -0.7, (ground - 0.4) / 2), "stone")  # step
        if rng.random() < 0.6:  # chilli strings by the door
            for s in (-1, 1):
                B.box((0.6, 0.5, 2.2), (du + s * 3.2, -0.6, ground + 5.8), "red")
    shut = rng.choice([None, trim])
    for a, b in ((0.9, du - 3.2), (du + 3.2, w - 0.9)):
        if b - a >= 3.6:
            window(B, w, d, "f", (a + b) / 2, ground + 4.4, min(b - a - 2.4, 3.0), 3.4, trim, 0, shut)
    for fc, length in (("l", d), ("r", d), ("b", w)):
        n = max(1, int((length - 2) // 9))
        for i in range(n):
            window(B, w, d, fc, 1 + (length - 2) * (i + 0.5) / n, ground + 4.4, 2.2, 3.0, trim, 0, shut)
    cu, cv, cz = roof
    if rng.random() < 0.06 and min(w, d) >= 9:
        water_tower(B, cu, cv, cz, 4.5, min(w * 0.2, d * 0.26, 2.8), rng)
    elif rng.random() < 0.6:  # round chimney
        B.cyl(0.9, 3.0, (cu, cv, cz + 1.5), wall, segments=8)
        B.cyl(1.1, 0.5, (cu, cv, cz + 3.0), beam, segments=8)


def building(B, b, w, d, top, ground, rng, door):
    if rng.random() < 0.55:
        false_front(B, w, d, top, ground, rng, door)
    else:
        adobe(B, w, d, top, ground, rng, door)
