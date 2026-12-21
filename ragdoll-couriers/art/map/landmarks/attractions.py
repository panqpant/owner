"""Set pieces for the remaining areas (vault/Plans/Retention Plan.md, build order 7, and the Snowpeak/Pinecrest fill):
Parcel Park Stadium, the Pier Lane fairground with a turning big wheel, the Dust Creek balloon festival and wind farm,
Snowpeak's Big Air park and chairlift, Frostfall Ice Palace, the Pinecrest scout camp and a hedge maze. EXTRA puts
them on their own "attractions" sheet. Each has a door, an address. Sites came from a scan for flat, empty land within
reach of a road. Local frame: -b faces the nearest road, a runs along it, h is up from the pad."""

import math

import lib
from mathutils import Vector
from landmarks.mountains import Site
from landmarks.peaks import house, lists, sign
from world_roads import to_blender
from world_scenery import drive as follow

GAY = ("red", "yellow", "blue", "white", "orange", "teal", "purple", "pink")


class Place(Site):
    """A frame at a fixed spot facing its nearest road. `pad` = (half a, half b): levelled ground at the pad's height."""

    def __init__(self, kit, ctx, x, z, pad=None, rise=0.6):
        lists(kit)
        for name in ("fill", "drives", "spins"):
            if not hasattr(kit, name):
                setattr(kit, name, [])
        self.kit, self.ctx = kit, ctx
        best = None
        for r in ctx.plan["roads"]:
            if r["k"] in ("motorway", "alley"):
                continue
            p = r["p"]
            for i in range(0, len(p) - 3, 3):
                ax, az, bx, bz = p[i], p[i + 2], p[i + 3], p[i + 5]
                dx, dz = bx - ax, bz - az
                t = max(0, min(1, ((x - ax) * dx + (z - az) * dz) / max(dx * dx + dz * dz, 1e-6)))
                q = (ax + dx * t, p[i + 1] + (p[i + 4] - p[i + 1]) * t, az + dz * t)
                d = math.dist((x, z), (q[0], q[2]))
                if best is None or d < best[0]:
                    best = (d, q, r["w"] / 2, r["n"])
        self.road = best
        d, q = best[0], best[1]
        self.v = ((x - q[0]) / d, (z - q[2]) / d)
        self.u = (self.v[1], -self.v[0])
        self.x, self.z = x, z
        hs = [ctx.ground(x, z)]
        if pad:
            ha, hb = pad
            self.y = 0
            hs = [ctx.ground(*self.P(a * ha / 4, b * hb / 4, 0)[0::2]) for a in range(-4, 5) for b in range(-4, 5)]
        self.y = (min(hs) + max(hs)) / 2 + rise
        self.low = min(hs) - 3
        print(f"  site {x},{z}: ground {min(hs):.0f}-{max(hs):.0f}, {best[3]} {d:.0f} studs away")

    def g(self, a, b):
        x, _, z = self.P(a, b, 0)
        return self.ctx.ground(x, z) - self.y

    def level(self, su, sv, colour, a=0, b=0, margin=8):
        """A 6-deep slab su x sv on ground banked and cut to it (airfield.Frame.earth)."""
        u0, u1 = self.u
        for lst, c, grow, h in ((self.kit.fill, -10.8, margin, 20), (self.kit.carve, 10, 0, 30), (self.kit.carve, 16, 12, 30)):
            lst.append([round(v, 3) for v in (*self.P(a, b, c), sv + grow, h, su + grow, u0, 0, u1)])
        self.box(a, b, -3, su, sv, 6, colour)

    def paint(self, a, b, su, sv, colour, h=0.05):
        self.box(a, b, h, su, sv, 0.1, colour, collide=False)

    def ball(self, a, b, h, r, colour, scale=(1, 1, 1), seg=14, rings=9):
        self.kit.check()
        self.kit.m.sphere(r, to_blender(self.P(a, b, h)), colour, scale=scale, segments=seg, rings=rings)

    def cone(self, a, b, h, r, hh, colour, r2=0.05, seg=12):
        """A cone or frustum standing with its foot at h."""
        self.kit.check()
        self.kit.m.cyl(r, hh, to_blender(self.P(a, b, h + hh / 2)), colour, segments=seg, r2=r2, bevel=0)

    def board(self, a, b, h, w, hh, text, colour="navy", back=False):
        f = 1 if back else -1
        sign(self.kit, self.P(a, b, h), (self.v[0] * f, self.v[1] * f), w, hh, text, board=colour)

    def address(self, a, b, name, district="Countryside", h=0.4):
        x, y, z = self.P(a, b, h)
        self.kit.doors.append([round(x, 2), round(y, 2), round(z, 2), name, district])

    def lane(self, front, width=16):
        """A gravel drive from the road's edge to the pad's front edge (b = -front)."""
        d, q, hw, _ = self.road
        x0, z0 = q[0] + self.v[0] * hw, q[2] + self.v[1] * hw
        x1, _, z1 = self.P(0, -front + 1, 0)
        self.kit.drives.append(follow(self.ctx.ground, x0, q[1], z0, x1, z1, self.y, width))

    def spin(self, build, hub, axis, speed):
        """A mesh of its own that Spinners.client turns about `hub` (local) and `axis` (world x, z)."""
        k = len(self.kit.spins) + 1
        m = lib.Mesh(f"World_attractions_spin_{k}")
        build(m)
        self.kit.meshes.append(m)
        hx, hy, hz = self.P(*hub)
        self.kit.spins.append([m.name if hasattr(m, "name") else f"World_attractions_spin_{k}", round(hx, 3), round(hy, 3), round(hz, 3), round(axis[0], 4), round(axis[1], 4), speed])


