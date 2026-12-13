"""Business park: low/mid-rise corporate campus blocks. Stacked tiers (slab, stepped terraces, L, cantilever),
ribbon glazing, coloured fins or solid panels with wrap-round window strips, a glass atrium entrance under a big
canopy, roof terraces with planters, solar rows and blank sign boards. Bright tech-company colours."""

ACCENTS = ["lime", "teal", "orange", "skyblue", "yellow", "coral", "magenta", "purple", "blue", "green", "pink", "red"]
FRAMES = ["white", "white", "white", "lightgrey", "charcoal", "concrete"]
GLASS = ["tintdark", "tintdark", "tint", "teal", "navy", "skyblue"]
PANELS = ["white", "cream", "lightgrey", "charcoal"]


def _tier(B, u0, u1, v0, v1, z0, z1, g, style, c):
    """One block of the stack on [u0, u1] x [v0, v1] from z0 to z1. Floor lines sit at g + 10k."""
    W, D = u1 - u0, v1 - v0
    cu, cv, cz, h = (u0 + u1) / 2, (v0 + v1) / 2, (z0 + z1) / 2, z1 - z0
    floors = [g + 10 * k for k in range(0, 40) if z0 - 8 < g + 10 * k < z1 - 2]
    if style == "panels":  # solid wall, wrap-round glass ribbon per floor with a coloured sill line
        B.box((W, D, h), (cu, cv, cz), c["panel"])
        for f in floors:
            if f + 3 > z0 + 0.5 and f + 7.2 < z1 - 0.6:
                B.box((W + 0.3, D + 0.3, 4.2), (cu, cv, f + 5.1), c["glass"])
                B.box((W + 0.6, D + 0.6, 0.5), (cu, cv, f + 2.8), c["accent"])
        return
    B.box((W - 1.6, D - 1.6, h), (cu, cv, cz), c["glass"])
    for pu in (u0 + 0.8, u1 - 0.8):  # corner posts
        for pv in (v0 + 0.8, v1 - 0.8):
            B.box((1.4, 1.4, h), (pu, pv, cz), c["frame"])
    if style == "ribbon":  # spandrel band at every floor line, glass ribbons between
        for f in floors:
            if f > z0 + 1.6 and f < z1 - 2:
                B.box((W + 0.4, D + 0.4, 4.0), (cu, cv, f), c["band"])
        return
    # fins: thin floor slabs, coloured vertical fins on front and back, plain ones on the sides
    for f in floors:
        if f > z0 + 1 and f < z1 - 1.5:
            B.box((W - 0.6, D - 0.6, 0.8), (cu, cv, f), c["frame"])
    n = max(2, round((W - 3) / 3.6))
    for i in range(n + 1):
        u = u0 + 2.2 + (W - 4.4) * i / n
        col = c["fins"][i % len(c["fins"])]
        B.box((1.2, 2.4, h), (u, v0 + 0.9, cz), col)
        B.box((1.2, 2.4, h), (u, v1 - 0.9, cz), col)
    m = max(1, round((D - 6) / 5))
    for i in range(m + 1):
        v = v0 + 3 + (D - 6) * i / m
        for u in (u0 + 0.7, u1 - 0.7):
            B.box((1.8, 1.2, h), (u, v, cz), c["fins"][i % len(c["fins"])])


def _cap(B, u0, u1, v0, v1, z1, colour):
    """Thick roof slab over a tier; returns the roof surface height."""
    B.box((u1 - u0 + 0.9, v1 - v0 + 0.9, 1.4), ((u0 + u1) / 2, (v0 + v1) / 2, z1 + 0.4), colour)
    return z1 + 1.1


