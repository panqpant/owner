"""Pinecrest and Snowpeak set pieces: rescue helipad, snowmobile shed, sawmill, mountain station, alpine chapel,
cable car and summit observatory. Timber chalet look from styles/alpine.py (its gable/window/door helpers are reused
through a world_buildings.Builder); Snowpeak roofs carry snow."""

import math

from styles.alpine import Face, chimney, door_on, gable, window
from world_buildings import Builder
from world_roads import to_blender


def _tris(kit):
    return sum(len(f.verts) - 2 for m in kit.meshes for f in m.bm.faces)


class Site:
    """A footprint 2*half_l (along u) x 2*half_w (along v) placed clear of roads; local (a along u, b along v, h up)
    from its centre. -v (the front) faces the nearest road unless u is given."""

    def __init__(self, kit, ctx, l, half_w, half_l, reach=100, u=None):
        self.kit, self.l, self.t0 = kit, l, _tris(kit)
        x0, y, z0 = l["p"]
        ux, uz = u or ctx.grid_dir(x0, z0)
        vx, vz = -uz, ux
        x, y, z = ctx.clear_spot(x0, y, z0, ux, uz, vx, vz, half_w, half_l, reach)
        if u is None:
            near = min(ctx.index.near(x, z, 3), key=lambda rk: math.hypot(rk[0].pts[rk[1]][0] - x, rk[0].pts[rk[1]][2] - z), default=None)
            if near and (near[0].pts[near[1]][0] - x) * vx + (near[0].pts[near[1]][2] - z) * vz > 0:
                ux, uz, vx, vz = -ux, -uz, -vx, -vz
        gc = ctx.ground(x, z)
        if gc > y + 2:  # open hillside above the road: stand on the ground
            y = gc
        g = [ctx.ground(x + vx * b + ux * a, z + vz * b + uz * a) for a in (-half_l, 0, half_l) for b in (-half_w, 0, half_w)]
        self.x, self.y, self.z, self.u, self.v = x, y, z, (ux, uz), (vx, vz)
        self.low = min(g + [y]) - 3
        self.moved = math.hypot(x - x0, z - z0)

    def P(self, a, b, h):
        (ux, uz), (vx, vz) = self.u, self.v
        return (self.x + ux * a + vx * b, self.y + h, self.z + uz * a + vz * b)

    def box(self, a, b, h, su, sv, sh, colour, collide=True, bevel=0.0):
        self.kit.box(self.P(a, b, h), (sv, sh, su), (self.u[0], 0, self.u[1]), colour, collide, bevel)

    def cyl(self, a, b, h, r, hh, colour, collide=False, seg=16):
        self.kit.cyl(self.P(a, b, h), r, hh, colour, collide, seg)

    def coll(self, a, b, h, su, sv, sh):
        self.kit.boxes.append([round(v, 3) for v in (*self.P(a, b, h), sv, sh, su, self.u[0], 0, self.u[1])])

    def slab(self, centre, f, width, length):
        """A 1-thick collision slab (roofs, ramps): centre local, f = local (a, b, h) direction of its length."""
        (ux, uz), (vx, vz) = self.u, self.v
        fx, fy, fz = ux * f[0] + vx * f[1], f[2], uz * f[0] + vz * f[1]
        ln = math.sqrt(fx * fx + fy * fy + fz * fz)
        self.kit.boxes.append([round(v, 3) for v in (*self.P(*centre), width, 1.0, length, fx / ln, fy / ln, fz / ln)])

    def roof_coll(self, a, b, z0, L, R, H, axis="u"):
        """Collision for a gable roof centred on (a, b): ridge along `axis`, L long, half-span R, rise H."""
        for sg in (1, -1):
            if axis == "u":
                self.slab((a, b + sg * R / 2, z0 + H / 2), (0, -sg * R, H), L, math.hypot(R, H))
            else:
                self.slab((a + sg * R / 2, b, z0 + H / 2), (-sg * R, 0, H), L, math.hypot(R, H))

    def B(self, a0, b0):
        """Builder with its origin (front-left corner) at local (a0, b0)."""
        self.kit.check()
        p = self.P(a0, b0, 0)
        return Builder(self.kit.m, (p[0], p[2]), self.u, self.v, self.y)

    def plinth(self, su, sv, colour="stone"):
        self.box(0, 0, (self.low - self.y + 0.4) / 2, su, sv, 0.4 - (self.low - self.y), colour)

    def log(self, a, b, h, r, length, colour, d=(1, 0), r2=None, seg=8):
        """Lying cylinder along local direction d = (along u, along v), r at the -d end, r2 at the +d end."""
        (ux, uz), (vx, vz) = self.u, self.v
        dx, dz = ux * d[0] + vx * d[1], uz * d[0] + vz * d[1]
        self.kit.check()
        self.kit.m.cyl(r, length, to_blender(self.P(a, b, h)), colour, rot=(0, 90, math.degrees(math.atan2(-dz, dx))), segments=seg, bevel=0, r2=r2)

    def tube(self, p, q, r, colour, seg=8):
        self.kit.check()
        self.kit.m.tube(to_blender(self.P(*p)), to_blender(self.P(*q)), r, colour, segments=seg)

    def done(self):
        print(f"landmarks: {self.l['n']}: {_tris(self.kit) - self.t0} triangles, moved {self.moved:.0f} studs off the plan spot")


