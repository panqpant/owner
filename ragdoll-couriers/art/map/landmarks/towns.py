"""Town set pieces: Old Town (market hall, church, clock tower), Millbrook (watermill, pub), Suburbs (school, corner
shop) and the Business Park (HQ with a rooftop helipad). Church, clock tower, school and corner shop rebuild the
approved old-city designs (art/assets/landmarks.py church/clock_tower/school, art/assets/world.py shop) at the new
scale. Every piece is drawn in a local frame: a along the street (u), b out of the front toward the road (v), h up
from the pavement height clear_spot gives.
"""

import math

from styles.houses import hull
from world_buildings import Builder
from world_roads import to_blender


class Frame:
    def __init__(self, kit, ctx, x, y, z, ux, uz, vx, vz):
        self.kit, self.ctx, self.x, self.y, self.z = kit, ctx, x, y, z
        self.ux, self.uz, self.vx, self.vz = ux, uz, vx, vz

    def p(self, a, b, h):
        return (self.x + self.ux * a + self.vx * b, self.y + h, self.z + self.uz * a + self.vz * b)

    def rot(self):
        """The same spot with a along the old b (and b along the old -a)."""
        return Frame(self.kit, self.ctx, self.x, self.y, self.z, self.vx, self.vz, -self.ux, -self.uz)

    def box(self, a, b, h, su, sv, sh, col, collide=True, bevel=0.0):
        """Box centred at (a, b, h): su along u, sv along v, sh tall."""
        self.kit.box(self.p(a, b, h), (sv, sh, su), (self.ux, 0, self.uz), col, collide, bevel)

    def cbox(self, a, b, h, su, sv, sh):
        """Collision only."""
        self.kit.boxes.append([round(v, 3) for v in (*self.p(a, b, h), sv, sh, su, self.ux, 0, self.uz)])

    def tilt(self, a, b, h, across, thick, length, da, db, dh, col, collide=False):
        """Box whose length runs along the local direction (da, db, dh) (not straight up); `across` is horizontal."""
        f = (self.ux * da + self.vx * db, dh, self.uz * da + self.vz * db)
        self.kit.box(self.p(a, b, h), (across, thick, length), f, col, collide)

    def cyl(self, a, b, h, r, ht, col, collide=False, seg=16):
        self.kit.cyl(self.p(a, b, h), r, ht, col, collide, seg)

    def disc(self, a, b, h, r, t, axis, col, seg=24):
        """A cylinder lying along u (axis "u") or v (axis "v")."""
        dx, dz = (self.ux, self.uz) if axis == "u" else (self.vx, self.vz)
        c = self.p(a, b, h)
        self.kit.check()
        self.kit.m.tube(to_blender((c[0] - dx * t / 2, c[1], c[2] - dz * t / 2)),
                        to_blender((c[0] + dx * t / 2, c[1], c[2] + dz * t / 2)), r, col, segments=seg)

    def ball(self, a, b, h, r, col):
        self.kit.check()
        self.kit.m.sphere(r, to_blender(self.p(a, b, h)), col, segments=10, rings=6)

    def hull(self, pts, col):
        self.kit.check()
        hull(Builder(self.kit.m, (self.x, self.z), (self.ux, self.uz), (self.vx, self.vz), self.y), pts, col)

    def plinth(self, su, sv, col, top=0.6, ac=0.0, bc=0.0):
        """Foundation from 3 below the lowest ground under the footprint up to `top`."""
        lo = min(self.ctx.ground(*self.xz(ac + sa * su / 2, bc + sb * sv / 2)) for sa in (-1, 0, 1) for sb in (-1, 0, 1))
        bot = min(0.0, lo - self.y) - 3
        self.box(ac, bc, (top + bot) / 2, su, sv, top - bot, col)

    def xz(self, a, b):
        p = self.p(a, b, 0)
        return p[0], p[2]

    # -- facades: face = (axis, plane, sign): ("v", b, +-1) a front/back wall at b, ("u", a, +-1) a side wall at a
    def fb(self, face, t, n, h, st, sn, sh, col, collide=False):
        ax, plane, s = face
        if ax == "v":
            self.box(t, plane + s * n, h, st, sn, sh, col, collide)
        else:
            self.box(plane + s * n, t, h, sn, st, sh, col, collide)

    def window(self, face, t, h, ww, wh, frame="white", glass="tint", sill=True):
        self.fb(face, t, 0.0, h, ww + 0.6, 0.4, wh + 0.6, frame)  # front at 0.2
        self.fb(face, t, 0.1, h, ww, 0.4, wh, glass)  # front at 0.3
        self.fb(face, t, 0.2, h, 0.3, 0.4, wh, frame)  # mullion, front at 0.4
        if sill:
            self.fb(face, t, 0.3, h - wh / 2 - 0.4, ww + 1.0, 0.8, 0.4, frame)

    def door(self, face, t, h0, w, ht, col, frame="white"):
        self.fb(face, t, 0.0, h0 + ht / 2 + 0.15, w + 0.8, 0.4, ht + 0.3, frame)
        self.fb(face, t, 0.1, h0 + ht / 2, w, 0.4, ht, col)
        self.fb(face, t, 0.35, h0 + ht * 0.48, 0.4, 0.3, 0.4, "gold")

    def gable(self, L, span, h, rise, wall, roof, ov=1.0, t=0.8, ac=0.0, bc=0.0, ridge="darkbrown"):
        """Gable roof, ridge along u (length L), eaves at h across `span` (along v): wall-coloured triangles at the
        ends, two roof slabs and a ridge cap, collision as two stacked boxes."""
        pts = []
        for a in (ac - L / 2, ac + L / 2):
            pts += [(a, bc - span / 2, h), (a, bc + span / 2, h), (a, bc, h + rise)]
        self.hull(pts, wall)
        A = math.atan2(rise, span / 2)
        ca, sa = math.cos(A), math.sin(A)
        sl = math.hypot(span / 2, rise) + ov
        for s in (1, -1):
            bm = bc + s * span / 4 + s * ca * ov / 2 + s * sa * (t / 2 + 0.05)
            hm = h + rise / 2 - sa * ov / 2 + ca * (t / 2 + 0.05)
            self.tilt(ac, bm, hm, L + 2 * ov, t, sl, 0, -s * ca, sa, roof)
        self.box(ac, bc, h + rise + t * 0.55, L + 2 * ov + 0.2, 1.1, 1.1, ridge, collide=False)
        self.cbox(ac, bc, h + rise * 0.25, L, span, rise * 0.5)
        self.cbox(ac, bc, h + rise * 0.75, L, span / 2, rise * 0.5)

    def hip(self, L, span, h, rise, roof, ac=0.0, bc=0.0):
        """Hipped roof over L (along u) x span (along v), L >= span."""
        r = (L - span) / 2
        self.hull([(ac + sa * L / 2, bc + sb * span / 2, h) for sa in (1, -1) for sb in (1, -1)]
                  + [(ac - r, bc, h + rise), (ac + r, bc, h + rise)], roof)
        self.cbox(ac, bc, h + rise * 0.25, L, span, rise * 0.5)
        self.cbox(ac, bc, h + rise * 0.75, L / 2, span / 2, rise * 0.5)

    def spire(self, a, b, h0, h1, half, col):
        """Square pyramid."""
        self.hull([(a + sa * half, b + sb * half, h0) for sa in (1, -1) for sb in (1, -1)] + [(a, b, h1)], col)