def lamp(s, a, b, tall=12):
    s.cyl(a, b, tall / 2, 0.3, tall, "steel", seg=8)
    s.ball(a, b, tall + 0.6, 0.9, "headlight", seg=8, rings=6)


def flag(s, a, b, colour, tall=10, g=0.0):
    s.cyl(a, b, g + tall / 2, 0.2, tall, "white", seg=6)
    s.box(a + 1.6, b, g + tall - 1.2, 3, 0.15, 2, colour, collide=False)


def tent(s, a, b, r, colour, second="white", g=0.0):
    """A round striped marquee: eight wall panels in two colours, a cone roof, a flag."""
    for k in range(8):
        t = (k + 0.5) * math.pi / 4
        if k == 5:
            continue  # the way in, toward the road
        x = (a + math.cos(t) * r * 0.92, b + math.sin(t) * r * 0.92)
        n = (math.cos(t) * s.u[0] + math.sin(t) * s.v[0], 0, math.cos(t) * s.u[1] + math.sin(t) * s.v[1])
        s.kit.box(s.P(*x, g + 2.5), (r * 0.78, 5, 0.3), n, colour if k % 2 else second)
    s.cone(a, b, g + 5, r * 1.12, r * 0.75, colour, seg=16)
    s.cone(a, b, g + 4.6, r * 1.16, 0.5, second, r2=r * 1.16, seg=16)
    flag(s, a, b, second, 3.5, g + 4.7 + r * 0.75)