def snowy(ctx):
    return ctx.sheet == "snowpeak"


def snowmobile(s, a, b, body):
    """Parked, nose toward -v."""
    for o in (-1.1, 1.1):
        s.box(a + o, b - 0.6, 0.6, 0.4, 6.4, 0.3, "black", collide=False)
    s.box(a, b - 1.4, 1.7, 2.4, 3.0, 1.6, body)
    s.box(a, b + 1.6, 1.3, 1.8, 3.6, 1.2, "rubber", collide=False)
    s.box(a, b + 1.0, 2.6, 1.6, 3.0, 0.8, "charcoal", collide=False)  # seat
    s.box(a, b - 2.4, 3.0, 2.0, 0.3, 1.2, "tint", collide=False)  # screen
    s.box(a, b - 1.8, 2.7, 3.0, 0.3, 0.3, "steel", collide=False)  # handlebar


def helipad(kit, l, ctx):
    """Mountain rescue: a raised pad (flat collidable deck, yellow ring, white H, edge lights) with a ramp from the
    road side, a red rescue hut and an orange windsock."""
    s = Site(kit, ctx, l, 18, 26, 140)
    s.plinth(52, 36)
    pa = -8  # pad centre along u
    s.box(pa, 0, 1.2, 30, 28, 1.6, "concrete")
    s.box(pa, 0, 2.05, 29, 27, 0.1, "charcoal", collide=False)
    s.cyl(pa, 0, 2.1, 12.5, 0.2, "yellow", seg=32)
    s.cyl(pa, 0, 2.2, 11.3, 0.2, "charcoal", seg=32)
    for o in (-3.5, 3.5):
        s.box(pa + o, 0, 2.35, 1.8, 10, 0.2, "white", collide=False)
    s.box(pa, 0, 2.35, 5.2, 1.8, 0.2, "white", collide=False)
    for i, (ca, cb) in enumerate(((-15, -14), (-15, 14), (15, -14), (15, 14), (0, -14), (0, 14), (-15, 0), (15, 0))):
        s.cyl(pa + ca * 0.95, cb * 0.95, 2.4, 0.5, 0.6, "taillight" if i % 2 else "headlight")
    # ramp up from the front
    B = s.B(0, 0)
    B.wedge((12, 4, 1.6), (pa, -16, 1.2), "concrete", down="-v")
    s.slab((pa, -16, 1.2), (0, 4, 1.6), 12, math.hypot(4, 1.6))
    for o in (-6.3, 6.3):
        s.box(pa + o, -15.2, 1.6, 0.6, 2.4, 0.8, "yellow", collide=False)
    # rescue hut: red log-ish cabin, white trim, a red cross on a white board
    hw, hd, top = 12.0, 10.0, 8.0
    B = s.B(10, -5)
    B.box((hw, hd, top), (hw / 2, hd / 2, 0.4 + (top - 0.4) / 2), "red")
    s.coll(16, 0, 0.4 + (top - 0.4) / 2, hw, hd, top - 0.4)
    F = Face(B, 0, hw, hd, 0)
    window(F, "l", hd / 2, 4.6, 3, 3, "white")
    window(F, "r", hd / 2, 4.6, 3, 3, "white")
    window(F, "b", hw / 2, 4.6, 3, 3, "white")
    door_on(F, 3.5, 0.4, "white", "darkbrown")
    F.box("f", 8.6, 0.3, 4.6, 3.6, 0.3, 3.6, "white")
    F.box("f", 8.6, 0.45, 4.6, 2.8, 0.3, 0.8, "red")
    F.box("f", 8.6, 0.46, 4.6, 0.8, 0.3, 2.8, "red")  # proud of the bar: no shared face
    H = gable(B, "u", -2, hd + 2, -1.5, hw + 1.5, top, 0.9, "charcoal", "white", "white", ("a0", "a1"), snowy(ctx))
    s.roof_coll(16, 0, top, hw + 3, hd / 2 + 2, H)
    s.box(10.5, -7.5, 0.6, 1.4, 1.4, 0.4, "red", collide=False)  # stretcher box by the door
    s.box(10.5, -7.5, 1.1, 1.0, 3.0, 0.6, "orange")
    # windsock on a pole, blowing along u
    s.cyl(22, 13, 6.4, 0.3, 12, "steel", collide=True)
    s.cyl(22, 13, 12.5, 0.5, 0.4, "taillight")
    for k in range(3):
        r0 = 1.0 - k * 0.15
        s.log(22.6 + k * 1.6 + 0.8, 13, 11.8 - k * 0.25, r0, 1.6, "orange" if k % 2 == 0 else "white", (1, -0.15), r2=r0 - 0.15, seg=10)
    s.done()