def place(kit, l, ctx, half_w, half_l, reach=100):
    """Clear spot for a footprint 2*half_w (along v) x 2*half_l (along u) near the plan spot, v turned to face the
    nearest road. Returns the frame and how far it moved off the plan spot."""
    x, y, z = l["p"]
    ux, uz = ctx.grid_dir(x, z)
    vx, vz = -uz, ux
    cx, cy, cz = ctx.clear_spot(x, y, z, ux, uz, vx, vz, half_w, half_l, reach)
    near = min(ctx.index.near(cx, cz, 6), key=lambda rk: math.hypot(rk[0].pts[rk[1]][0] - cx, rk[0].pts[rk[1]][2] - cz), default=None)
    if near:
        rx, _, rz = near[0].pts[near[1]]
        if (rx - cx) * vx + (rz - cz) * vz < 0:
            ux, uz, vx, vz = -ux, -uz, -vx, -vz
    return Frame(kit, ctx, cx, cy, cz, ux, uz, vx, vz), math.hypot(cx - x, cz - z)


def counted(fn):
    """Print each piece's triangles and how far it moved off the plan spot."""

    def run(kit, l, ctx):
        def tris():
            return sum(len(f.verts) - 2 for m in kit.meshes for f in m.bm.faces)

        t0 = tris()
        moved = fn(kit, l, ctx)
        print(f"towns: {l['n']}: {tris() - t0} triangles, moved {moved:.0f} studs off the plan spot")

    return run


# ------------------------------------------------------------------ Old Town


@counted
def market_hall(kit, l, ctx):
    """Open stone arcade with market stalls under a brick upper hall, hipped tile roof, white clock cupola."""
    W, D = 30, 22
    F, moved = place(kit, l, ctx, D / 2 + 1.5, W / 2 + 1.5)
    F.plinth(W + 2, D + 2, "stone")
    ring = [(a, b) for a in (-13.5, -8.1, -2.7, 2.7, 8.1, 13.5) for b in (-9.5, 9.5)] + [(a, b) for a in (-13.5, 13.5) for b in (-3.2, 3.2)]
    for a, b in ring:  # columns with chunky bases and stepped capitals (corbels read as arches from afar)
        F.box(a, b, 4.3, 1.8, 1.8, 7.4, "stone")
        F.box(a, b, 1.1, 2.6, 2.6, 1.0, "stone", collide=False)
        F.box(a, b, 7.2, 2.6, 2.6, 0.6, "cream", collide=False)
        F.box(a, b, 7.75, 3.6, 2.6, 0.5, "cream", collide=False)
    F.box(0, 0, 13, W, D, 10, "brick")  # the upper hall, 8 to 18
    F.box(0, 0, 8.6, W + 0.6, D + 0.6, 1.2, "cream", collide=False)  # string course
    F.box(0, 0, 18.5, W + 1.4, D + 1.4, 1.0, "cream", collide=False)  # cornice
    for s in (1, -1):
        for t in (-10.8, -5.4, 0, 5.4, 10.8):
            F.window(("v", s * D / 2, s), t, 13.5, 2.8, 5.0, "cream")
        for t in (-5.4, 0, 5.4):
            F.window(("u", s * W / 2, s), t, 13.5, 2.8, 5.0, "cream")
    F.hip(W + 2.4, D + 2.4, 19.0, 8.5, "rust")
    # stalls down the middle: counters, striped canopies on posts, produce crates
    for k, a in enumerate((-8.5, 0, 8.5)):
        F.box(a, 0, 2.1, 6, 2.6, 3.0, "wood")
        for i, c in enumerate(("red", "orange", "lime")):
            F.box(a - 1.9 + i * 1.9, 0.3, 3.9, 1.6, 1.4, 0.6, c, collide=False)
        stripe = ("red", "navy", "darkgreen")[k]
        for i in range(6):
            F.box(a - 3.0 + 0.6 + i * 1.2, 0, 6.3, 1.2, 4.0, 0.3, stripe if i % 2 else "white", collide=False)
        for sa in (1, -1):
            for sb in (1, -1):
                F.cyl(a + sa * 2.8, sb * 1.8, 3.6, 0.18, 5.4, "white")
    # cupola: white lantern with a blank navy clock face each side, cornice, teal cap and a gold ball
    F.box(0, 0, 27.5, 6, 6, 9, "white")
    for s in (1, -1):
        for ax in ("u", "v"):
            off = s * 3.0
            a, b = (off, 0) if ax == "u" else (0, off)
            F.disc(a + (s * 0.1 if ax == "u" else 0), b + (s * 0.1 if ax == "v" else 0), 28.5, 2.5, 0.4, ax, "gold")
            F.disc(a + (s * 0.25 if ax == "u" else 0), b + (s * 0.25 if ax == "v" else 0), 28.5, 2.2, 0.4, ax, "navy")
    F.box(0, 0, 32.3, 7.2, 7.2, 0.6, "white", collide=False)
    F.spire(0, 0, 32.6, 37.5, 3.6, "teal")
    F.ball(0, 0, 38.0, 0.7, "gold")
    return moved


