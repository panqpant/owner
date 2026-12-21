"""Dust Creek Airfield (vault/Plans/Retention Plan.md, build order 3): a 680-stud runway on Dust Creek's empty land
between the quarry road and the south motorway (its west end points at the motorway, so planes come in over the
traffic), a taxiway to an apron off the quarry road, two arched hangars, the cargo terminal, a control tower, fuel
tanks, a windsock, parked planes and a painted drop zone. Not a plan landmark: EXTRA puts it on its own "airfield"
sheet (World_airfield_lm_*). Paving is levelled at TOP: kit.fill banks the ground up under it, kit.carve cuts it back
above. Five doors are Countryside addresses. Local frame: a along the runway (+a west, to the motorway), b across it
(+b north, to the quarry road), h up from the paving. Site was chosen by a scan of the empty-land survey (fall 5 studs
over 720 x 70)."""

import math

from landmarks.mountains import Site
from landmarks.peaks import door, house, lists, sign

C = (4610.0, 4250.0)  # runway centre (Roblox local x, z)
ANG = 150.0  # runway heading, degrees from +x
TOP = 23.5  # paving level: the ground along the runway is 21.5-25.5
HALF = 340  # runway half-length
RW = 40  # runway width
APRON = (-90, 150, 120, 236)  # a0, a1, b0, b1
TAXI_A = 60
DRIVE_A = 100  # the drive to the quarry road


class Frame(Site):
    """Site's local helpers on a fixed frame (Site.__init__ would move the spot clear of roads)."""

    def __init__(self, kit, ctx):
        self.kit = kit
        ux, uz = math.cos(math.radians(ANG)), math.sin(math.radians(ANG))
        self.u, self.v = (ux, uz), (-uz, ux)
        self.x, self.y, self.z = C[0], TOP, C[1]
        self.low = TOP - 3
        self.ctx = ctx

    def g(self, a, b):
        """Ground height under local (a, b), relative to the paving."""
        x, _, z = self.P(a, b, 0)
        return self.ctx.ground(x, z) - TOP

    def earth(self, a0, a1, b0, b1, margin=8):
        """Level a rectangle for a 6-deep slab, as WorldBuilder's gravel() does: terrain is drawn up to ~2 studs proud
        of its cells, so the ground is banked up to just under the edges (margin wider), cleared 5 under the footprint,
        and cut back from just over the top 6 wider each side (a slope's voxels round back up over the edges)."""
        a, b = (a0 + a1) / 2, (b0 + b1) / 2
        su, sv = a1 - a0, b1 - b0
        u0, u1 = self.u
        self.kit.fill.append([round(v, 3) for v in (*self.P(a, b, -10.8), sv + margin, 20, su + margin, u0, 0, u1)])
        self.kit.carve.append([round(v, 3) for v in (*self.P(a, b, 10), sv, 30, su, u0, 0, u1)])
        self.kit.carve.append([round(v, 3) for v in (*self.P(a, b, 16), sv + 12, 30, su + 12, u0, 0, u1)])

    def slab(self, a, b, su, sv, colour):
        self.box(a, b, -3, su, sv, 6, colour)

    def paint(self, a, b, su, sv, colour="white", h=0.05):
        self.box(a, b, h, su, sv, 0.1, colour, collide=False)


def runway(s):
    s.earth(-HALF - 3, HALF + 3, -RW / 2 - 3, RW / 2 + 3)
    s.slab(0, 0, 2 * HALF + 6, RW + 6, "asphalt")  # 3 wider each way than the markings: the lights stand on it
    for sg in (-1, 1):
        s.paint(0, sg * (RW / 2 - 1), 2 * HALF - 4, 0.8)  # edge lines
        end = sg * (HALF - 6)
        for k in range(8):  # threshold bars ("piano keys")
            s.paint(end - sg * 15, -15.75 + k * 4.5, 30, 2.2)
        for o in (-8, 8):  # aiming points
            s.paint(sg * (HALF - 90), o, 30, 4)
        for k in range(9):  # threshold lights across each end: green
            s.cyl(sg * (HALF + 1.5), -RW / 2 + 2 + k * (RW - 4) / 8, 0.0, 0.35, 1.0, "neongreen")
    for a in range(-HALF + 70, HALF - 69, 40):
        s.paint(a, 0, 20, 1)  # centreline dashes
    for a in range(-HALF + 10, HALF - 9, 40):  # edge lights
        for sg in (-1, 1):
            s.cyl(a, sg * (RW / 2 + 1.5), 0.0, 0.35, 1.0, "headlight")
    for k, a in enumerate(range(HALF + 30, HALF + 171, 28)):  # approach lights out toward the motorway
        g = s.g(a, 0)
        top = max(g + 1.5, 1.5 + k * 0.6)
        s.tube((a, 0, g - 0.5), (a, 0, top), 0.25, "steel")
        s.box(a, 0, top, 0.5, 10, 0.4, "steel", collide=False)
        for o in (-4, -2, 0, 2, 4):
            s.cyl(a, o, top + 0.45, 0.3, 0.5, "headlight")