def _terrace(B, u0, u1, v0, v1, z, rng, c, rail="-v"):
    """Roof terrace on [u0, u1] x [v0, v1] at roof height z: deck, glass rail on the open edge, planters."""
    W, D = u1 - u0, v1 - v0
    if W < 5 or D < 4:
        return
    B.box((W - 0.6, D - 0.6, 0.3), ((u0 + u1) / 2, (v0 + v1) / 2, z + 0.05), "wood")
    if rail == "-v":
        B.box((W - 0.8, 0.3, 1.4), ((u0 + u1) / 2, v0 + 0.5, z + 0.9), "glass")
    else:  # an open side along u
        uu = u0 + 0.5 if rail == "-u" else u1 - 0.5
        B.box((0.3, D - 0.8, 1.4), (uu, (v0 + v1) / 2, z + 0.9), "glass")
    n = max(1, int((W - 2) // 7))
    pv = v1 - 1.8 if D > 6 else (v0 + v1) / 2 + 0.6
    for i in range(n):
        pu = u0 + 1 + (W - 2) * (i + 0.5) / n
        B.box((4.2, 2.2, 1.3), (pu, pv, z + 0.8), rng.choice(["wood", "concrete", "charcoal"]))
        B.box((3.8, 1.8, 0.3), (pu, pv, z + 1.45), "grass")
        if i % 2 == 0:
            B.cyl(0.25, 2.4, (pu, pv, z + 2.6), "darkbrown", segments=5)
            B.cyl(1.6, 3.2, (pu, pv, z + 5.0), rng.choice(["green", "darkgreen", "lime"]), r2=0.2, segments=7)
        else:
            B.cyl(1.4, 1.6, (pu - 0.6, pv, z + 2.3), rng.choice(["green", "darkgreen"]), r2=0.6, segments=6)
    if W > 14 and D > 7 and rng.random() < 0.6:  # a pergola over part of it
        pu, pw = u0 + W * 0.3, min(8.0, W * 0.35)
        for du in (-pw / 2 + 0.3, pw / 2 - 0.3):
            B.box((0.5, 0.5, 4), (pu + du, v0 + 2.5, z + 2.1), c["frame"])
        B.box((pw, 4.0, 0.5), (pu, v0 + 3.5, z + 4.3), c["accent"])


def _roof(B, u0, u1, v0, v1, z, rng, c):
    """Top roof: solar rows or a terrace, plant boxes, a lift hut and sometimes a blank sign board."""
    W, D = u1 - u0, v1 - v0
    cu = (u0 + u1) / 2
    if rng.random() < 0.55 and W >= 12 and D >= 10:
        rows = min(6, int((D - 6) // 4.5))
        pw = W * 0.62
        for r in range(rows):
            v = v0 + 4.5 + r * 4.5
            B.box((pw, 0.5, 0.5), (cu - W * 0.12, v, z + 0.2), "steel")
            B.wedge((pw - 0.4, 3.4, 1.4), (cu - W * 0.12, v, z + 1.1), "navy", down="-v")
    else:
        _terrace(B, u0 + 1, u1 - 1, v0 + 1, v0 + max(5.0, D * 0.55), z, rng, c)
    hx = u1 - 4.5 if W > 14 else cu
    B.box((5, 5, 4.5), (hx, v1 - 4.5, z + 2.1), c["frame"])  # lift hut
    B.box((5.6, 5.6, 0.5), (hx, v1 - 4.5, z + 4.5), c["accent"])
    if W > 18:
        B.box((4, 3, 2.4), (u0 + 4, v1 - 3.5, z + 1.1), "lightgrey")  # plant box with a fan
        B.cyl(1.0, 0.4, (u0 + 4, v1 - 3.5, z + 2.45), "charcoal", segments=8)
    if rng.random() < 0.45 and W > 16:  # blank company sign board on legs at the front edge
        bw = min(W * 0.5, 16.0)
        su = cu + rng.uniform(-W * 0.15, W * 0.15)
        for du in (-bw / 3, bw / 3):
            B.box((0.6, 0.6, 2.4), (su + du, v0 + 2.5, z + 1.1), "steel")
        B.box((bw + 0.8, 0.6, 6.8), (su, v0 + 2.5, z + 5.6), c["accent"])
        B.box((bw, 0.6, 6.0), (su, v0 + 2.0, z + 5.6), c["sign"])


def _entrance(B, au, aw, ah, ground, front_v, w, c, door):
    """Glass atrium proud of the front, a big coloured canopy on posts, a landing and the door."""
    B.box((aw + 6, 4.2, ground + 0.5), (au, -1.9, (ground - 0.5) / 2), "concrete")  # landing, from -0.5 to ground
    lo = ground - 0.2
    depth = front_v + 2.5 + 1.5  # from v=-2.5 to 1.5 stud into the body
    B.box((aw, depth, ah), (au, -2.5 + depth / 2, lo + ah / 2), "glass")
    B.box((aw + 0.6, depth + 0.6, 0.8), (au, -2.5 + depth / 2, lo + ah), c["frame"])
    k = max(2, round(aw / 3.5))
    for i in range(k + 1):
        u = au - aw / 2 + 0.2 + (aw - 0.4) * i / k
        if abs(u - au) > 3.0:
            B.box((0.4, 0.3, ah), (u, -2.6, lo + ah / 2), c["frame"])
    cz = ground + min(9.5, ah - 1)
    cw = min(aw + 9, w + 2)
    B.box((cw, 6.0, 0.9), (au, -1.0, cz), c["frame"])  # canopy, v -4 .. 2
    B.box((cw + 0.4, 0.5, 1.6), (au, -4.1, cz - 0.1), c["accent"])  # fascia
    for du in (-cw / 2 + 1.2, cw / 2 - 1.2):
        B.cyl(0.45, cz - ground, (au + du, -3.2, ground + (cz - ground) / 2), c["frame"], segments=8)
    B.box((min(aw, 12), 0.8, 2.4), (au, -3.3, cz + 1.65), c["sign"])  # blank sign on the canopy
    if door:
        B.box((5.2, 0.3, 7.8), (au, -2.6, ground + 3.9), c["accent2"])  # door frame
        B.box((4.2, 0.3, 7.0), (au, -2.75, ground + 3.55), "tintdark")
        B.box((0.3, 0.2, 2.0), (au + 1.3, -2.95, ground + 3.6), "chrome")  # handle


def building(B, b, w, d, top, ground, rng, door):
    accent = rng.choice(ACCENTS)
    accent2 = rng.choice([a for a in ACCENTS if a != accent])
    frame = rng.choice(FRAMES)
    glass = rng.choice(GLASS)
    style = rng.choice(["ribbon", "ribbon", "fins", "fins", "panels", "panels"])
    c = {
        "accent": accent,
        "accent2": accent2,
        "frame": frame,
        "glass": glass,
        "band": rng.choice([frame, frame, accent]),
        "panel": rng.choice(PANELS + [accent]),
        "fins": rng.choice([[accent], [accent, accent2], [accent, accent, accent2]]),
        "sign": rng.choice(["white", "white", accent2, "cream"]),
    }
    if c["panel"] == glass:
        c["panel"] = "white"
    g = ground
    floors = max(1, round((top - g) / 10))
    z0 = g - 0.3
    if g - 0.1 > -0.4:
        B.box((w + 0.4, d + 0.4, g + 0.4), (w / 2, d / 2, (g - 0.6) / 2), "concrete")  # plinth, -0.5 .. g-0.1

    def at(k):
        return g + 10 * k

    shapes = ["slab"]
    if d >= 18 and floors >= 3:
        shapes += ["stepped", "stepped"]
    if w >= 24 and floors >= 3:
        shapes += ["L", "L"]
    if w >= 20 and floors >= 3:
        shapes += ["cantilever"]
    if floors >= 9:
        shapes = [s for s in shapes if s != "slab"] or shapes
    shape = rng.choice(shapes)

    front_v, au, span = 0.0, w / 2, w
    if shape == "slab":
        _tier(B, 0, w, 0, d, z0, top, g, style, c)
        z = _cap(B, 0, w, 0, d, top, frame)
        _roof(B, 0.5, w - 0.5, 0.5, d - 0.5, z, rng, c)
        low_top = top
    elif shape == "stepped":
        steps = 3 if floors >= 10 and d >= 28 else 2
        tiers, u0, u1, v0 = [], 0.0, w, 0.0
        cut = sorted(rng.sample(range(1, floors), min(steps - 1, floors - 1)))
        tops = [at(k) for k in cut] + [top]
        zb = z0
        for i, zt in enumerate(tops):
            _tier(B, u0, u1, v0, d - (0 if i == 0 else 1.5 * i), zb, zt, g, style, c)
            z = _cap(B, u0, u1, v0, d - (0 if i == 0 else 1.5 * i), zt, frame)
            tiers.append((u0, u1, v0, zt, z))
            if i + 1 < len(tops):
                nv = v0 + max(6.0, (d - v0) * rng.uniform(0.25, 0.4))
                _terrace(B, u0 + 0.6, u1 - 0.6, v0 + 0.2, nv - 0.4, z, rng, c)
                u0, u1, v0, zb = u0 + 1.5, u1 - 1.5, nv, zt + 0.5
        _roof(B, u0 + 0.5, u1 - 0.5, v0 + 0.5, d - 1.5 * (len(tops) - 1) - 0.5, z, rng, c)
        low_top = tops[0]
    elif shape == "L":
        lowk = max(1, min(floors - 1, round(floors * rng.uniform(0.3, 0.5))))
        low = at(lowk)
        _tier(B, 0, w, 0, d, z0, low, g, style, c)
        zl = _cap(B, 0, w, 0, d, low, frame)
        frac = rng.uniform(0.45, 0.6)
        if rng.random() < 0.5:
            u0, u1, ou0, ou1, rail = 1.5, w * frac, w * frac + 0.4, w - 0.6, "+u"
        else:
            u0, u1, ou0, ou1, rail = w * (1 - frac), w - 1.5, 0.6, w * (1 - frac) - 0.4, "-u"
        _tier(B, u0, u1, 1.5, d - 1.5, low + 0.5, top, g, style, c)
        z = _cap(B, u0, u1, 1.5, d - 1.5, top, frame)
        _terrace(B, ou0, ou1, 0.8, d - 0.8, zl, rng, c, rail=rail)
        _roof(B, u0 + 0.5, u1 - 0.5, 2.0, d - 2.0, z, rng, c)
        low_top = low
    else:  # cantilever: a narrower base, the upper floors overhang one side on posts
        lowk = 1 if floors < 6 else 2
        low = at(lowk)
        wl = w * rng.uniform(0.55, 0.68)
        left = rng.random() < 0.5
        bu0, bu1 = (0.0, wl) if left else (w - wl, w)
        front_v = 1.0
        _tier(B, bu0 + (0 if left else 0.3), bu1 - (0.3 if left else 0), 1.0, d - 1.0, z0, low + 0.4, g, style, c)
        _tier(B, 0, w, 0, d, low, top, g, style, c)
        B.box((w + 0.7, d + 0.7, 1.2), (w / 2, d / 2, low + 0.5), c["accent"])  # soffit edge
        z = _cap(B, 0, w, 0, d, top, frame)
        _roof(B, 0.5, w - 0.5, 0.5, d - 0.5, z, rng, c)
        ou = (wl + w) / 2 if left else (w - wl) / 2
        for pu in (ou,):
            for pv in (2.5, d - 2.5):
                B.cyl(0.9, low - g + 0.3, (pu, pv, (g - 0.3 + low) / 2), c["frame"], segments=10)
        au, span = (bu0 + bu1) / 2, wl
        low_top = low
    aw = max(6.0, min(16.0, span - 5))
    ah = min(18.0, low_top - g - 1.5) if low_top - g > 22 else max(8.5, low_top - g - 1.5)
    au = min(max(au, aw / 2 + 0.5), w - aw / 2 - 0.5)
    _entrance(B, au, aw, ah, g, front_v, w, c, door)
    if top - g > 30 and rng.random() < 0.6:  # blank sign panel high on the front of the base block
        sw = min(span * 0.4, 12.0)
        su = au + (span / 2 - sw / 2 - 1.5) * rng.choice((-1, 1))
        if abs(su - au) > aw / 2 + sw / 2:
            B.box((sw, 0.6, 4.0), (su, front_v - 0.7, low_top - 4), c["sign"])