def stadium(kit, l, ctx):
    s = Place(kit, ctx, l["p"][0], l["p"][2], (88, 66))
    s.level(176, 132, "concrete")
    s.paint(0, 0, 112, 70, "grass", 0.06)
    for k in range(7):  # mown stripes
        s.paint(-48 + k * 16, 0, 8, 70, "green", 0.12)
    for sg in (-1, 1):  # the lines
        s.paint(0, sg * 34, 110, 0.6, "white", 0.18)
        s.paint(sg * 55, 0, 0.6, 68.6, "white", 0.18)
        s.paint(sg * 42, 0, 0.6, 36, "white", 0.18)
        for o in (-1, 1):
            s.paint(sg * 48.5, o * 18, 13, 0.6, "white", 0.18)
        for o in (-6, 6):  # goals
            s.cyl(sg * 55.5, o, 2.5, 0.25, 5, "white", collide=True, seg=8)
        s.box(sg * 55.5, 0, 5, 0.5, 12.5, 0.5, "white", collide=False)
        s.box(sg * 58, 0, 2.4, 0.15, 12, 4.6, "lightgrey", collide=False)
    s.paint(0, 0, 0.6, 68, "white", 0.18)
    s.cyl(0, 0, 0.16, 10, 0.1, "white", seg=28)
    s.cyl(0, 0, 0.2, 9.4, 0.1, "green", seg=28)
    s.address(0, 0, "Parcel Park Stadium")
    # four stands of five terraces, open at the corners and (road side) in the middle for the way in
    def stand(a, b, along, length, colour, roof):
        for k in range(5):
            off, h = k * 4.0, 2.2 * (k + 1)
            if along == "a":
                sg = 1 if b > 0 else -1
                s.box(a, b + sg * off, h / 2, length, 4, h, "lightgrey")
                s.box(a, b + sg * (off + 0.6), h + 0.7, length - 2, 1.6, 1.4, colour if k % 2 else "white", collide=False)
            else:
                sg = 1 if a > 0 else -1
                s.box(a + sg * off, b, h / 2, 4, length, h, "lightgrey")
                s.box(a + sg * (off + 0.6), b, h + 0.7, 1.6, length - 2, 1.4, colour if k % 2 else "white", collide=False)
        if roof:
            sg = 1 if b > 0 else -1
            back = b + sg * 18.5
            for o in range(int(-length / 2) + 4, int(length / 2) - 3, 20):
                s.box(a + o, back, 12, 1.2, 1.2, 24, "steel")
                s.tube((a + o, back, 23), (a + o, b + sg * 3, 25.5), 0.35, "steel", 6)
            s.box(a, b + sg * 9, 25.2, length + 4, 23, 0.8, "navy", collide=False)
    stand(0, 43, "a", 112, "red", True)
    for o in (-34, 34):
        stand(o, -43, "a", 44, "red", True)
    for o in (-64, 64):
        stand(o, 0, "b", 70, "yellow", False)
    for sa in (-1, 1):  # floodlights at the corners
        for sb in (-1, 1):
            a, b = sa * 74, sb * 54
            s.cyl(a, b, 24, 0.9, 48, "steel", collide=True, seg=10)
            f = (-(sa * s.u[0] + sb * s.v[0]), -0.35, -(sa * s.u[1] + sb * s.v[1]))
            s.kit.box(s.P(a, b, 49), (12, 7, 1), f, "charcoal", collide=False)
            for i in range(4):
                for j in range(2):
                    off = (i - 1.5) * 2.8
                    s.ball(a - sa * 0.9 + sb * off * 0.7, b - sb * 0.9 - sa * off * 0.7, 47.6 + j * 2.8, 1.0, "headlight", seg=8, rings=5)
    s.box(0, 63.3, 32, 40, 1, 12, "charcoal", collide=False)  # the scoreboard over the far stand
    for o in (-14, 14):
        s.box(o, 63.6, 14, 1.2, 1.2, 28, "steel")
    s.board(0, 62.5, 34, 34, 4, "PARCEL PARK", "charcoal")
    s.board(0, 62.5, 29, 30, 4, "HOME 3 - 2 AWAY", "charcoal")
    for o in (-11, 11):  # the gateway
        s.box(o, -63, 8, 3, 3, 16, "red")
    s.box(0, -63, 17, 28, 3, 5, "navy", collide=False)
    s.board(0, -64.8, 17, 26, 3.6, "PARCEL PARK STADIUM")
    for k, o in enumerate((-60, -45, -30, 30, 45, 60)):
        flag(s, o, -64, GAY[k], 14)
    s.lane(66, 20)