@counted
def church(kit, l, ctx):
    """art/assets/landmarks.py church() at 1.3x: stone nave, slate roof, bell tower over the door, steeple, rose
    window, tall round-topped windows."""
    s = 1.3
    w, d, h = 16 * s, 26 * s, 13 * s
    F, moved = place(kit, l, ctx, 17 * s + 1, w / 2 + 1.5)
    F.plinth(w + 2, 34 * s + 1, "stone")
    g = 0.6
    F.box(0, -4 * s, g + h / 2, w, d, h, "stone")
    F.rot().gable(d, w, g + h, 7 * s, "stone", "charcoal", ac=-4 * s, ridge="charcoal")
    tb = 13 * s  # tower over the door
    F.box(0, tb, g + 15 * s, 8 * s, 8 * s, 30 * s, "stone")
    F.box(0, tb, g + 25 * s, 8 * s + 0.6, 8 * s + 0.6, 0.8, "lightgrey", collide=False)
    for ax in ("u", "v"):  # belfry louvres on all four faces
        for sg in (1, -1):
            face = ("v", tb + sg * 4 * s, sg) if ax == "v" else ("u", sg * 4 * s, sg)
            F.fb(face, tb if ax == "u" else 0, 0.1, g + 27.5 * s, 2.6 * s, 0.4, 4 * s, "charcoal")
            F.fb(face, tb if ax == "u" else 0, 0.1, g + 27.5 * s + 2 * s, 2.6 * s, 0.4, 2.6 * s, "charcoal")
    F.spire(0, tb, g + 30 * s, g + 42 * s, 4 * s + 0.3, "charcoal")
    F.box(0, tb, g + 44 * s, 0.5, 0.5, 4 * s, "gold", collide=False)  # cross
    F.box(0, tb, g + 44.8 * s, 2.4 * s, 0.5, 0.5, "gold", collide=False)
    front = tb + 4 * s
    F.disc(0, front + 0.15, g + 21 * s, 2.6 * s, 0.4, "v", "white", seg=28)  # rose window
    F.disc(0, front + 0.3, g + 21 * s, 2.2 * s, 0.4, "v", "purple", seg=28)
    F.door(("v", front, 1), 0, g, 3.6 * s, 7 * s, "darkbrown")
    F.box(0, front + 1.2, g + 0.2, 3.6 * s + 2, 2.4, 0.4, "concrete", collide=False)  # step
    for y in (-13, -7, -1, 5):
        for sg in (1, -1):
            F.fb(("u", sg * w / 2, sg), y * s, 0.1, g + 7 * s, 2.4 * s, 0.4, 6 * s, "tintdark")
            F.disc(sg * (w / 2 + 0.1), y * s, g + 10 * s, 1.2 * s, 0.4, "u", "tintdark", seg=12)
            F.fb(("u", sg * w / 2, sg), y * s, 0.0, g + 6.3 * s, 2.4 * s + 0.6, 0.4, 7.6 * s, "lightgrey")
    return moved


@counted
def clock_tower(kit, l, ctx):
    """art/assets/landmarks.py clock_tower() at 1.8x (about 90 studs tall): stone base, brick shaft with stone
    bands, belfry openings, a stone clock stage with a blank navy face on every side, pinnacles, a copper spire."""
    s = 1.8
    F, moved = place(kit, l, ctx, 9, 9)
    F.plinth(9 * s + 0.6, 9 * s + 0.6, "stone")
    g = 0.6
    F.box(0, 0, g + 1.5, 9 * s, 9 * s, 3.0, "stone")
    top = 33 * s
    F.box(0, 0, (g + 3 + top) / 2, 7 * s, 7 * s, top - g - 3, "brick")
    for z in (10, 20):
        F.box(0, 0, z * s, 7.6 * s, 7.6 * s, 1.4, "stone", collide=False)
    F.box(0, 0, top + 3.5 * s, 8.4 * s, 8.4 * s, 7 * s, "stone")
    F.box(0, 0, top + 7 * s + 0.6, 9.2 * s, 9.2 * s, 1.2, "stone", collide=False)  # cornice
    cs = top + 3.5 * s
    for ax in ("u", "v"):
        for sg in (1, -1):
            o = sg * 4.2 * s
            ab = lambda e: (o + sg * e, 0) if ax == "u" else (0, o + sg * e)  # noqa: E731
            F.disc(*ab(0.15), cs, 2.85 * s, 0.4, ax, "gold", seg=28)
            F.disc(*ab(0.3), cs, 2.55 * s, 0.4, ax, "navy", seg=28)
            face = ("u", sg * 3.5 * s, sg) if ax == "u" else ("v", sg * 3.5 * s, sg)
            F.fb(face, 0, 0.1, 27 * s, 2 * s, 0.4, 4 * s, "charcoal")  # belfry openings
    st = top + 7 * s + 1.2
    for sa in (1, -1):  # corner pinnacles
        for sb in (1, -1):
            F.box(sa * 3.8 * s, sb * 3.8 * s, st + 1.5, 1.8, 1.8, 3.0, "stone", collide=False)
            F.spire(sa * 3.8 * s, sb * 3.8 * s, st + 3.0, st + 5.5, 1.0, "gold")
    F.spire(0, 0, st, st + 16, 3.9 * s, "darkgreen")
    F.ball(0, 0, st + 16.6, 1.1, "gold")
    F.cbox(0, 0, st + 4, 5 * s, 5 * s, 8)
    F.door(("v", 3.5 * s, 1), 0, g + 3, 2.8 * s, 5.4 * s, "darkbrown")
    return moved