def snowmobile_shed(kit, l, ctx):
    """A big timber shed: board-and-batten walls, three corrugated roller doors, a blank board, two snowmobiles out
    front on a concrete apron."""
    s = Site(kit, ctx, l, 16, 21, 120)
    s.plinth(42, 32)
    w, d, top = 38.0, 24.0, 14.0
    B = s.B(-19, -10)
    B.box((w, d, top - 0.4), (w / 2, d / 2, 0.4 + (top - 0.4) / 2), "brown")
    s.coll(0, 2, 0.4 + (top - 0.4) / 2, w, d, top - 0.4)
    F = Face(B, 0, w, d, 0)
    s.box(0, -13, 0.5, 38, 6, 0.2, "concrete", collide=False)
    doors = (6.5, 19, 31.5)
    for face, length in (("f", w), ("b", w), ("l", d), ("r", d)):
        t = 1.0
        while t < length - 0.5:
            if not (face == "f" and any(abs(t - du) < 5.4 for du in doors)):
                F.box(face, t, 0.3, 0.4 + (top - 0.4) / 2, 0.5, 0.3, top - 0.4, "darkbrown")
            t += 2.4
    for du in doors:
        F.box("f", du, 0.45, 5.2, 10.4, 0.6, 9.8, "darkbrown")
        F.box("f", du, 0.55, 4.9, 9.0, 0.5, 9.0, "lightgrey")
        for k in range(9):
            F.box("f", du, 0.7, 0.9 + k * 1.0, 9.0, 0.2, 0.25, "steel")
        F.box("f", du, 1.4, 10.3, 9.8, 1.3, 1.3, "grey")  # roll housing
    F.box("f", 19, 0.4, 12.2, 16, 0.4, 2.6, "darkbrown")
    F.box("f", 19, 0.6, 12.2, 14.6, 0.3, 1.8, "cream")  # blank board
    for face in ("l", "r"):
        window(F, face, d / 2, 7, 4, 3, "cream", "red")
    H = gable(B, "u", -2.4, d + 2.4, -2, w + 2, top, 1.0, "darkgreen", "brown", "darkbrown", ("a0", "a1"), snowy(ctx))
    s.roof_coll(0, 2, top, w + 4, d / 2 + 2.4, H)
    snowmobile(s, -12.5, -13.6, "red")
    snowmobile(s, 0, -13.6, "yellow")
    s.done()