def taxiway_and_apron(s):
    a0, a1, b0, b1 = APRON
    s.earth(TAXI_A - 9, TAXI_A + 9, RW / 2 + 3, b0)
    s.slab(TAXI_A, (RW / 2 + 3 + b0) / 2, 18, b0 - RW / 2 - 3, "asphalt")
    s.paint(TAXI_A, (RW / 2 + b0) / 2 + 1, 0.8, b0 - RW / 2 - 2, "yellow")
    for o in (30, 33):  # hold short line
        s.paint(TAXI_A, o, 16, 0.6, "yellow")
    s.earth(a0, a1, b0, b1)
    s.slab((a0 + a1) / 2, (b0 + b1) / 2, a1 - a0, b1 - b0, "concrete")
    # lead-in lines from the taxiway to the stands
    s.paint(TAXI_A, b0 + 15, 0.8, 30, "yellow")
    s.paint((TAXI_A + 30) / 2 - 15, b0 + 30, TAXI_A + 30 + 30 - 1, 0.8, "yellow")
    for a in (-30, 40):
        s.paint(a, b0 + 22, 6, 0.8, "yellow")  # stand stop bars


def drive(s, ctx):
    """A concrete ramp from the apron's back edge down to the quarry road's edge at DRIVE_A."""
    ux, uz = s.u
    vx, vz = s.v
    best = None  # the quarry road's centre where it crosses a = DRIVE_A (north of the runway)
    for r in ctx.plan["roads"]:
        if r.get("n") != "quarry road":
            continue
        p = r["p"]
        q = [((p[i] - C[0]) * ux + (p[i + 2] - C[1]) * uz, (p[i] - C[0]) * vx + (p[i + 2] - C[1]) * vz, p[i + 1]) for i in range(0, len(p), 3)]
        for (a0, b0_, y0), (a1, b1_, y1) in zip(q, q[1:]):
            if b0_ > 0 and min(a0, a1) <= DRIVE_A <= max(a0, a1) and a0 != a1:
                t = (DRIVE_A - a0) / (a1 - a0)
                best = (b0_ + (b1_ - b0_) * t, y0 + (y1 - y0) * t, r["w"])
    assert best, "the quarry road doesn't pass the apron"
    rb, ry, w = best
    b0, b1 = APRON[3], rb - w / 2  # apron edge to road edge
    h1 = ry - TOP
    ln = math.hypot(b1 - b0, h1)
    fx, fz = vx * (b1 - b0) / ln, vz * (b1 - b0) / ln
    mid = s.P(DRIVE_A, (b0 + b1) / 2, h1 / 2 - 3)
    s.kit.box(mid, (24, 6, ln), (fx, h1 / ln, fz), "concrete")
    s.kit.fill.append([round(v, 3) for v in (*s.P(DRIVE_A, (b0 + b1) / 2, min(0, h1) - 10.8), 32, 20, b1 - b0, vx, 0, vz)])
    s.kit.carve.append([round(v, 3) for v in (*s.P(DRIVE_A, (b0 + b1) / 2, min(0, h1) + 10), 24, 30, b1 - b0, vx, 0, vz)])
    # the entrance board beside the drive's mouth, facing the road
    a, b = DRIVE_A + 22, b1 - 4
    g = s.g(a, b)
    for o in (-7, 7):
        s.tube((a + o, b, g - 0.5), (a + o, b, g + 5), 0.3, "steel")
    sign(s.kit, s.P(a, b, g + 5.5), s.v, 16, 2.4, "DUST CREEK AIRFIELD", board="navy")