# ------------------------------------------------------------------ Millbrook


def _shore(ctx, x, z):
    """(direction to the water, last dry point, first wet point) nearest the plan spot, or None."""
    wet0 = ctx.water(x, z) is not None

    def find(want_wet):
        for r in range(4, 240, 4):
            for k in range(36):
                a = math.radians(k * 10)
                px, pz = x + r * math.cos(a), z + r * math.sin(a)
                if (ctx.water(px, pz) is not None) == want_wet:
                    return px, pz
        return None

    q = find(not wet0)
    if q is None:
        return None
    dx, dz = q[0] - x, q[1] - z
    ln = math.hypot(dx, dz)
    dx, dz = dx / ln, dz / ln
    if wet0:  # standing in the water: walk from the dry point back out toward it
        dx, dz = -dx, -dz
        x, z = q
    px, pz = x, z
    for _ in range(200):
        nx, nz = px + dx * 2, pz + dz * 2
        if ctx.water(nx, nz) is not None:
            return (dx, dz), (px, pz), (nx, nz)
        px, pz = nx, nz
    return None


@counted
def watermill(kit, l, ctx):
    """Stone mill with a tile roof, big wooden waterwheel on the water side, a millrace down to the river and a
    wooden flume over the wheel."""
    W, D, R, WW = 22, 16, 9.0, 4.0
    x, y, z = l["p"]
    sh = _shore(ctx, x, z)
    bm = -3.0  # the mill body sits back from the footprint centre; the wheel fills the front
    if sh:
        (dx, dz), (sx, sz), (wx, wz) = sh
        ux, uz, vx, vz = -dz, dx, dx, dz
        F = None
        for k in range(8):  # back off from the shore until the body is dry and clear
            tx, tz = sx - dx * (11 + 6 * k), sz - dz * (11 + 6 * k)
            cx, cy, cz = ctx.clear_spot(tx, y, tz, ux, uz, vx, vz, 11, W / 2 + 1, 40)
            Fk = Frame(kit, ctx, cx, cy, cz, ux, uz, vx, vz)
            if all(ctx.water(*Fk.xz(a, b)) is None for a in (-W / 2, 0, W / 2) for b in (-11, bm, bm + D / 2)):
                F = Fk
                break
        F = F or Fk
        wy = ctx.water(wx, wz)
    else:
        F, _ = place(kit, l, ctx, 11, W / 2 + 1)
        wx, wz = F.xz(0, 30)
        wy = F.y - 4
    moved = math.hypot(F.x - x, F.z - z)
    print(f"towns: watermill water at {wy:.1f}, mill floor {F.y:.1f}, shore {math.hypot(wx - F.x, wz - F.z):.0f} studs out")
    g = 0.6
    F.plinth(W + 1, D + 1, "stone", bc=bm)
    F.box(0, bm, g + 7, W, D, 14, "stone")
    F.box(0, bm, g + 7.3, W + 0.4, D + 0.4, 0.8, "lightgrey", collide=False)
    F.gable(W, D, g + 14, 7.5, "cream", "rust", bc=bm)
    F.box(-6, bm - 3, g + 24, 2.6, 2.6, 8, "brick")  # chimney
    F.box(-6, bm - 3, g + 28.2, 3.2, 3.2, 0.6, "charcoal", collide=False)
    fr, bk = ("v", bm + D / 2, 1), ("v", bm - D / 2, -1)
    for t in (-7, 0, 7):
        F.window(bk, t, g + 4.5, 2.4, 3.0, "white")
        F.window(bk, t, g + 11, 2.4, 3.0, "white")
    for t in (5.5,):
        F.window(fr, t, g + 4.5, 2.4, 3.0, "white")
    for t in (-1, 5.5):
        F.window(fr, t, g + 11, 2.4, 3.0, "white")
    for sg in (1, -1):
        F.window(("u", sg * W / 2, sg), bm, g + 11, 2.4, 3.0, "white")
    F.door(("u", W / 2, 1), bm - 2, g, 5.0, 7.0, "wood")  # sack doors on the side
    F.fb(("u", W / 2, 1), bm - 2, 0.5, g + 16.5, 0.8, 5.0, 0.8, "darkbrown")  # hoist beam
    F.fb(("u", W / 2, 1), bm - 2, 4.6, g + 15.0, 0.1, 0.1, 3.0, "brown")
    F.ball(W / 2 + 4.6, bm - 2, g + 12.6, 0.9, "tan")
    # the wheel: centred off the water-side wall, dipping into the water if it is close enough below
    wa, wb = -2.0, bm + D / 2 + 1.0 + WW / 2
    hc = max(wy - F.y + R - 2.0, R - 1.0)
    for e in (-WW / 2, WW / 2):  # two rims of 16 segments and 8 spokes each
        for i in range(16):
            th = math.radians(11.25 + 22.5 * i)
            ca, sa = math.cos(th), math.sin(th)
            F.tilt(wa + ca * (R - 0.5), wb + e, hc + sa * (R - 0.5), 0.7, 1.0, 2 * math.pi * R / 16 + 0.3, -sa, 0, ca, "darkbrown")
        for i in range(4):
            th = math.radians(22.5 + 45 * i)
            F.tilt(wa, wb + e, hc, 0.6, 0.8, 2 * R - 1, math.cos(th), 0, math.sin(th), "wood")
    for i in range(16):  # paddles between the rims, poking out past them
        th = math.radians(11.25 + 22.5 * i)
        ca, sa = math.cos(th), math.sin(th)
        F.tilt(wa + ca * (R + 0.1), wb, hc + sa * (R + 0.1), WW + 0.6, 0.5, 2.6, ca, 0, sa, "wood")
    F.disc(wa, wb, hc, 1.6, WW + 1.2, "v", "charcoal", seg=12)  # hub
    F.disc(wa, (bm + D / 2 + wb) / 2, hc, 0.6, wb - bm - D / 2, "v", "steel", seg=8)  # axle into the wall
    F.cbox(wa, wb, hc, 2 * R * 0.85, WW, 2 * R * 0.85)
    # flume: a wooden trough on two posts carrying water over the top of the wheel
    ft = hc + R + 2.0
    F.box(wa - 6, wb, ft, 16, WW + 1, 1.2, "wood", collide=False)
    F.box(wa - 6, wb, ft + 0.45, 15.4, WW - 0.2, 0.4, "water", collide=False)
    F.box(wa - 13, wb, (ft - 0.6 + min(0.0, hc - R)) / 2, 1.0, 1.0, ft - 0.6 - min(0.0, hc - R), "darkbrown")
    # millrace: a stone-lined channel of water from under the wheel down to the river
    gx, gz = F.xz(wa, wb)
    run = math.hypot(wx - gx, wz - gz)
    if run > 2:
        ddx, ddz = (wx - gx) / run, (wz - gz) / run
        lo, hi = wy - F.y - 0.5, hc - R + 0.4
        da = ddx * F.ux + ddz * F.uz
        db = ddx * F.vx + ddz * F.vz
        L = run + 3
        dh = (lo - hi) / L
        ma, mb = wa + da * run / 2, wb + db * run / 2
        F.tilt(ma, mb, (hi + lo) / 2 - 0.3, WW + 1.5, 0.6, L, da, db, dh, "water")
        for sg in (1, -1):
            oa, ob = -db * sg * (WW / 2 + 1.3), da * sg * (WW / 2 + 1.3)
            F.tilt(ma + oa, mb + ob, (hi + lo) / 2 + 0.2, 1.0, 2.6, L, da, db, dh, "stone")
    return moved