def sawmill(kit, l, ctx):
    """Open-sided timber sawmill: posts and a red gable roof over a concrete floor, a long saw bench with a big
    blade and a log on it, a plank stack, a conveyor up to a sawdust bin, and two log stacks."""
    s = Site(kit, ctx, l, 16, 25, 140)
    s.plinth(50, 32)
    s.box(0, 0, 0.6, 30, 18, 0.4, "concrete", collide=False)
    for a in (-14, -7, 0, 7, 14):
        for b in (-8, 8):
            s.box(a, b, 0.4 + 5.8, 1.2, 1.2, 11.6, "darkbrown")
    for b in (-8, 8):
        s.box(0, b, 11.4, 30, 1.2, 1.2, "darkbrown", collide=False)
    B = s.B(0, 0)
    H = gable(B, "u", -10, 10, -16, 16, 12, 0.75, "red", "wood", "darkbrown", ("a0", "a1"), snowy(ctx))
    s.roof_coll(0, 0, 12, 32, 10, H)
    # saw bench and blade
    s.box(0, 0, 2.0, 22, 3, 2.8, "darkbrown")
    s.box(0, 0, 3.5, 22.4, 3.4, 0.2, "wood", collide=False)
    s.log(2, 0, 4.4, 3.4, 0.3, "chrome", (0, 1), seg=24)
    s.log(2, 0, 4.4, 0.8, 0.8, "charcoal", (0, 1), seg=10)
    s.box(2, 0, 8.3, 7.6, 1.2, 0.8, "yellow", collide=False)  # blade guard
    s.box(2, 0, 6.2, 0.6, 1.0, 3.4, "yellow", collide=False)
    s.log(-6, 0, 4.8, 1.2, 9, "wood", seg=10)
    s.box(0, 3.4, 1.9, 3, 3, 3, "yellow")  # motor
    s.box(0, 2.1, 3.0, 0.4, 0.4, 2.0, "rubber", collide=False)
    for k in range(3):  # sawn planks
        for i in range(3):
            s.box(8 + i * 0.1, 5.2 + (i - 1) * 1.3, 0.95 + k * 0.6, 8, 1.2, 0.5, "wood" if (i + k) % 2 else "tan", collide=False)
    s.coll(8, 5.2, 1.6, 8, 3.8, 2.0)
    # conveyor out of the bench end up to the sawdust bin
    p, q = (11, 0, 3.6), (19, 0, 10.4)
    c = tuple((p[i] + q[i]) / 2 for i in range(3))
    run, rise = q[0] - p[0], q[2] - p[2]
    s.kit.box(s.P(*c), (2.0, 0.4, math.hypot(run, rise)), (s.u[0] * run, rise, s.u[1] * run), "rubber", collide=False)
    s.kit.box(s.P(c[0], 0, c[2] - 0.5), (2.6, 0.6, math.hypot(run, rise) + 0.4), (s.u[0] * run, rise, s.u[1] * run), "steel")
    for t in (0.3, 0.7):
        a, h = p[0] + run * t, p[2] + rise * t - 0.8
        for o in (-1.1, 1.1):
            s.box(a, o, 0.4 + (h - 0.4) / 2, 0.4, 0.4, h - 0.4, "steel", collide=False)
    s.box(21.5, 0, 4.4, 5, 5, 8, "rust")
    s.box(21.5, 0, 8.45, 5.4, 5.4, 0.3, "darkbrown", collide=False)
    s.kit.check()
    s.kit.m.sphere(2.2, to_blender(s.P(21.5, 0, 8.6)), "sand", scale=(1, 1, 0.5), segments=10, rings=6)
    # log stacks (pyramids of logs), one each end
    for a0, b0, d, n0 in ((-20.5, 0, (0, 1), 5), (19, 11.3, (1, 0), 3)):
        k = 0
        for row in range(n0):
            for i in range(n0 - row):
                o = (i - (n0 - row - 1) / 2) * 2.2
                a, b = (a0 + o, b0) if d == (0, 1) else (a0, b0 + o)
                s.log(a, b, 0.4 + 1.1 + row * 1.9, 1.1, 10 if d == (0, 1) else 7, "wood" if (k % 3) else "brown", d)
                k += 1
        span = n0 * 2.2
        s.coll(a0, b0, 0.4 + n0 * 1.0, span if d == (0, 1) else 7, 10 if d == (0, 1) else span, n0 * 1.9)
    s.done()


