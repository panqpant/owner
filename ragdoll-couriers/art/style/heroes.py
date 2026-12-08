"""Style-bible hero models (Master Plan step 3): the quality bar every later model is held to.

  moped()       tier 1, the beat-up moped you start on: wear and comedy (rust, tape, a drooping mirror,
                a mismatched fender, a torn seat, a box held on with bungee cords, smoke)
  helicopter()  tier 6, the cargo helicopter: oversized rotor, hazard stripes, the parcel on a rope

Same kit and palette as the game's vehicles (lib.Mesh, one atlas), so these renders show what Roblox can show.
Not exported to the game yet: steps 5-6 rebuild them with physics specs. Rendered by style/render.py.
"""

import math

from lib import Mesh

GROUND = -1.8  # the game's vehicle frame: ground under the wheels


def _wheel(name, r, w, y, hub, cap, lugs="charcoal"):
    m = Mesh(name).tire(r, w, (0, 0, 0), "rubber", hub)
    for sx in (-1, 1):
        m.cyl(r * 0.24, 0.06, (sx * w * 0.5, 0, 0), cap, rot=(0, 90, 0), segments=16, bevel=0.02)
        for k in range(5):
            a = k * math.tau / 5
            m.cyl(0.05, 0.05, (sx * w * 0.5, math.cos(a) * r * 0.36, math.sin(a) * r * 0.36), lugs, rot=(0, 90, 0), segments=8, bevel=0)
    return m.done((0, y, GROUND + r))


def _patch(m: Mesh, loc, size, colour="rust", rot=(0, 0, 0)):
    """A flat worn patch sitting proud of a panel (rust, scuffs): thin so it reads as paint, not a part."""
    m.sphere(1, loc, colour, scale=size, rot=rot, segments=14, rings=8)


def _tape(m: Mesh, centre, length, rot, width=0.16):
    m.box((width, length, 0.03), centre, "tape", rot=rot, bevel=0)