@counted
def pub(kit, l, ctx):
    """Village pub: whitewashed ground floor, jettied timber-framed upper floor, slate roof, hanging sign board,
    picnic benches out front."""
    W, D = 20, 12
    F, moved = place(kit, l, ctx, 9.5, W / 2 + 1)
    bb = -3.5  # building centre; the terrace runs from 2.5 to 9.5
    F.plinth(W + 1.4, 19.5, "stone", bc=-0.25)
    g = 0.6
    F.box(0, bb, g + 4, W, D, 8, "white")
    F.box(0, bb, g + 0.6, W + 0.4, D + 0.4, 1.2, "darkbrown", collide=False)
    jt = 0.8  # jetty: the upper floor oversails the front
    up0, up1 = g + 8, g + 15
    F.box(0, bb + jt / 2, (up0 + up1) / 2, W + 0.6, D + jt, up1 - up0, "cream")
    F.box(0, bb + jt / 2, up0 + 0.3, W + 1.0, D + jt + 0.4, 0.6, "darkbrown", collide=False)  # bressumer
    fb_ = bb + D / 2 + jt
    for t in (-W / 2 + 0.3, -5, 0, 5, W / 2 - 0.3):  # timber posts and a rail
        F.fb(("v", fb_, 1), t, 0.1, (up0 + up1) / 2, 0.8, 0.4, up1 - up0, "darkbrown")
    F.fb(("v", fb_, 1), 0, 0.1, up1 - 0.4, W, 0.4, 0.8, "darkbrown")
    for t in (-7.5, 7.5, -2.5, 2.5):  # braces
        F.tilt(t, fb_ + 0.3, (up0 + up1) / 2 - 1.2, 0.6, 0.4, 4.2, 1 if t in (-7.5, 2.5) else -1, 0, 0.9, "darkbrown")
    for sg in (1, -1):
        for t in (bb - 4, bb + 4):
            F.fb(("u", sg * (W / 2 + 0.3), sg), t, 0.0, (up0 + up1) / 2, 0.8, 0.4, up1 - up0, "darkbrown")
    F.gable(W + 0.6, D + jt, up1, 6.5, "cream", "charcoal", bc=bb + jt / 2)
    F.box(-W / 2 + 2, bb - 2, up1 + 6, 2.6, 2.6, 7, "brick")  # chimney
    F.box(-W / 2 + 2, bb - 2, up1 + 9.7, 3.2, 3.2, 0.6, "charcoal", collide=False)
    fr = ("v", bb + D / 2, 1)
    F.door(fr, 0, g, 3.6, 6.6, "darkgreen")
    for t in (-6, 6):
        F.window(fr, t, g + 4.0, 4.2, 3.2, "white")
        F.box(t, bb + D / 2 + 0.6, g + 1.8, 4.4, 1.0, 0.8, "darkgreen", collide=False)  # window boxes
        for k in (-1.4, 0, 1.4):
            F.ball(t + k, bb + D / 2 + 0.7, g + 2.5, 0.45, "red" if k else "yellow")
    for t in (-6, 0, 6):
        F.window(("v", fb_, 1), t, up0 + 3.6, 2.6, 2.8, "white")
        F.window(("v", bb - D / 2, -1), t, g + 4.0, 2.6, 2.8, "white")
    for t in (-2.2, 2.2):  # lamps by the door
        F.box(t, bb + D / 2 + 0.5, g + 7.2, 0.8, 0.8, 1.2, "headlight", collide=False)
    # hanging sign: bracket off the front corner, a blank board in a gold frame
    sa = W / 2 - 1.5
    F.box(sa, fb_ + 2.0, up0 + 1.5, 0.5, 4.4, 0.5, "black", collide=False)
    F.box(sa, fb_ + 3.6, up0 - 0.4, 3.4, 0.3, 4.2, "gold", collide=False)
    F.box(sa, fb_ + 3.6, up0 - 0.4, 2.8, 0.5, 3.6, "darkgreen", collide=False)
    for e in (-1.2, 1.2):
        F.box(sa, fb_ + 3.6 + e, up0 + 1.3, 0.1, 0.1, 0.7, "black", collide=False)
    # picnic benches on the terrace
    for t in (-5.5, 5.5):
        F.box(t, 6.0, g + 2.6, 5.4, 2.6, 0.4, "wood")
        for e in (-2.3, 2.3):
            F.box(t, 6.0 + e, g + 1.5, 5.4, 1.0, 0.3, "wood", collide=False)
        for e in (-2.0, 2.0):
            F.box(t + e, 6.0, g + 1.2, 0.4, 5.0, 0.4, "darkbrown", collide=False)
            F.box(t + e, 6.0, g + 1.9, 0.4, 0.4, 1.4, "darkbrown", collide=False)
    return moved