def fairground(kit, l, ctx):
    s = Place(kit, ctx, l["p"][0], l["p"][2], (52, 46))
    s.level(104, 92, "sand")
    s.paint(0, -14, 12, 60, "tan", 0.06)
    s.paint(0, 14, 90, 8, "tan", 0.1)
    # the big wheel: an A-frame each side of a turning wheel with ball cabins
    R, hub = 38, 44
    wa, wb = 0, 30
    for sb in (-1, 1):
        for sa in (-1, 1):
            s.tube((wa + sa * 20, wb + sb * 8, 0), (wa, wb + sb * 5, hub), 1.1, "white", 8)
        s.coll(wa - 18, wb + sb * 8, 4, 4, 3, 8)
        s.coll(wa + 18, wb + sb * 8, 4, 4, 3, 8)
    s.box(wa, wb, 1, 24, 9, 2, "red")  # boarding deck
    def wheel(m):
        def at(t, r, o=0.0):
            return to_blender(s.P(wa + math.cos(t) * r, wb + o, hub + math.sin(t) * r))
        n = 16
        for o in (-3, 3):
            for k in range(n):
                t0, t1 = k * math.tau / n, (k + 1) * math.tau / n
                m.tube(at(t0, R, o), at(t1, R, o), 0.5, "white", segments=6)
                m.tube(at(t0, R * 0.55, o), at(t1, R * 0.55, o), 0.25, "yellow", segments=5)
                m.tube(at(t0, 0.5, o), at(t0, R, o), 0.25, "white", segments=5)
        for k in range(n):
            t = k * math.tau / n
            m.tube(at(t, R, -3), at(t, R, 3), 0.3, "white", segments=5)
            m.sphere(2.7, at(t, R), GAY[k % len(GAY)], segments=10, rings=7)
        m.tube(at(0, 0, -5.5), at(0, 0, 5.5), 1.8, "red", segments=12)
    s.spin(wheel, (wa, wb, hub), s.v, 6)
    # carousel, helter-skelter, stalls
    a, b = -34, 2
    s.cyl(a, b, 0.6, 11, 1.2, "purple", seg=24)
    s.coll(a, b, 0.6, 18, 18, 1.2)
    s.cyl(a, b, 5, 1.6, 9, "gold", collide=True, seg=12)
    s.cone(a, b, 9, 12, 5, "pink", seg=20)
    s.cyl(a, b, 9, 12.2, 0.9, "gold", seg=20)
    for k in range(8):
        t = k * math.pi / 4
        x = (a + math.cos(t) * 8, b + math.sin(t) * 8)
        s.cyl(*x, 5, 0.15, 8, "gold", seg=6)
        s.log(*x, 3.4, 0.7, 2.4, ("white", "tan", "charcoal", "cream")[k % 4], d=(-math.sin(t), math.cos(t)), seg=8)
        s.ball(x[0] - math.sin(t) * 1.6, x[1] + math.cos(t) * 1.6, 4.4, 0.6, ("white", "tan", "charcoal", "cream")[k % 4], seg=8, rings=6)
    a, b = 36, 2
    for k in range(6):
        r0, r1 = 6 - k * 0.55, 6 - (k + 1) * 0.55
        s.cone(a, b, k * 5, r0, 5, "red" if k % 2 == 0 else "white", r2=r1, seg=16)
    s.coll(a, b, 12, 8, 8, 24)
    s.cone(a, b, 30, 4.2, 6, "yellow", seg=14)
    pts = [(a + math.cos(k * 0.45) * (8.2 - k * 0.09), b + math.sin(k * 0.45) * (8.2 - k * 0.09), 1 + k * 0.62) for k in range(42)]
    for p, q in zip(pts, pts[1:]):
        s.tube(p, q, 0.95, "blue", 6)
    for k, (a, b) in enumerate(((-24, -26), (-38, -26), (24, -26), (38, -26))):
        c = GAY[(k * 2) % 8]
        s.box(a, b, 1.6, 9, 5, 3.2, c)
        for o in (-4.2, 4.2):
            s.cyl(a + o, b - 2.2, 4.6, 0.2, 3.4, "white", seg=6)
        for j in range(6):
            s.box(a - 4.2 + j * 1.7, b, 6.6, 1.7, 7, 0.5, "white" if j % 2 else c, collide=False)
        s.board(a, b - 3.7, 5.6, 8, 1.4, ("HOT DOGS", "CANDY FLOSS", "HOOK A DUCK", "ICE CREAM")[k], "red")
    for o in (-9, 9):
        s.box(o, -43, 7, 2.4, 2.4, 14, "yellow")
        s.ball(o, -43, 15.4, 1.8, "red")
    s.box(0, -43, 13, 20, 1.6, 4, "purple", collide=False)
    s.board(0, -44, 13, 18, 3, "PIER LANE FAIR", "purple")
    for a in (-48, -16, 16, 48):
        lamp(s, a, -36)
        lamp(s, a, 42)
    s.address(0, -6, "Pier Lane Fair")
    s.lane(46)