def moped(game=False):
    """game=True: the in-game build (art/assets/vehicles.py): an open crate the size of the Scooter's courier box
    (the moped carries what the Scooter carries) instead of the closed box, and no smoke mesh (a ParticleEmitter)."""
    paint, body, smoke = Mesh("Paint"), Mesh("Body"), Mesh("Smoke")
    lights = Mesh("Lights")
    if game:  # the tuning garage's headlight colour (art/assets/vehicles.py _zones)
        body.route = {"headlight": lights}
    colour = "coral"  # faded: the factory red long gone
    fy, ry, r = 2.15, -2.05, 0.78

    # frame: floorboard, a dented leg shield (knocked crooked), fat rear cowl
    paint.box((1.2, 1.7, 0.28), (0, 0.55, -0.98), colour, bevel=0.12, segments=3)
    paint.box((1.45, 0.3, 1.85), (0.03, 1.72, -0.05), colour, rot=(-16, 0, 4), bevel=0.15, segments=3)
    body.box((1.15, 0.06, 1.5), (0.03, 1.54, -0.03), "cream", rot=(-16, 0, 4), bevel=0.03)
    paint.sphere(1, (0, -0.85, -0.38), colour, scale=(0.76, 1.45, 0.56), segments=28, rings=16)
    # rust coming through the paint, and a big X of tape over a crack in the shield
    for loc, size in (((0.74, -0.7, -0.42), (0.05, 0.42, 0.24)), ((-0.74, -1.25, -0.3), (0.05, 0.3, 0.2)),
                      ((0.7, -1.6, -0.55), (0.05, 0.22, 0.14))):
        _patch(body, loc, size)
    _patch(body, (0.45, 1.9, 0.3), (0.28, 0.05, 0.22), rot=(-16, 0, 4))
    _tape(body, (-0.25, 1.9, -0.25), 1.1, (90 - 16, 40, 0))
    _tape(body, (-0.25, 1.91, -0.25), 1.1, (90 - 16, -40, 0))
    # a grey primer panel on the side (a repair nobody painted)
    _patch(body, (-0.75, -0.55, -0.4), (0.05, 0.55, 0.3), "grey")

    # front: a mismatched teal fender off another bike, the fork, a taped-up headlight
    body.box((0.5, 1.05, 0.16), (0, fy + 0.05, GROUND + r * 2 + 0.12), "teal", rot=(-8, 0, 0), bevel=0.07)
    for sx in (-1, 1):
        body.tube((sx * 0.2, fy, GROUND + r), (sx * 0.17, 1.88, 0.95), 0.07, "steel")
    body.cyl(0.36, 0.3, (0, 1.98, 0.92), "chrome", rot=(-90, 0, 0), segments=24, bevel=0.06)
    body.cyl(0.29, 0.08, (0, 2.13, 0.92), "headlight", rot=(-90, 0, 0), segments=24, bevel=0.02)
    _tape(body, (0, 2.18, 0.92), 0.62, (90, 35, 0), width=0.1)
    _tape(body, (0, 2.185, 0.92), 0.62, (90, -35, 0), width=0.1)

    # handlebar; the left mirror droops on a bent stalk, the right one is a snapped-off stub
    body.tube((-0.85, 1.84, 1.12), (0.85, 1.84, 1.12), 0.07, "chrome")
    for sx in (-1, 1):
        body.cyl(0.11, 0.42, (sx * 0.98, 1.84, 1.12), "rubber", rot=(0, 90, 0), segments=12, bevel=0.04)
    body.sweep([(-0.62, 1.84, 1.15), (-0.72, 1.86, 1.5), (-0.95, 1.92, 1.72), (-1.22, 1.98, 1.66)], 0.035, "steel")
    body.cyl(0.24, 0.07, (-1.3, 1.98, 1.52), "chrome", rot=(70, 0, 25), segments=18, bevel=0.02)
    body.cyl(0.2, 0.08, (-1.29, 2.0, 1.52), "tint", rot=(70, 0, 25), segments=18, bevel=0.01)
    body.tube((0.62, 1.84, 1.15), (0.66, 1.84, 1.36), 0.04, "steel")
    # ...its mirror dangles off the snapped stalk on a cable, the break wrapped in tape: clearly broken, not missing
    body.box((0.13, 0.13, 0.12), (0.66, 1.84, 1.33), "tape", bevel=0.02)
    body.sweep([(0.66, 1.84, 1.37), (0.8, 1.86, 1.3), (0.88, 1.88, 1.05)], 0.02, "black")
    body.cyl(0.2, 0.07, (0.9, 1.88, 0.85), "chrome", rot=(0, 90, 0), segments=18, bevel=0.02)
    body.cyl(0.16, 0.08, (0.91, 1.88, 0.85), "tint", rot=(0, 90, 0), segments=18, bevel=0.01)

    # seat with a split showing the foam (and more tape over it)
    body.box((0.92, 1.35, 0.3), (0, -0.55, 0.26), "black", bevel=0.13, segments=3)
    body.box((0.34, 0.42, 0.14), (0.16, -0.32, 0.4), "cream", rot=(0, 0, 18), bevel=0.06)
    _tape(body, (-0.12, -0.9, 0.42), 0.7, (0, 0, 80), width=0.13)

    # engine, a rusty exhaust with a fat muffler, smoke puffs (the in-game puffs are a ParticleEmitter)
    body.box((0.62, 0.9, 0.5), (0.14, -0.55, -1.02), "charcoal", bevel=0.1)
    for k in range(4):
        body.box((0.66, 0.05, 0.36), (0.14, -0.25 - k * 0.2, -1.0), "grey", bevel=0)
    body.tube((0.42, -0.2, -1.12), (0.52, -1.3, -1.02), 0.1, "steel")
    body.cyl(0.21, 1.0, (0.55, -1.75, -0.95), "rust", rot=(90, 0, 0), segments=18, bevel=0.06)
    body.cyl(0.11, 0.2, (0.55, -2.3, -0.95), "charcoal", rot=(90, 0, 0), segments=12, bevel=0.03)
    if game:
        _crate(body)
        return [paint.done(), body.done(), lights.done(),
                _wheel("FrontWheel", r, 0.48, fy, "chrome", "white"),
                _wheel("RearWheel", r, 0.48, ry, "rust", "grey")]
    # smoke: lumpy dark puffs, each a cluster (single spheres read as balloons)
    for k, (dy, dz, s) in enumerate(((-2.6, -0.85, 0.16), (-3.0, -0.7, 0.22), (-3.45, -0.45, 0.28))):
        for j, (ox, oy, oz) in enumerate(((0, 0, 0), (0.12, -0.1, 0.12), (-0.1, 0.08, 0.08))):
            smoke.rock(s * (1 - j * 0.2), (0.6 + ox, dy + oy, dz + oz), "charcoal" if k == 0 else "grey", seed=k * 3 + j, lumpiness=0.18, subdivisions=1)

    # the rack and the cargo: a cardboard box tied on with red bungee cords, an L-plate on the back
    for sx in (-1, 1):
        body.tube((sx * 0.55, -1.0, 0.36), (sx * 0.55, -2.25, 0.36), 0.06, "steel")
        body.tube((sx * 0.55, -1.25, 0.36), (sx * 0.4, -1.1, -0.3), 0.05, "steel")
    body.tube((-0.55, -2.25, 0.36), (0.55, -2.25, 0.36), 0.06, "steel")
    bx, by, bz, bw, bd, bh = 0.05, -1.68, 1.02, 1.55, 1.38, 1.15
    body.box((bw, bd, bh), (bx, by, bz), "cardboard", rot=(0, 0, 6), bevel=0.05)
    _tape(body, (bx, by, bz + bh / 2 + 0.01), bd + 0.05, (0, 0, 6), width=0.22)
    _patch(body, (bx + 0.55, by + 0.3, bz + bh / 2 + 0.02), (0.22, 0.18, 0.02), "brown")  # a boot print
    for k, oy in enumerate((-0.35, 0.35)):
        y = by + oy
        body.sweep([(-0.6, y, 0.4), (-0.84, y, bz + 0.1), (-0.66, y + 0.02, bz + bh / 2 + 0.06),
                    (0.66, y + 0.02 * k, bz + bh / 2 + 0.06), (0.88, y, bz + 0.1), (0.6, y, 0.4)], 0.05, "red")
    body.box((0.5, 0.04, 0.5), (bx - 0.25, by - bd / 2 - 0.03, bz - 0.05), "white", rot=(0, 0, 6), bevel=0)
    body.box((0.08, 0.05, 0.36), (bx - 0.34, by - bd / 2 - 0.06, bz - 0.03), "red", rot=(0, 0, 6), bevel=0)
    body.box((0.26, 0.05, 0.08), (bx - 0.24, by - bd / 2 - 0.06, bz - 0.17), "red", rot=(0, 0, 6), bevel=0)

    parts = [paint.done(), body.done(), smoke.done(),
             _wheel("FrontWheel", r, 0.48, fy, "chrome", "white"),
             _wheel("RearWheel", r, 0.48, ry, "rust", "grey")]
    return parts