def hangar(s, ha, hb, name, colour):
    """A Quonset hangar: walls, a half-cylinder roof along b, a big sliding door facing the runway (-b)."""
    R, D, Hw = 18, 40, 5
    s.box(ha, hb, Hw / 2, 2 * R + 0.2, D, Hw, colour)
    s.log(ha, hb, Hw, R, D - 0.4, "steel", d=(0, 1), seg=24)
    s.coll(ha, hb, Hw + R * 0.35, 2 * R * 0.85, D, R * 0.7)
    f = hb - D / 2
    dh = Hw + 10
    s.box(ha, f - 0.1, dh / 2, 1.5 * R, 0.2, dh, "lightgrey", collide=False)
    for o in (-R * 0.375, 0, R * 0.375):  # the door's panel seams
        s.box(ha + o, f - 0.25, dh / 2, 0.3, 0.1, dh, "grey", collide=False)
    for k in range(9):  # hazard stripe along its foot
        s.box(ha - 0.75 * R + (k + 0.5) * 1.5 * R / 9, f - 0.25, 0.5, 1.5 * R / 9, 0.1, 1.0, "yellow" if k % 2 == 0 else "black", collide=False)
    sign(s.kit, s.P(ha, f - 0.5, dh + 2.6), (-s.v[0], -s.v[1]), 14, 2.2, name, board="navy")
    door(s.kit, s, ha, f - 4, name)
    s.kit.doors[-1].append("Countryside")


def tower(s, ta, tb):
    """The control tower: a round shaft, an eight-sided glass cab with a gallery and a beacon, its office at the foot."""
    s.cyl(ta, tb, 14, 3.5, 28, "concrete", collide=True)
    s.cyl(ta, tb, 28.4, 8.5, 0.8, "concrete")  # cab floor and gallery
    s.coll(ta, tb, 31.5, 15, 15, 7)
    s.cyl(ta, tb, 31.8, 7, 6, "glass", seg=8)
    for k in range(8):
        t = math.radians(22.5 + k * 45)
        s.tube((ta + 7.05 * math.cos(t), tb + 7.05 * math.sin(t), 28.8), (ta + 7.05 * math.cos(t), tb + 7.05 * math.sin(t), 34.8), 0.2, "steel", seg=6)
    for k in range(16):  # gallery rail posts
        t = math.radians(k * 22.5)
        s.tube((ta + 8.2 * math.cos(t), tb + 8.2 * math.sin(t), 28.8), (ta + 8.2 * math.cos(t), tb + 8.2 * math.sin(t), 30.0), 0.1, "steel", seg=4)
    s.cyl(ta, tb, 35.2, 8, 0.8, "navy")
    s.cyl(ta, tb, 36.2, 3, 1.2, "lightgrey")
    s.tube((ta, tb, 36.8), (ta, tb, 44), 0.2, "steel", seg=6)
    s.kit.m.sphere(0.8, loc=_bl(s.P(ta, tb, 44.4)), colour="taillight", segments=10, rings=6)
    house(s, ta, tb + 16, 16, 10, 5, "white", "navy", "Dust Creek Tower")
    s.kit.doors[-1].append("Countryside")


def _bl(p):
    from world_roads import to_blender

    return to_blender(p)