def balloon(s, a, b, h, r, c1, c2, tied=True):
    """A hot-air balloon: an envelope in upright stripes, a skirt, ropes and a basket h studs up."""
    g = s.g(a, b)
    top = g + h + r * 1.5 + 5
    s.kit.check()
    m = s.kit.m
    prof = [(0.0, -1.28), (0.22, -1.25), (0.5, -0.85), (0.85, -0.3), (1.0, 0.2), (0.93, 0.62), (0.62, 0.92), (0.0, 1.05)]
    n = 16
    for k in range(n):  # each gore a flat-shaded loft strip
        t0, t1 = k * math.tau / n, (k + 1) * math.tau / n
        def pt(t, q):
            x, y, z = s.P(a + math.cos(t) * q[0] * r, b + math.sin(t) * q[0] * r, top + q[1] * r)
            return to_blender((x, y, z))
        for q0, q1 in zip(prof[1:], prof[2:]):
            quad(m, pt(t0, q0), pt(t1, q0), pt(t1, q1), pt(t0, q1), c1 if (k // 2) % 2 else c2, to_blender(s.P(a, b, top)))
    s.cyl(a, b, top - 1.25 * r, 0.24 * r, 0.6, "charcoal", seg=12)
    base = g + h + 1.6
    for sa in (-1, 1):
        for sb in (-1, 1):
            s.tube((a + sa * 1.6, b + sb * 1.6, base + 1), (a + sa * 0.2 * r, b + sb * 0.2 * r, top - 1.25 * r), 0.1, "darkbrown", 4)
    s.box(a, b, base, 4, 4, 3.2, "wood")
    s.box(a, b, base + 1.7, 4.4, 4.4, 0.4, "darkbrown", collide=False)
    if tied and h > 2:
        for t in (0.5, 2.6, 4.7):
            x = (a + math.cos(t) * (6 + h * 0.3), b + math.sin(t) * (6 + h * 0.3))
            s.tube((a, b, base - 1.6), (*x, s.g(*x)), 0.12, "cream", 4)


def quad(m, p0, p1, p2, p3, colour, middle):
    """One face straight into the mesh, its UVs on the colour's swatch, wound to face away from the balloon's middle."""
    vs = [m.bm.verts.new(p) for p in (p0, p1, p2, p3)]
    f = m.bm.faces.new(vs)
    f.normal_update()
    if f.normal.dot(f.calc_center_median() - Vector(middle)) < 0:
        f.normal_flip()
    uv = m.bm.loops.layers.uv.verify()
    c = lib.uv_of(colour)
    for loop in f.loops:
        loop[uv].uv = c


def balloons(kit, l, ctx):
    s = Place(kit, ctx, l["p"][0], l["p"][2])
    for a, b, h, r, c1, c2 in ((-52, -6, 1, 13, "red", "yellow"), (46, 14, 26, 14, "blue", "white"), (-14, 46, 60, 15, "purple", "pink"),
                               (62, 62, 95, 14, "orange", "teal"), (-70, 52, 38, 13, "green", "white"), (8, -40, 0, 12, "teal", "yellow")):
        balloon(s, a, b, h, r, c1, c2)
    # one laid out, still being filled
    g = s.g(-10, 4)
    for k in range(9):  # flat-ish discs, side by side, in the envelope's stripes
        r = 7.5 * math.sin((k + 1.2) / 10.5 * math.pi)
        s.log(-24 + k * 3, 4, g + r * 0.8, r, 3.05, "red" if k % 2 else "white", d=(1, 0), seg=14)
    s.box(-29, 4, g + 1.6, 4, 4, 3.2, "wood")
    s.x, s.z = s.P(24, -30, 0)[0], s.P(24, -30, 0)[2]
    s.y = s.ctx.ground(s.x, s.z) + 0.6
    s.low = s.y - 5
    s.level(26, 24, "tan")
    house(s, 0, 2, 20, 10, 7, "white", "orange", "Dust Creek Balloons", colour="orange")
    s.kit.doors[-1].append("Countryside")
    for k in range(4):
        flag(s, -11 + k * 7.3, -11, GAY[k], 11)


def windfarm(kit, l, ctx):
    for k, (x, z) in enumerate(((5440, 3560), (5600, 3700), (5480, 3790), (5680, 3920), (5820, 3780), (5560, 4040))):
        s = Place(kit, ctx, x, z)
        s.v, s.u = (0.6, 0.8), (0.8, -0.6)  # all facing the same wind
        H, L = 104, 46
        s.cyl(0, 0, 0, 7, 3, "concrete", collide=True, seg=16)
        s.kit.check()
        s.kit.m.cyl(3.2, H, to_blender(s.P(0, 0, H / 2)), "white", segments=14, r2=1.7, bevel=0)
        s.coll(0, 0, H / 2, 5, 5, H)
        s.log(0, 1.5, H + 1.6, 2.3, 11, "white", d=(0, 1), seg=10)
        hub = (0, -5.4, H + 1.6)
        def rotor(m, s=s, hub=hub):
            m.sphere(2.2, to_blender(s.P(*hub)), "red", segments=12, rings=8)
            for j in range(3):
                t = math.pi / 2 + j * math.tau / 3
                p = [s.P(hub[0] + math.cos(t) * r, hub[1], hub[2] + math.sin(t) * r) for r in (1, L * 0.86, L)]
                m.cyl(1.7, L * 0.86, tuple((c + d) / 2 for c, d in zip(to_blender(p[0]), to_blender(p[1]))), "white",
                      rot=(0, 90 - math.degrees(t), math.degrees(math.atan2(-s.u[1], s.u[0]))), segments=6, r2=0.8, bevel=0)
                m.tube(to_blender(p[1]), to_blender(p[2]), 0.8, "red", segments=6)
        s.spin(rotor, hub, s.v, 40 + k * 3)
    s = Place(kit, ctx, 5440, 3480, (12, 10))
    s.level(28, 24, "concrete")
    house(s, 0, 2, 20, 11, 7, "white", "teal", "Dust Creek Wind Farm", colour="teal")
    s.kit.doors[-1].append("Countryside")
    s.lane(12)


def big_air(kit, l, ctx):
    s = Place(kit, ctx, l["p"][0], l["p"][2], (44, 22))
    s.level(88, 44, "white")
    # the kicker: a long rideable wedge along a, a lip you fly off, and a steep landing hill beyond it
    def slope(a0, h0, a1, h1, w, b, colour):
        ln = math.hypot(a1 - a0, h1 - h0)
        f = (s.u[0] * (a1 - a0) / ln, (h1 - h0) / ln, s.u[1] * (a1 - a0) / ln)
        n = (-(h1 - h0) / ln, (a1 - a0) / ln)
        s.kit.box(s.P((a0 + a1) / 2 - n[0] * 0.75, b, (h0 + h1) / 2 - n[1] * 0.75), (w, 1.5, ln), f, colour)
    slope(-42, 0, -14, 4, 16, 4, "white")
    slope(-14, 4, 2, 10, 16, 4, "white")
    for k in range(8):  # its snow body
        a = -40 + k * 5.4
        h = (a + 42) / 7 if a < -14 else 4 + (a + 14) * 0.375
        s.box(a, 4, max(h - 1.6, 0.3) / 2, 5.4, 15, max(h - 1.6, 0.3), "skyblue")
    for sb in (-1, 1):
        s.box(1.6, 4 + sb * 9.5, 9, 1.4, 1.4, 18, "blue")
        for k in range(5):
            flag(s, -36 + k * 8, 4 + sb * 9.6, GAY[(k + (sb > 0)) % 8], 5, max(0, (-36 + k * 8 + 42) / 7))
    s.box(1.6, 4, 19.5, 1.6, 22, 4, "navy", collide=False)
    for sg in (-1, 1):
        sign(s.kit, s.P(1.6 + sg * 1.0, 4, 19.5), (s.u[0] * sg, s.u[1] * sg), 18, 3, "SNOWPEAK BIG AIR", board="navy")
    house(s, 28, -11, 22, 12, 8, "wood", "red", "Snowpeak Big Air", colour="red")
    s.kit.doors[-1].append("Mountain")
    s.lane(22)
    # the chairlift: pylons stepping up the open slope, two cables, chairs
    ax, az = s.P(28, 34, 0)[0], s.P(28, 34, 0)[2]
    tx, tz = 4448, 700
    n = max(4, round(math.dist((ax, az), (tx, tz)) / 62))
    ln = math.dist((ax, az), (tx, tz))
    dx, dz = (tx - ax) / ln, (tz - az) / ln
    tops = []
    for k in range(n + 1):
        x, z = ax + (tx - ax) * k / n, az + (tz - az) * k / n
        y = ctx.ground(x, z)
        tops.append((x, y + 24, z))
        s.kit.cyl((x, y + 11, z), 0.9, 28, "steel", collide=True, segments=10)
        s.kit.box((x, y + 24.4, z), (12, 0.9, 0.9), (dx, 0, dz), "steel", collide=False)
    for side in (-5.4, 5.4):
        ox, oz = -dz * side, dx * side
        for (x0, y0, z0), (x1, y1, z1) in zip(tops, tops[1:]):
            s.kit.check()
            s.kit.m.tube(to_blender((x0 + ox, y0, z0 + oz)), to_blender((x1 + ox, y1, z1 + oz)), 0.16, "charcoal", segments=4)
            for t in (0.25, 0.75):
                c = (x0 + (x1 - x0) * t + ox, y0 + (y1 - y0) * t, z0 + (z1 - z0) * t + oz)
                s.kit.box((c[0], c[1] - 2.2, c[2]), (0.2, 4.4, 0.2), (dx, 0, dz), "steel", collide=False)
                s.kit.box((c[0], c[1] - 4.6, c[2]), (4.4, 0.4, 1.8), (dx, 0, dz), "red", collide=False)
                s.kit.box((c[0] - dx * 0.9, c[1] - 3.4, c[2] - dz * 0.9), (4.4, 2.2, 0.3), (dx, 0, dz), "red", collide=False)
    for x, y, z in (tops[0], tops[-1]):  # the end stations
        s.kit.box((x, y + 1, z), (17, 5, 9), (dx, 0, dz), "red", collide=False)
        s.kit.box((x, y + 3.8, z), (18.5, 0.8, 10.5), (dx, 0, dz), "white", collide=False)


def ice_palace(kit, l, ctx):
    s = Place(kit, ctx, l["p"][0], l["p"][2], (34, 30))
    s.level(68, 60, "white")
    W = 22
    for a, b, su, sv in ((0, W, 2 * W, 3), (-W, 0, 3, 2 * W), (W, 0, 3, 2 * W), (-14.5, -W, 15, 3), (14.5, -W, 15, 3)):
        s.box(a, b, 6, su, sv, 12, "skyblue")
        for k in range(int(max(su, sv) // 5)):  # battlements
            o = -max(su, sv) / 2 + 2.5 + k * 5
            s.box(a + (o if su > sv else 0), b + (0 if su > sv else o), 13, 2.4, 2.4, 2.2, "white", collide=False)
    for sa in (-1, 1):
        for sb in (-1, 1):
            s.cyl(sa * W, sb * W, 10, 4.6, 20, "skyblue", collide=True, seg=12)
            s.cyl(sa * W, sb * W, 20.4, 5.3, 1.6, "white", seg=12)
            s.cone(sa * W, sb * W, 21, 5.2, 12, "neonblue", seg=12)
            s.ball(sa * W, sb * W, 33.4, 0.9, "white", seg=8, rings=6)
    s.box(0, 8, 9, 20, 16, 18, "skyblue")  # the keep
    s.box(0, 8, 18.6, 22, 18, 1.4, "white", collide=False)
    s.cyl(0, 8, 28, 6, 18, "skyblue", seg=12)
    s.cone(0, 8, 37, 7, 20, "neonblue", seg=12)
    s.ball(0, 8, 57.6, 1.4, "gold")
    s.box(0, -0.2, 4, 6, 0.4, 8, "blue", collide=False)
    s.cone(0, -0.2, 7.6, 3, 4, "blue", seg=12)
    for o in (-6.5, 6.5):
        s.box(o, -0.2, 11, 2.4, 0.4, 5, "neonblue", collide=False)
    s.board(0, -0.8, 15.2, 18, 2.4, "FROSTFALL ICE PALACE", "blue")
    for k in range(10):  # crystals round the walls
        t = k * 0.63
        s.cone(math.cos(t) * 30, math.sin(t) * 27, -0.4, 1.4 + k % 3 * 0.6, 5 + k % 4 * 2, "neonblue", seg=5) if abs(math.sin(t) + 1) > 0.25 else None
    for a in (-12, 12):  # snowmen by the gate
        for r, h in ((2.2, 1.8), (1.6, 4.8), (1.1, 7.0)):
            s.ball(a, -27, h, r, "white")
        s.cone(a, -28.6, 7, 0.25, 0.8, "orange", seg=6)
        s.cyl(a, -27, 8.4, 0.9, 1.6, "black", seg=10)
        s.coll(a, -27, 3.5, 3, 3, 7)
    s.address(0, -5, "Frostfall Ice Palace", "Mountain")
    s.lane(30)


def scout_camp(kit, l, ctx):
    s = Place(kit, ctx, l["p"][0], l["p"][2], (38, 34))
    s.level(76, 68, "grass")
    for k in range(7):  # ridge tents in a ring, mouths to the fire
        t = 0.15 + k * 0.47
        a, b = math.cos(t) * 27, math.sin(t) * 24
        da, db = -math.cos(t), -math.sin(t)
        ridge = [(a + da * o, b + db * o, 6) for o in (-5, 5)]
        c = ("orange", "green", "blue", "red", "teal", "yellow", "purple")[k]
        for sg in (-1, 1):
            foot = [(p[0] - db * sg * 4, p[1] + da * sg * 4, 0) for p in ridge]
            mid = tuple((ridge[0][i] + ridge[1][i] + foot[0][i] + foot[1][i]) / 4 for i in range(3))
            ln = math.hypot(4, 6)
            fa, fb = -db * sg * 4 / ln, da * sg * 4 / ln
            f = (s.u[0] * fa + s.v[0] * fb, -6 / ln, s.u[1] * fa + s.v[1] * fb)
            s.kit.box(s.P(*mid), (10, 0.3, ln), f, c)
    for k in range(9):  # the fire
        t = k * 0.7
        s.ball(math.cos(t) * 3.2, math.sin(t) * 3.2, 0.4, 0.8, "stone", seg=7, rings=5)
    for k in range(3):
        s.log(0, 0, 0.9, 0.4, 5, "darkbrown", d=(math.cos(k * 1.05), math.sin(k * 1.05)), seg=6)
    s.cone(0, 0, 0.8, 1.7, 4.6, "neonorange", seg=8)
    s.cone(0.3, 0.2, 0.8, 1.0, 5.6, "yellow", seg=7)
    for t in (0.6, 2.1, 3.6, 5.2):  # log seats
        s.log(math.cos(t) * 9, math.sin(t) * 9, 0.8, 0.9, 7, "brown", d=(-math.sin(t), math.cos(t)), seg=8)
    a, b = -30, -20  # totem pole
    for k, c in enumerate(("red", "teal", "yellow", "blue")):
        s.cyl(a, b, 2.5 + k * 5, 1.8, 5, c, seg=10)
        for o in (-0.8, 0.8):
            s.ball(a + o, b - 1.6, 3.4 + k * 5, 0.55, "white", seg=7, rings=5)
        s.box(a, b - 1.8, 1.6 + k * 5, 1.8, 0.5, 0.6, "black", collide=False)
    s.box(a, b, 17.5, 12, 0.8, 2.4, "orange", collide=False)
    s.coll(a, b, 10, 3, 3, 20)
    house(s, 14, -20, 22, 10, 8, "wood", "darkgreen", "Pinecone Scout Camp", colour="darkgreen")
    s.kit.doors[-1].append("Mountain")
    flag(s, -6, -28, "green", 22)
    s.lane(34)


def maze(kit, l, ctx):
    """A hedge maze you ride through: 11 x 11 cells carved depth-first (fixed seed), 11 studs a cell, a gold cup in the
    middle clearing. Opening it up a little (extra gaps) keeps it a laugh rather than a chore."""
    import random

    s = Place(kit, ctx, l["p"][0], l["p"][2], (66, 66))
    s.level(134, 134, "sand")
    N, C = 11, 11.6
    rng = random.Random(5)
    walls = {(i, j, d) for i in range(N + 1) for j in range(N + 1) for d in "hv" if (d == "h" and i < N) or (d == "v" and j < N)}
    # "h" (i, j): along a from corner (i, j); "v": along b from corner (i, j)
    def between(p, q):
        (i, j), (x, y) = p, q
        if i != x:
            return (max(i, x), j, "v")
        return (i, max(j, y), "h")
    seen, stack = {(5, 0)}, [(5, 0)]
    while stack:
        i, j = stack[-1]
        near = [(i + x, j + y) for x, y in ((1, 0), (-1, 0), (0, 1), (0, -1)) if 0 <= i + x < N and 0 <= j + y < N and (i + x, j + y) not in seen]
        if not near:
            stack.pop()
            continue
        q = rng.choice(near)
        walls.discard(between((i, j), q))
        seen.add(q)
        stack.append(q)
    for _ in range(16):
        i, j = rng.randrange(1, N - 1), rng.randrange(1, N - 1)
        walls.discard(between((i, j), rng.choice(((i + 1, j), (i, j + 1)))))
    walls.discard((5, 0, "h"))  # the way in, from the road
    walls.discard((5, N, "h"))  # and out of the back
    for i in range(4, 7):  # the clearing
        for j in range(4, 7):
            for q in ((i + 1, j), (i, j + 1)):
                if q[0] <= 6 and q[1] <= 6:
                    walls.discard(between((i, j), q))
    off = N * C / 2
    # runs of wall joined into single boxes
    for d in "hv":
        for lane in range(N + 1):
            k = 0
            while k < N:
                key = (lambda k: (k, lane, "h") if d == "h" else (lane, k, "v"))
                if key(k) not in walls:
                    k += 1
                    continue
                e = k
                while e < N and key(e) in walls:
                    e += 1
                mid, ln = (k + e) / 2 * C - off, (e - k) * C + 1.8
                fixed = lane * C - off
                h = 5.6 if d == "h" else 5.4  # not level with each other where they cross
                if d == "h":
                    s.box(mid, fixed, h / 2, ln, 1.9, h, "darkgreen", bevel=0.25)
                else:
                    s.box(fixed, mid, h / 2, 1.8, ln, h, "darkgreen", bevel=0.25)
                k = e
    s.cyl(0, 8, 1, 3.4, 2, "stone", collide=True, seg=16)
    s.cyl(0, 8, 3, 0.8, 3, "gold", seg=10)
    s.cone(0, 8, 4, 0.9, 4.4, "gold", r2=3, seg=14)
    s.board(0, 5.6, 1.2, 0.1, 0.1, "", "stone")
    s.kit.signs.pop()
    s.address(0, -4, "The Maze Heart")
    for o in (-8.5, 8.5):
        s.box(o, -65.5, 6, 2.6, 2.6, 12, "darkgreen", bevel=0.3)
        s.ball(o, -65.5, 13.6, 2, "green")
    s.box(0, -65.5, 12.5, 15, 1, 3.4, "wood", collide=False)
    s.board(0, -66.3, 12.5, 14, 2.4, "THE MUDDLE MAZE", "brown")
    s.lane(67)


BUILD = {
    "Parcel Park Stadium": (stadium, 4176, 3184),
    "Pier Lane Fair": (fairground, 3576, 5440),
    "Dust Creek Balloons": (balloons, 4144, 3768),
    "Dust Creek Wind Farm": (windfarm, 5600, 3780),
    "Snowpeak Big Air": (big_air, 4704, 808),
    "Frostfall Ice Palace": (ice_palace, 3464, 992),
    "Pinecone Scout Camp": (scout_camp, 5192, 3072),
    "The Muddle Maze": (maze, 2560, 4432),
}
EXTRA = [{"n": n, "k": "attraction", "s": "attractions", "p": [x, 0, z], "r": 80} for n, (_, x, z) in BUILD.items()]


def own_mesh(build):
    """Each piece in meshes of its own: they're a map apart, and Roblox caps a MeshPart at 2,048 studs."""
    def piece(kit, l, ctx):
        kit.new()
        build(kit, l, ctx)
    return piece


PIECES = {n: own_mesh(f) for n, (f, _, _) in BUILD.items()}