CRATE = (0.0, -2.35, 1.33, 2.6, 2.4, 1.8)  # centre x, y, z and outer w, d, h: the Scooter's box size, clear of the rider's back


def _crate(m: Mesh, wall=0.18):
    """The game moped's cargo: a battered open cardboard box on a long rack, flaps sagging open, taped corners,
    held down with red bungee cords up its sides and an L-plate on the back."""
    x, y, z, w, d, h = CRATE
    top, bottom = z + h / 2, z - h / 2
    for sx in (-1, 1):  # the rack, long enough for the big box
        m.tube((sx * 0.55, -0.85, 0.36), (sx * 0.55, -3.45, 0.36), 0.06, "steel")
        m.tube((sx * 0.55, -1.25, 0.36), (sx * 0.4, -1.1, -0.3), 0.05, "steel")
    m.tube((-0.55, -3.45, 0.36), (0.55, -3.45, 0.36), 0.06, "steel")
    m.box((w - 0.04, d - 0.04, wall), (x, y, bottom + wall / 2), "cardboard", bevel=0.05)  # inset: flush faces z-fight
    for sx in (-1, 1):
        m.box((wall, d, h), (x + sx * (w / 2 - wall / 2), y, z), "cardboard", bevel=0.05)
    for sy in (-1, 1):
        m.box((w - 2 * wall, wall, h), (x, y + sy * (d / 2 - wall / 2), z), "cardboard", bevel=0.05)
    # the side flaps hang open, one torn short; the back flap is gone
    m.box((0.06, d * 0.86, 0.75), (x - w / 2 - 0.2, y, top + 0.22), "cardboard", rot=(0, 32, 0), bevel=0.02)
    m.box((0.06, d * 0.5, 0.55), (x + w / 2 + 0.16, y + 0.4, top + 0.15), "cardboard", rot=(0, -38, 0), bevel=0.02)
    # tape down every vertical corner and over the front rim, a scuff, a boot print
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.box((0.24, 0.24, h + 0.04), (x + sx * (w / 2 - 0.08), y + sy * (d / 2 - 0.08), z), "tape", bevel=0.02)
    m.box((w * 0.6, 0.04, 0.5), (x, y + d / 2 + 0.02, top - 0.2), "tape", bevel=0)
    m.box((0.04, 0.5, 0.36), (x + w / 2 + 0.02, y - 0.5, z - 0.3), "brown", bevel=0)
    # bungee cords up the sides from the rack, hooked over the rim
    for sx in (-1, 1):
        for oy in (-0.55, 0.55):
            ex = x + sx * (w / 2 + 0.05)
            m.sweep([(sx * 0.55, y + oy, 0.42), (ex, y + oy, bottom + 0.1), (ex, y + oy, top + 0.06),
                     (ex - sx * 0.3, y + oy, top + 0.1)], 0.05, "red")
    # an L-plate on the back
    back = y - d / 2 - 0.03
    m.box((0.6, 0.04, 0.6), (x, back, z - 0.1), "white", bevel=0)
    m.box((0.1, 0.05, 0.42), (x - 0.1, back - 0.02, z - 0.08), "red", bevel=0)
    m.box((0.3, 0.05, 0.1), (x, back - 0.02, z - 0.24), "red", bevel=0)