# ------------------------------------------------------------------ Suburbs


@counted
def school(kit, l, ctx):
    """art/assets/landmarks.py school() at 1.45x: two storeys, white cornice, brick clock gable with a blank face,
    flag pole, and a fenced tarmac playground in front with hopscotch, swings and a slide tower."""
    s = 1.45
    w, d, h = 36 * s, 16 * s, 15 * s
    yard = 14 * s
    off = -yard / 2  # building centre, so building plus yard centre on the footprint
    F, moved = place(kit, l, ctx, (d + yard) / 2 + 0.5, w / 2 + 1, reach=140)
    g = 0.6
    F.plinth(w + 2, d + yard + 1, "concrete")
    F.box(0, off, g + h / 2, w, d, h, "yellow")
    F.box(0, off, g + h + 0.6, w + 1.4, d + 1.4, 1.2, "white", collide=False)
    F.box(0, off, g + 0.5, w + 0.4, d + 0.4, 1.0, "brick", collide=False)
    F.box(0, off, g + h + 2.4 * s, 10 * s, d + 2, 4 * s, "brick")  # clock gable
    fb_ = off + d / 2
    F.disc(0, fb_ + 1.0 + 0.15, g + h + 2.5 * s, 1.8 * s + 0.3, 0.4, "v", "navy", seg=24)
    F.disc(0, fb_ + 1.0 + 0.3, g + h + 2.5 * s, 1.8 * s, 0.4, "v", "white", seg=24)
    F.door(("v", fb_, 1), 0, g, 5 * s, 6 * s, "blue")
    for z in (4.2, 11):
        xs = (-14, -9, 9, 14) if z < 5 else (-14, -9, -4, 4, 9, 14)
        for x in xs:
            F.window(("v", fb_, 1), x * s, g + z * s, 3.2 * s, 3.0 * s, "white")
        for x in (-14, -9, -4, 4, 9, 14):
            F.window(("v", off - d / 2, -1), x * s, g + z * s, 3.2 * s, 3.0 * s, "white", sill=False)
        for sg in (1, -1):
            for t in (off - 3.5, off + 3.5):
                F.window(("u", sg * w / 2, sg), t, g + z * s, 3.2 * s, 3.0 * s, "white", sill=False)
    # playground: tarmac, hopscotch, fence round the yard with a gate gap in the front
    y0, y1 = fb_ + 1.6, fb_ + yard
    F.box(0, (y0 + y1) / 2, g + 0.1, w - 2, y1 - y0 - 0.6, 0.2, "asphalt", collide=False)
    for k in range(5):
        F.box(-8 * s, y0 + 3 + k * 2.6, g + 0.25, 2.2, 2.2, 0.1, "yellow", collide=False)
    F.box(4 * s, (y0 + y1) / 2, g + 0.25, 0.4, 10, 0.1, "white", collide=False)  # a painted court line
    fy = y1 + 0.2
    fh = 2.4 * s
    for x in range(-18, 19, 3):
        if abs(x) >= 3:
            F.box(x * s, fy, g + fh / 2, 0.4, 0.4, fh, "green", collide=False)
    for sg in (1, -1):
        F.box(sg * (w / 2 + 6) / 2, fy, g + fh - 0.4, w / 2 - 6 + 0.4, 0.3, 0.4, "green", collide=False)
        F.box(sg * (w / 2 + 6) / 2, fy, g + fh / 2, w / 2 - 6, 0.25, fh, "green", collide=False)
        F.cbox(sg * (w / 2 + 6) / 2, fy, g + fh / 2, w / 2 - 6, 0.6, fh)
        fx = sg * (w / 2 - 0.4)
        for k in range(4):
            F.box(fx, fb_ + 2 + k * (yard - 2) / 3, g + fh / 2, 0.4, 0.4, fh, "green", collide=False)
        F.box(fx, (fb_ + fy) / 2 + 0.5, g + fh / 2, 0.25, fy - fb_ - 1, fh, "green")
        F.box(fx, (fb_ + fy) / 2 + 0.5, g + fh - 0.4, 0.3, fy - fb_ - 1 + 0.4, 0.4, "green", collide=False)
    for sg in (1, -1):  # gate posts
        F.box(sg * 6 * s / 2, fy, g + fh / 2 + 0.4, 0.8, 0.8, fh + 0.8, "white", collide=False)
    # swings (left of the gate) and a slide tower (right)
    sx, sy = -19, y0 + 9
    for e in (-4, 4):
        F.tilt(sx + e, sy - 1.6, g + 4, 0.5, 0.5, 8.4, 0, 0.35, 1, "red")
        F.tilt(sx + e, sy + 1.6, g + 4, 0.5, 0.5, 8.4, 0, -0.35, 1, "red")
    F.box(sx, sy, g + 8.1, 8.6, 0.6, 0.6, "red", collide=False)
    for e in (-1.8, 1.8):
        F.box(sx + e, sy, g + 2.2, 1.8, 0.9, 0.3, "yellow", collide=False)
        F.box(sx + e, sy, g + 5.2, 0.1, 0.1, 5.6, "steel", collide=False)
    tx, ty = 19, y0 + 8
    for sa in (1, -1):
        for sb in (1, -1):
            F.box(tx + sa * 2.2, ty + sb * 2.2, g + 4.2, 0.5, 0.5, 8.4, "blue", collide=False)
    F.box(tx, ty, g + 5.2, 5.4, 5.4, 0.5, "wood")
    F.spire(tx, ty, g + 8.4, g + 11, 3.2, "red")
    F.tilt(tx - 6, ty, g + 2.8, 2.6, 0.4, 9.6, -1, 0, -0.6, "yellow")
    F.cbox(tx, ty, g + 2.7, 5.4, 5.4, 5)
    # flag pole on the corner of the yard
    F.cyl(w / 2 - 4, y1 - 3, g + 9, 0.3, 18, "steel", collide=True, seg=8)
    F.box(w / 2 - 4 - 1.8, y1 - 3, g + 16.2, 3.4, 0.15, 2.2, "red", collide=False)
    return moved