def station(kit, l, ctx):
    """A small mountain railway station: chalet booking hall, platform with a canopy on posts, a bench and a blank
    name board, and a short length of track to a buffer stop."""
    s = Site(kit, ctx, l, 10, 15, 120)
    s.plinth(30, 20)
    w, d, top, z1 = 16.0, 9.0, 9.0, 5.0
    B = s.B(-8, -9.5)
    B.box((w, d, z1 - 0.4), (w / 2, d / 2, 0.4 + (z1 - 0.4) / 2), "cream")
    B.box((w, d, top - z1), (w / 2, d / 2, (z1 + top) / 2), "darkbrown")
    B.box((w + 0.6, d + 0.6, 0.8), (w / 2, d / 2, z1), "wood")
    s.coll(0, -5, 0.4 + (top - 0.4) / 2, w, d, top - 0.4)
    F = Face(B, 0, w, d, 0)
    for t in (3.2, 12.8):
        window(F, "f", t, 3.6, 2.6, 3, "darkbrown", "red")
    window(F, "f", 8, 7.2, 3, 2.4, "white")
    window(F, "l", d / 2, 3.6, 2.6, 3, "darkbrown", "red")
    window(F, "r", d / 2, 3.6, 2.6, 3, "darkbrown", "red")
    door_on(F, 8, 0.4, "darkbrown", "darkgreen")
    for t in (4, 12):
        window(F, "b", t, 3.6, 2.6, 3, "darkbrown")
    F.box("b", 8, 0.4, 3.2, 4.4, 0.4, 5.8, "darkbrown")
    F.box("b", 8, 0.5, 3.0, 3.4, 0.4, 5.0, "darkgreen")  # platform door
    H = gable(B, "u", -2, d + 2, -2, w + 2, top, 1.1, "darkgreen", "darkbrown", "wood", ("a0", "a1"), snowy(ctx))
    s.roof_coll(0, -5, top, w + 4, d / 2 + 2, H)
    chimney(B, "u", d / 2 + 3, 12.5, top, H * 0.6, snowy(ctx))
    # platform, canopy
    s.box(0, 2.75, 1.2, 28, 5.5, 1.6, "concrete")
    s.box(0, 5.25, 2.05, 28, 0.6, 0.1, "yellow", collide=False)
    for a in (-12, -4, 4, 12):
        s.box(a, 4.4, 2.0 + 2.8, 0.6, 0.6, 5.6, "darkbrown")
    s.box(0, 4.4, 7.4, 28, 0.6, 0.6, "darkbrown", collide=False)
    C = s.B(0, 0)
    C.wedge((28.6, 6.4, 1.2), (0, 2.6, 8.0), "darkgreen", down="+v")
    s.slab((0, 2.6, 8.0), (0, -6.4, 1.2), 28.6, math.hypot(6.4, 1.2))
    s.box(0, 5.9, 7.3, 28.6, 0.3, 0.9, "cream", collide=False)  # valance
    s.box(-6, 1.2, 2.6, 4, 1.2, 0.3, "wood", collide=False)  # bench
    for o in (-1.6, 1.6):
        s.box(-6 + o, 1.2, 2.25, 0.3, 1.0, 0.5, "charcoal", collide=False)
    s.box(-6, 0.65, 3.2, 4, 0.2, 1.0, "wood", collide=False)
    s.box(6, 4.4, 6.4, 7, 0.3, 1.6, "darkbrown", collide=False)  # name board under the canopy (blank)
    s.box(6, 4.2, 6.4, 6.2, 0.3, 1.0, "cream", collide=False)
    # track to a buffer stop
    s.box(0, 7.5, 0.5, 28, 4.2, 0.3, "stone", collide=False)
    for k in range(14):
        s.box(-13 + k * 2, 7.5, 0.75, 0.8, 3.6, 0.25, "darkbrown", collide=False)
    for o in (-0.8, 0.8):
        s.box(0, 7.5 + o, 1.0, 28, 0.3, 0.35, "steel", collide=False)
    s.box(13.4, 7.5, 1.6, 1.2, 3.8, 2.0, "red")
    s.box(12.7, 7.5, 2.0, 0.3, 3.4, 0.6, "yellow", collide=False)
    s.done()