def _loft(m: Mesh, sections, colour, n=2.6, seg=32, a0=0.0, a1=360.0, out=1.0, steps=4, ymin=None):
    """A smooth pod through cross-sections (y, half width, z bottom, z top): each one a superellipse (n > 2 is
    squarer), joined with Catmull-Rom so the outline flows. a0..a1 (degrees, 0 = +x, 90 = top) limits it to a band
    of the surface (the glass), and `out` pushes it out from each section's centre so it sits on the body. ymin keeps
    only the rows from there forward: a skin over part of a body, on exactly the body's curve."""
    import bmesh
    from mathutils import Matrix

    def cr(p0, p1, p2, p3, t):
        return 0.5 * (2 * p1 + (p2 - p0) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t * t + (3 * p1 - p0 - 3 * p2 + p3) * t ** 3)

    secs = [sections[0]] + list(sections) + [sections[-1]]
    rows = []
    for k in range(1, len(secs) - 2):
        for st in range(steps):
            t = st / steps
            rows.append([cr(secs[k - 1][i], secs[k][i], secs[k + 1][i], secs[k + 2][i], t) for i in range(4)])
    rows.append(list(sections[-1]))
    if ymin is not None:
        rows = [r for r in rows if r[0] >= ymin]
    full = a1 - a0 >= 360
    count = seg if full else seg + 1
    tmp = bmesh.new()
    rings = []
    for y, hw, zb, zt in rows:
        zc, hh = (zb + zt) / 2, max((zt - zb) / 2, 0.01)
        ring = []
        for j in range(count):
            a = math.radians(a0 + (a1 - a0) * j / seg)
            c, s = math.cos(a), math.sin(a)
            x = math.copysign(abs(c) ** (2 / n), c) * max(hw, 0.01) * out
            z = zc + math.copysign(abs(s) ** (2 / n), s) * hh * out
            ring.append(tmp.verts.new((x, y, z)))
        rings.append(ring)
    for r0, r1 in zip(rings, rings[1:]):
        for j in range(count if full else count - 1):
            j2 = (j + 1) % count
            tmp.faces.new((r0[j], r0[j2], r1[j2], r1[j]))
    if full:  # close both ends
        for ring in (rings[0], rings[-1]):
            tmp.faces.new(ring)
    bmesh.ops.recalc_face_normals(tmp, faces=tmp.faces)
    return m._merge(tmp, colour, Matrix.Identity(4), 0, 1)