@counted
def corner_shop(kit, l, ctx):
    """art/assets/world.py shop() at 1.15x with a deeper awning: sky-blue walls, big red-and-white striped awning,
    a blank navy sign board, produce crates out front."""
    s = 1.15
    w, d, h = 16 * s, 12 * s, 14 * s
    F, moved = place(kit, l, ctx, 10, w / 2 + 1)
    bb = 3.8 - d / 2  # building centre: front wall at b = 3.8 leaves 6 for the awning
    g = 0.6
    F.plinth(w + 1, 20, "stone")
    F.box(0, bb, g + h / 2, w, d, h, "skyblue")
    F.box(0, bb, g + h + 0.4, w + 0.8, d + 0.8, 0.8, "white", collide=False)
    F.box(0, bb, g + h + 1.3, w + 0.2, d + 0.2, 1.0, "skyblue", collide=False)  # parapet
    F.box(0, bb, g + h + 1.85, w + 0.6, d + 0.6, 0.3, "white", collide=False)
    fr = ("v", 3.8, 1)
    F.fb(fr, -1.5 * s, 0.0, g + 3.8 * s, (w - 2 * s), 0.4, 6.2 * s, "white")  # shop window
    F.fb(fr, -3.2 * s, 0.1, g + 3.8 * s, 6.5 * s, 0.4, 5.4 * s, "tint")
    F.door(fr, 4.5 * s, g, 3.0 * s, 6.2 * s, "tintdark")
    # big awning: 8 stripes sloping out over the pavement, a valance on the front edge
    A, dep = math.radians(24), 6.0
    for i in range(8):
        t = -w / 2 + 0.2 + (w - 0.4) / 16 + i * (w - 0.4) / 8
        c = "red" if i % 2 == 0 else "white"
        F.tilt(t, 3.8 + dep * math.cos(A) / 2 + 0.3, g + 8.8 * s - dep * math.sin(A) / 2, (w - 0.4) / 8, 0.3, dep, 0, -math.cos(A), math.sin(A), c)
        F.box(t, 3.8 + dep * math.cos(A) + 0.35, g + 8.8 * s - dep * math.sin(A) - 0.5, (w - 0.4) / 8, 0.2, 1.0, c, collide=False)
    F.cbox(0, 3.8 + dep * math.cos(A) / 2, g + 8.8 * s - dep * math.sin(A) / 2, w, dep * math.cos(A), 1.0)
    F.fb(fr, 0, 0.1, g + 10.4 * s, w - 3 * s, 0.5, 2.6 * s, "navy")  # blank sign board
    F.fb(fr, 0, 0.0, g + 10.4 * s, w - 3 * s + 0.6, 0.4, 2.6 * s + 0.6, "white")
    for x in (-4.5, 0, 4.5):
        F.window(fr, x * s, g + 12.3 * s, 2.2 * s, 1.5 * s, "white")
        F.window(("v", bb - d / 2, -1), x * s, g + 12.3 * s, 2.2 * s, 1.6 * s, "white", sill=False)
        F.window(("v", bb - d / 2, -1), x * s, g + 4.5 * s, 2.2 * s, 2.4 * s, "white", sill=False)
    for sg in (1, -1):
        F.window(("u", sg * w / 2, sg), bb, g + 12.3 * s, 2.2 * s, 1.6 * s, "white", sill=False)
    # produce stand under the awning and a bin
    F.box(-5, 5.6, g + 1.4, 7, 2.4, 2.8, "wood")
    for i, c in enumerate(("red", "orange", "lime", "yellow")):
        F.box(-7.4 + i * 1.6, 5.6, g + 3.0, 1.4, 2.0, 0.6, c, collide=False)
    F.cyl(5.5, 6.5, g + 1.6, 0.9, 3.2, "darkgreen", collide=True, seg=10)
    return moved