def chapel(kit, l, ctx):
    """A tiny alpine chapel: white nave under a steep roof, tall windows, a front bell tower with an onion dome,
    spire and gold cross."""
    s = Site(kit, ctx, l, 10, 7.5, 120)
    s.plinth(15, 20)
    w, d, top = 9.0, 12.0, 8.0
    B = s.B(-4.5, -3.5)
    B.box((w, d, top - 0.4), (w / 2, d / 2, 0.4 + (top - 0.4) / 2), "white")
    s.coll(0, 2.5, 0.4 + (top - 0.4) / 2, w, d, top - 0.4)
    F = Face(B, 0, w, d, 0)
    for t in (3.5, 8.5):
        window(F, "l", t, 4.6, 1.8, 4.2, "darkbrown")
        window(F, "r", t, 4.6, 1.8, 4.2, "darkbrown")
    H = gable(B, "v", -1.2, w + 1.2, -0.5, d + 1, top, 1.6, "red", "white", "darkbrown", ("a1",), snowy(ctx))
    s.roof_coll(0, 3.25, top, d + 1.5, w / 2 + 1.2, H, axis="v")
    # tower
    th = 18.0
    T = s.B(-2.75, -9.5)
    T.box((5.5, 6, th - 0.4), (2.75, 3, 0.4 + (th - 0.4) / 2), "white")
    s.coll(0, -6.5, 0.4 + (th - 0.4) / 2, 5.5, 6, th - 0.4)
    FT = Face(T, 0, 5.5, 6, 0)
    door_on(FT, 2.75, 0.4, "darkbrown", "darkbrown")
    window(FT, "f", 2.75, 10.5, 1.4, 2.4, "darkbrown")
    for face, t in (("f", 2.75), ("b", 2.75), ("l", 3), ("r", 3)):
        FT.box(face, t, 0.15, 15.2, 2.0, 0.3, 3.2, "charcoal")  # belfry opening
        FT.box(face, t, 0.3, 13.5, 2.8, 0.6, 0.4, "darkbrown")
    for cu in (0.2, 5.3):
        for cv in (0.2, 5.8):
            T.box((0.6, 0.6, th - 0.4), (cu, cv, 0.4 + (th - 0.4) / 2), "darkbrown")
    T.box((6.3, 6.8, 0.6), (2.75, 3, th + 0.3), "darkbrown")
    s.cyl(0, -6.5, th + 1.35, 2.7, 1.5, "white", seg=8)
    s.kit.check()
    s.kit.m.sphere(2.9, to_blender(s.P(0, -6.5, th + 4.0)), "teal", scale=(1, 1, 1.15), segments=12, rings=8)
    s.cyl(0, -6.5, th + 7.6, 1.6, 1.8, "teal", seg=12)
    s.kit.m.cyl(1.6, 2.4, to_blender(s.P(0, -6.5, th + 9.7)), "teal", segments=12, bevel=0, r2=0.15)
    s.kit.m.sphere(0.45, to_blender(s.P(0, -6.5, th + 11.0)), "gold", segments=8, rings=6)
    s.box(0, -6.5, th + 12.4, 0.3, 0.3, 2.6, "gold", collide=False)
    s.box(0, -6.5, th + 12.9, 1.5, 0.3, 0.3, "gold", collide=False)
    s.box(0, -10.6, 0.5, 3, 2, 0.2, "stone", collide=False)
    s.done()