def helicopter(game=False):
    """Tier 6 cargo helicopter, hovering, a crate on a spreader bar below. v3 is built from a real utility
    helicopter photo (the owner rejected v1's egg and v2's boxy nose): a teardrop pod taller than wide, a nose
    sloping down to a low chin, a big wrap-round windscreen with a centre post, the slim tail boom leaving high,
    fins above and below the tail, three long blades, skids on curved cross-tubes. Toy-chunky, not a replica.
    game=True (assets.vehicles.cargoheli): the tail rotor is its own part and there is no hanging cargo."""
    from assets.vehicles import _badge

    paint, body, rotor, cargo = Mesh("Paint"), Mesh("Body"), Mesh("Rotor"), Mesh("Cargo")
    tail = Mesh("TailRotor") if game else rotor
    Y = "yellow"
    pod = [  # (y, half width, z bottom, z top), nose to tail
        (6.3, 0.35, -1.0, -0.55), (5.9, 1.25, -1.55, 0.35), (5.1, 1.95, -1.85, 1.45), (4.0, 2.25, -1.95, 2.2), (3.2, 2.3, -1.95, 2.42),
        (2.5, 2.35, -1.95, 2.55), (0.5, 2.35, -1.95, 2.65), (-1.5, 2.25, -1.85, 2.65), (-3.0, 1.8, -1.2, 2.55),
        (-4.2, 1.1, 0.15, 2.35), (-5.0, 0.7, 0.95, 2.2),
    ]
    _loft(paint, pod, Y)
    # the windscreen: the same surface, a band over the top and front of the nose, just proud of the paint
    glass = [sec for sec in pod if sec[0] >= 3.2]
    _loft(body, glass, "tint", a0=-20, a1=200, out=1.012)
    # its frame: a centre post over the nose and a sill round the bottom edge (both follow the glass)
    def on_pod(y, a, out=1.03):
        for (y0, w0, b0, t0), (y1, w1, b1, t1) in zip(glass, glass[1:]):
            if y1 <= y <= y0:
                f = (y0 - y) / (y0 - y1)
                hw, zb, zt = w0 + (w1 - w0) * f, b0 + (b1 - b0) * f, t0 + (t1 - t0) * f
                c, s = math.cos(math.radians(a)), math.sin(math.radians(a))
                return (math.copysign(abs(c) ** (2 / 2.6), c) * hw * out,
                        y, (zb + zt) / 2 + math.copysign(abs(s) ** (2 / 2.6), s) * (zt - zb) / 2 * out)
        raise ValueError(y)
    body.sweep([on_pod(y, 90) for y in (6.0, 5.6, 5.1, 4.6, 4.0, 3.4)], 0.09, "charcoal")
    for a in (-20, 200):
        body.sweep([on_pod(y, a) for y in (5.95, 5.6, 5.1, 4.6, 4.0, 3.4)], 0.1, "charcoal")
    # chin windows: two small glass ovals low on the nose
    for sx in (-1, 1):
        body.sphere(1, (sx * 0.8, 5.55, -1.0), "tint", scale=(0.45, 0.4, 0.32), segments=16, rings=10)
    # sides: big door windows, the door with the courier badge, a step
    for sx in (-1, 1):
        x = sx * 2.36
        body.box((0.12, 1.8, 1.5), (x, 2.4, 1.0), "charcoal", bevel=0.25, segments=2)
        body.box((0.14, 1.55, 1.25), (sx * 2.38, 2.4, 1.0), "tint", bevel=0.2, segments=2)
        body.box((0.12, 2.2, 3.0), (x, -0.2, 0.45), "charcoal", bevel=0.12)
        body.box((0.14, 1.7, 1.2), (sx * 2.38, -0.2, 1.15), "tint", bevel=0.18, segments=2)
        _badge(body, (sx * 2.4, -0.2, -0.55), "+x" if sx > 0 else "-x", r=0.6)
        body.box((0.5, 1.2, 0.12), (sx * 2.45, 0.8, -1.75), "steel", bevel=0.04)
    # engine cowling flowing back from the roof, intakes, an exhaust, an orange beacon
    paint.box((2.6, 4.6, 1.2), (0, -1.6, 2.95), Y, bevel=0.55, segments=3)
    for sx in (-1, 1):
        body.box((0.08, 1.0, 0.55), (sx * 1.3, -0.4, 3.0), "black", bevel=0.2, segments=2)
    body.cyl(0.32, 1.0, (0.6, -4.1, 3.0), "steel", rot=(-75, 0, 20), segments=14, bevel=0.05)
    body.sphere(0.24, (0, 1.5, 2.75), "neonorange", segments=12, rings=8)
    # tail: slim boom leaving high, stabiliser with end fins, fin above and below, side tail rotor
    paint.cyl(0.62, 8.5, (0, -9.0, 1.65), Y, rot=(90, 0, 0), r2=0.36, segments=20, bevel=0.15)
    for k in range(3):
        body.cyl(0.55 - k * 0.05, 0.4, (0, -7.0 - k * 1.2, 1.65), "black", rot=(90, 0, 0), segments=20, bevel=0.03)
    paint.box((3.2, 0.9, 0.16), (0, -11.2, 1.6), Y, bevel=0.07)
    for sx in (-1, 1):
        paint.box((0.12, 0.8, 1.0), (sx * 1.6, -11.25, 1.75), Y, rot=(-20, 0, 0), bevel=0.05)
    paint.box((0.22, 1.5, 2.6), (0, -13.0, 2.6), Y, rot=(-30, 0, 0), bevel=0.1)
    paint.box((0.22, 1.0, 1.2), (0, -12.9, 0.9), Y, rot=(30, 0, 0), bevel=0.08)
    body.cyl(0.14, 0.5, (-0.35, -13.1, 1.65), "steel", rot=(0, 90, 0), segments=10, bevel=0.03)
    for k in range(2):
        tail.box((0.07, 0.3, 2.2), (-0.6, -13.1, 1.65), "charcoal", rot=(k * 90 + 20, 0, 0), bevel=0.03)
    # main rotor: a mast, a hub, three long blades as wide as the aircraft is long (tips red)
    rotor.cyl(0.25, 0.8, (0, -0.8, 3.85), "steel", segments=14, bevel=0.04)
    rotor.cyl(0.6, 0.35, (0, -0.8, 4.3), "charcoal", segments=18, bevel=0.1)
    for k in range(3):
        a = math.radians(25 + k * 120)
        c, s = math.cos(a), math.sin(a)
        deg = math.degrees(a)
        rotor.box((9.6, 0.8, 0.14), (c * 5.2, -0.8 + s * 5.2, 4.35), "lightgrey", rot=(0, 0, deg), bevel=0.05)
        rotor.box((0.9, 0.82, 0.16), (c * 9.6, -0.8 + s * 9.6, 4.35), "red", rot=(0, 0, deg), bevel=0.05)
    # skids on two curved cross-tubes, toes turned up
    for sx in (-1, 1):
        x = sx * 2.1
        body.sweep([(x, -2.8, -3.05), (x, 3.2, -3.05), (x, 3.75, -2.75), (x, 3.95, -2.4)], 0.13, "steel")
        for y in (-1.6, 2.0):
            body.sweep([(x, y, -3.05), (sx * 1.95, y, -2.4), (sx * 1.5, y, -1.95), (sx * 0.9, y, -1.8)], 0.11, "steel")
    # winch hook, rope, a spreader bar and four straps down to the crate
    body.box((0.8, 0.8, 0.45), (0, -0.6, -2.1), "charcoal", bevel=0.12)
    if game:
        return [paint.done(), body.done(), rotor.done(), tail.done()]
    drop = 6.0
    bar = -2.35 - drop
    body.tube((0, -0.6, -2.35), (0, -0.6, bar), 0.07, "tan", segments=8)
    body.box((3.6, 0.3, 0.3), (0, -0.6, bar), Y, bevel=0.1)
    for sx in (-1, 1):
        body.box((0.4, 0.32, 0.32), (sx * 1.7, -0.6, bar), "black", bevel=0.08)
    top = bar - 2.2
    cz = top - 1.3
    cargo.box((3.2, 3.2, 2.6), (0, -0.6, cz), "cardboard", bevel=0.08)
    cargo.box((3.26, 0.45, 2.66), (0, -0.6, cz), "tape", bevel=0.02)
    cargo.box((0.45, 3.26, 2.66), (0, -0.6, cz), "red", bevel=0.02)  # FRAGILE tape
    _badge(cargo, (0, -2.2, cz), "-y", r=0.62)
    for sx in (-1, 1):
        for sy in (-1, 1):
            cargo.tube((sx * 1.7, -0.6, bar - 0.15), (sx * 1.55, -0.6 + sy * 1.55, top), 0.06, "red")
    return [paint.done(), body.done(), rotor.done(), cargo.done()]