# ------------------------------------------------------------------ Business Park


@counted
def hq_helipad(kit, l, ctx):
    """A three-storey glass HQ pavilion (white floor bands, an orange accent line, mullions), an outside steel stair
    up the back, a canopy over the door, and a raised steel helipad deck on the roof: flat, collidable, H marking."""
    W = 30
    F, moved = place(kit, l, ctx, 18.5, W / 2 + 1.5, reach=120)
    g = 0.6
    F.plinth(W + 3, 37, "concrete", bc=-1.5)
    top = g + 30
    F.box(0, 0, (g + top) / 2, W - 1.2, W - 1.2, top - g, "tintdark")
    for f in (g + 10, g + 20):
        F.box(0, 0, f, W + 0.4, W + 0.4, 1.4, "white", collide=False)
        F.box(0, 0, f - 0.9, W + 0.6, W + 0.6, 0.4, "orange", collide=False)
    for sa in (1, -1):
        for sb in (1, -1):
            F.box(sa * (W / 2 - 0.8), sb * (W / 2 - 0.8), (g + top) / 2, 1.8, 1.8, top - g, "white", collide=False)
    for sg in (1, -1):
        for t in (-9.6, -4.8, 0, 4.8, 9.6):
            F.box(t, sg * (W / 2 - 0.3), (g + top) / 2, 0.5, 0.4, top - g, "white", collide=False)
            F.box(sg * (W / 2 - 0.3), t, (g + top) / 2, 0.4, 0.5, top - g, "white", collide=False)
    F.box(0, 0, top + 0.7, W + 1.2, W + 1.2, 1.4, "white")  # roof slab
    # entrance canopy and blank sign
    F.box(0, W / 2 + 2.5, g + 8.4, 14, 5.2, 0.8, "orange", collide=False)
    F.cbox(0, W / 2 + 2.5, g + 8.4, 14, 5.2, 0.8)
    for sa in (1, -1):
        F.cyl(sa * 6.4, W / 2 + 4.4, g + 4, 0.3, 8, "white", seg=8)
    F.box(0, W / 2 + 5.2, g + 8.4, 14, 0.4, 2.0, "white", collide=False)
    F.box(0, W / 2 + 5.45, g + 8.4, 11, 0.4, 1.4, "charcoal", collide=False)
    F.box(0, W / 2 + 0.1, g + 3.8, 6, 0.4, 6.4, "tint", collide=False)  # glass doors
    # outside stair up the back: three flights and landings, steel
    sb = -W / 2 - 2.6
    for k in range(3):
        h0, h1 = g + 10 * k, g + 10 * (k + 1)
        dirn = 1 if k % 2 == 0 else -1
        a0, a1 = -dirn * 8, dirn * 8
        F.tilt((a0 + a1) / 2, sb, (h0 + h1) / 2, 3.6, 0.5, math.hypot(16, 10), dirn, 0, 10 / 16, "steel", collide=True)
        F.box(a1 + dirn * 2.4, sb, h1 - 0.25, 4.8, 3.6, 0.5, "steel")
        F.box(a1 + dirn * 2.4, sb - 1.9, h1 + 1.2, 4.8, 0.2, 2.4, "orange", collide=False)
        F.cyl(a1 + dirn * 4.4, sb - 1.4, (g + h1) / 2, 0.3, h1 - g, "steel", seg=8)
    # helipad deck on legs above the roof
    dk = top + 1.4 + 2.0
    for sa in (-9, 0, 9):
        for sb_ in (-9, 0, 9):
            F.cyl(sa, sb_, (top + 1.4 + dk) / 2, 0.6, dk - top - 1.4, "steel", seg=8)
    F.box(0, 0, dk + 0.4, 27, 27, 0.8, "charcoal")
    for sg in (1, -1):  # yellow edge lip
        F.box(0, sg * 13.6, dk + 0.45, 27.6, 0.6, 0.9, "yellow", collide=False)
        F.box(sg * 13.6, 0, dk + 0.45, 0.6, 26.6, 0.9, "yellow", collide=False)
    F.cyl(0, 0, dk + 0.9, 11.5, 0.2, "yellow", seg=28)
    F.cyl(0, 0, dk + 0.95, 10.5, 0.3, "charcoal", seg=28)
    for o in (-3.2, 3.2):
        F.box(o, 0, dk + 1.15, 1.6, 9, 0.2, "white", collide=False)
    F.box(0, 0, dk + 1.15, 4.8, 1.6, 0.2, "white", collide=False)
    for sa in (1, -1):
        for sb_ in (1, -1):
            F.box(sa * 12.8, sb_ * 12.8, dk + 1.3, 0.9, 0.9, 0.9, "taillight", collide=False)
    # windsock on the roof corner
    F.cyl(-W / 2 + 1.5, W / 2 - 1.5, top + 1.4 + 4, 0.25, 8, "steel", seg=8)
    for k, (r, c) in enumerate(((0.8, "orange"), (0.65, "white"), (0.5, "orange"))):
        F.disc(-W / 2 + 1.5 + 1.0 + k * 1.6, W / 2 - 1.5, top + 1.4 + 7.4, r, 1.6, "u", c, seg=10)
    return moved


PIECES = {
    "Market hall": market_hall,
    "Church": church,
    "Clock tower": clock_tower,
    "Watermill": watermill,
    "Pub": pub,
    "School": school,
    "Corner shop": corner_shop,
    "HQ helipad": hq_helipad,
}