def cable_car(kit, l, ctx):
    """Cable car station on the slope: machine room, an open bay with the bullwheel and its housing under a snowy
    roof, a gondola at the platform, cables down to a pylon (~45 studs), a second gondola mid-span."""
    x0, _, z0 = l["p"]
    span = 45

    def on_road(px, pz):
        return bool(ctx.index.covering(px, pz, None, 3.0))

    best = None
    for k in range(16):  # cables run downhill
        a = k * math.pi / 8
        px, pz = x0 + math.cos(a) * span, z0 + math.sin(a) * span
        if not on_road(px, pz):
            g = ctx.ground(px, pz)
            if best is None or g < best[0]:
                best = (g, (math.cos(a), math.sin(a)))
    s = Site(kit, ctx, l, 9, 14, 100, u=best[1] if best else None)
    ux, uz = s.u
    for sp in (span, 40, 50, 35, 55):
        px, _, pz = s.P(sp, 0, 0)
        if not on_road(px, pz):
            span = sp
            break
    s.plinth(28, 19)
    snow = snowy(ctx)
    # machine room
    B = s.B(-13, -8)
    B.box((10, 16, 3.6), (5, 8, 0.4 + 1.8), "stone")
    B.box((10, 16, 7), (5, 8, 4 + 3.5), "darkbrown")
    B.box((10.6, 16.6, 0.8), (5, 8, 4), "wood")
    s.coll(-8, 0, 5.4, 10, 16, 10)
    F = Face(B, 0, 10, 16, 0)
    door_on(F, 5, 0.4, "wood", "orange")
    window(F, "f", 5, 8.4, 3, 2.6, "wood", "orange")
    window(F, "b", 5, 8.4, 3, 2.6, "wood", "orange")
    for t in (4, 12):
        window(F, "l", t, 8.4, 3, 2.6, "wood", "orange")
    F.box("l", 8, 0.4, 5.4, 9, 0.4, 2.2, "wood")
    F.box("l", 8, 0.55, 5.4, 8, 0.3, 1.4, "navy")  # blank board
    # platform bay
    s.box(4.5, -3.25, 1.1, 15, 9.5, 1.4, "concrete")
    s.box(4.5, 1.25, 1.85, 15, 0.5, 0.1, "yellow", collide=False)
    for a in (4.5, 12):
        for b in (-8, 8):
            s.box(a, b, 0.4 + 5.3, 1, 1, 10.6, "steel")
    s.box(12, 0, 10.4, 1, 17, 1.2, "steel", collide=False)
    R = s.B(0, 0)
    H = gable(R, "u", -9.5, 9.5, -13.5, 13.5, 11, 0.7, "charcoal", "darkbrown", "wood", ("a0", "a1"), snow)
    s.roof_coll(0, 0, 11, 27, 9.5, H)
    # bullwheel and housing
    s.cyl(4, 0, 9.5, 4.4, 0.4, "red", seg=24)
    s.cyl(4, 0, 9.5, 4.1, 0.7, "steel", seg=24)
    s.cyl(4, 0, 10.6, 4.8, 0.8, "charcoal", seg=24)
    s.cyl(4, 0, 11.3, 0.8, 0.8, "steel", seg=10)
    # pylon
    px, _, pz = s.P(span, 0, 0)
    gp = ctx.ground(px, pz)
    head = max(gp + 14, s.y + 9.5 - 0.35 * span) - s.y  # local height of the cable at the pylon
    foot = gp - s.y - 2
    s.box(span, 0, foot + 2, 4, 4, 2.4, "concrete")
    s.box(span, 0, (foot + 3 + head - 1.2) / 2, 1.8, 1.8, head - 1.2 - foot - 3, "steel")
    for o in (-1, 1):
        s.tube((span, o * 2.5, foot + 3.2), (span, o * 0.6, head - 5), 0.35, "steel", seg=6)
    s.box(span, 0, head - 0.8, 1.6, 11, 1.0, "yellow")
    for o in (-4, 4):
        s.box(span, o, head + 0.1, 3.2, 0.8, 0.8, "charcoal", collide=False)
    s.cyl(span, 0, head - 2, 0.3, 1.4, "taillight")
    # cables and gondolas
    cable = {}
    for o in (-4, 4):
        cable[o] = ((4, o, 9.5), (span, o, head + 0.6))
        s.tube(cable[o][0], cable[o][1], 0.15, "charcoal", seg=6)

    def gondola(a, b, hc, colour):
        s.box(a, b, hc - 1.2, 0.3, 0.3, 2.4, "steel", collide=False)
        s.box(a, b, hc - 0.1, 1.2, 0.6, 0.6, "charcoal", collide=False)  # grip
        ct = hc - 2.4  # cabin top
        s.box(a, b, ct - 2.3, 4.4, 4.0, 4.6, colour, collide=False, bevel=0.4)
        s.box(a, b, ct - 1.8, 4.5, 4.1, 1.8, "tint", collide=False)
        s.box(a, b, ct + 0.1, 3.4, 3.0, 0.4, "white" if snow else "charcoal", collide=False)

    gondola(8.5, 4, 9.5, "red")
    (pa, pb, ph), (qa, _, qh) = cable[-4]
    t = 0.55
    gondola(pa + (qa - pa) * t, pb, ph + (qh - ph) * t, "orange")
    s.done()