def plane(s, a, b, d, body="white", trim="red"):
    """A parked light plane, nose toward local direction d = (along a, along b)."""
    da, db = d
    ln = math.hypot(da, db)
    da, db = da / ln, db / ln
    pa, pb = -db, da  # across

    def at(f, side=0.0):
        return a + da * f + pa * side, b + db * f + pb * side

    s.log(*at(0), 2.6, 1.6, 15, body, d=(da, db), seg=12)
    s.log(*at(9), 2.6, 1.6, 3, trim, d=(da, db), r2=0.6, seg=12)  # nose
    s.log(*at(-9.5), 2.9, 1.3, 4, body, d=(da, db), r2=0.4, seg=10)  # tail cone
    s.box(*at(0.5), 3.4, 3.5 if abs(da) > abs(db) else 24, 24 if abs(da) > abs(db) else 3.5, 0.4, trim, collide=False)
    s.box(*at(-10), 3.0, 1.6 if abs(da) > abs(db) else 9, 9 if abs(da) > abs(db) else 1.6, 0.3, trim, collide=False)
    s.box(*at(-10.5), 5.0, 2.2 if abs(da) > abs(db) else 0.3, 0.3 if abs(da) > abs(db) else 2.2, 3.8, trim, collide=False)
    s.box(*at(10.6), 2.6, 0.3 if abs(da) > abs(db) else 5, 5 if abs(da) > abs(db) else 0.3, 0.5, "charcoal", collide=False)  # prop
    s.log(*at(4.5), 3.4, 1.15, 4, "tint", d=(da, db), r2=0.9, seg=10)  # cabin glass
    for side in (-2.2, 2.2):
        s.cyl(*at(0.5, side), 0.6, 0.6, 0.5, "rubber")
        s.tube((*at(0.5, side), 0.8), (*at(0.5, side * 0.5), 1.6), 0.15, "steel", seg=4)
    s.cyl(*at(-8.5), 0.4, 0.4, 0.4, "rubber")
    s.coll(*at(0), 2.6, 20 if abs(da) > abs(db) else 3.2, 3.2 if abs(da) > abs(db) else 20, 3)  # the fuselage


def extras(s):
    # fuel farm by the taxiway
    for o in (-6, 6):
        s.log(-70, 140 + o, 3.6, 3, 14, "white", d=(1, 0), seg=16)
        for e in (-5, 5):
            s.box(-70 + e, 140 + o, 1.2, 1, 4, 2.4, "steel", collide=False)
    s.coll(-70, 140, 3.3, 15, 18, 6.6)
    sign(s.kit, s.P(-70, 130.4, 3.6), (-s.v[0], -s.v[1]), 6, 1.4, "FUEL", board="red")
    # windsock south of the runway
    a, b = -150, -48
    g = s.g(a, b)
    s.tube((a, b, g - 0.5), (a, b, 12), 0.25, "steel")
    for k, (c, r0, r1) in enumerate((("orange", 1.2, 1.0), ("white", 1.0, 0.8), ("orange", 0.8, 0.6))):
        s.log(a + 1.2 + k * 2, b + 0.5 + k * 0.5, 11.4 - k * 0.3, r0, 2, c, d=(1, 0.25), r2=r1, seg=10)
    # parked planes on the stands
    plane(s, -30, 150, (0, -1))
    plane(s, 40, 150, (0, -1), body="cream", trim="navy")


def drop_zone(s):
    """A painted target south of the runway on its own levelled pad: an address for airdrops (and anyone else)."""
    a, b = 40, -150
    s.earth(a - 32, a + 32, b - 32, b + 32)
    s.slab(a, b, 64, 64, "sand")
    for k, (r, c) in enumerate(((28, "white"), (22, "red"), (16, "white"), (10, "red"), (4, "white"))):
        s.cyl(a, b, 0.05 + k * 0.05, r, 0.1, c, seg=32)
    x, y, z = s.P(a, b, 0.4)
    s.kit.doors.append([round(x, 2), round(y, 2), round(z, 2), "Dust Creek Drop Zone", "Countryside"])


def airfield(kit, ctx):
    lists(kit)
    if not hasattr(kit, "fill"):
        kit.fill = []
    s = Frame(kit, ctx)
    runway(s)
    taxiway_and_apron(s)
    drive(s, ctx)
    hangar(s, -55, 205, "Hangar 1", "lightgrey")
    hangar(s, -10, 205, "Hangar 2", "lightgrey")
    house(s, 45, 215, 34, 16, 8, "cream", "charcoal", "Dust Creek Air Cargo")
    kit.doors[-1].append("Countryside")
    tower(s, 125, 140)
    extras(s)
    drop_zone(s)


EXTRA = [{"n": "Dust Creek Airfield", "k": "airfield", "s": "airfield", "p": [C[0], TOP, C[1]], "r": 360}]
PIECES = {"Dust Creek Airfield": lambda kit, l, ctx: airfield(kit, ctx)}