def observatory(kit, l, ctx):
    """Summit observatory: white drum and dome with a dark slot, a telescope poking out of it, an entrance annex and
    snow drifts round the base."""
    s = Site(kit, ctx, l, 13, 12, 80)
    s.cyl(0, 0, (s.low - s.y + 0.4) / 2, 11, 0.4 - (s.low - s.y), "stone", collide=True, seg=24)
    s.cyl(0, 0, 0.55, 12.5, 0.3, "white", seg=24)
    s.cyl(0, 0, 0.4 + 4.5, 9, 9, "white", collide=True, seg=24)
    s.cyl(0, 0, 1.4, 9.3, 2.0, "stone", seg=24)
    s.cyl(0, 0, 8.9, 9.4, 0.6, "lightgrey", seg=24)
    s.kit.check()
    s.kit.m.sphere(9.2, to_blender(s.P(0, 0, 9.4)), "white", segments=24, rings=12)
    s.coll(0, 0, 13.5, 12, 12, 8)
    # the slot from the rim over the top, with shutter rails either side
    n = 12
    for i in range(n):
        t0, t1 = math.radians(100 * i / n), math.radians(100 * (i + 1) / n)
        tm = (t0 + t1) / 2
        ln = 9.2 * (t1 - t0) + 0.3
        f = (-math.sin(tm), 0, math.cos(tm))
        for b, wdt, r, col, th in ((0, 3.0, 9.1, "charcoal", 0.6), (-1.9, 0.7, 9.2, "lightgrey", 0.9), (1.9, 0.7, 9.2, "lightgrey", 0.9)):
            c = s.P(math.cos(tm) * r, b, 9.4 + math.sin(tm) * r)
            s.kit.box(c, (wdt, th, ln), (s.u[0] * f[0], f[2], s.u[1] * f[0]), col, collide=False)
    # telescope at 40 degrees out of the slot
    el = math.radians(40)
    d = (math.cos(el), 0, math.sin(el))

    def at(k):
        return (d[0] * k, 0, 9.4 + d[2] * k)

    s.tube(at(0), at(13.5), 1.3, "navy", seg=12)
    s.tube(at(10), at(11), 1.5, "white", seg=12)
    s.tube(at(13.4), at(13.7), 1.1, "tintdark", seg=12)
    s.tube(at(-3), at(0), 1.0, "navy", seg=10)
    # entrance annex on the road side
    s.box(0, -10.5, 0.4 + 3.2, 5.5, 4.4, 6.4, "white")
    s.box(0, -10.5, 6.9, 6.3, 5.2, 0.6, "lightgrey", collide=False)
    s.box(0, -10.5, 7.35, 5.9, 4.8, 0.4, "white", collide=False)  # snow on its roof
    s.box(0, -12.8, 2.6, 2.6, 0.3, 4.4, "navy", collide=False)
    s.box(0, -12.75, 5.4, 3.6, 0.2, 0.6, "lightgrey", collide=False)
    for k in range(4):  # windows round the drum
        a = math.radians(45 + 90 * k)
        c = s.P(math.cos(a) * 9.05, math.sin(a) * 9.05, 5.2)
        fr = (s.u[0] * math.cos(a) + s.v[0] * math.sin(a), 0, s.u[1] * math.cos(a) + s.v[1] * math.sin(a))
        s.kit.box(c, (1.6, 2.4, 0.4), fr, "tintdark", collide=False)
    # snow drifts
    for k in range(9):
        a = math.radians(20 + 40 * k)
        if abs(math.degrees(a) - 270) < 25:
            continue  # keep the annex door clear
        s.kit.m.sphere(2.4 + (k % 3) * 0.6, to_blender(s.P(math.cos(a) * 10.5, math.sin(a) * 10.5, 0.6)), "white", scale=(1.6, 1.2, 0.5), segments=10, rings=6)
    s.done()


PIECES = {
    "Helipad": helipad,
    "Snowmobile shed": snowmobile_shed,
    "Sawmill": sawmill,
    "Pinecrest station": station,
    "Chapel": chapel,
    "Cable car": cable_car,
    "Observatory": observatory,
}
