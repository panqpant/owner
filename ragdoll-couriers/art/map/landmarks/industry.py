"""Industrial, Port City, Dust Creek and Beach set pieces: tower and gantry cranes, the recycling plant, the factory
chimney, a chrome roadside diner, a wooden water tower, the seaside pier and the rollercoaster.

Every piece works in a local frame F: u along the nearest street, v across it (toward the road where it matters),
h up from the piece's base. Cranes rebuild art/assets/world.py tower_crane() and art/assets/landmarks.py
gantry_crane() at the new scale."""

import math

from world_roads import to_blender


class F:
    """Local frame: u along (ux, uz), v across, h up from y."""

    def __init__(self, x, y, z, ux, uz, flip=1):
        self.x, self.y, self.z, self.ux, self.uz = x, y, z, ux, uz
        self.vx, self.vz = -uz * flip, ux * flip

    def p(self, u, v, h=0.0):
        return (self.x + self.ux * u + self.vx * v, self.y + h, self.z + self.uz * u + self.vz * v)

    def box(self, kit, u, v, h, lu, lv, lh, col, collide=True, bevel=0.0):
        """Box centred at (u, v, h): lu along u, lv along v, lh tall."""
        kit.box(self.p(u, v, h), (lv, lh, lu), (self.ux, 0, self.uz), col, collide, bevel)

    def slab(self, kit, u, v, h, lu, lv, lh, col, pitch, along_v=False, collide=False):
        """Box tilted `pitch` degrees, its length (lu, or lv when along_v) running uphill."""
        c, s = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
        if along_v:
            kit.box(self.p(u, v, h), (lu, lh, lv), (self.vx * c, s, self.vz * c), col, collide)
        else:
            kit.box(self.p(u, v, h), (lv, lh, lu), (self.ux * c, s, self.uz * c), col, collide)

    def cyl(self, kit, u, v, h, r, height, col, collide=False, seg=16, r2=None):
        """Upright cylinder centred at (u, v, h); r2 makes a cone (r at the bottom, r2 at the top)."""
        if r2 is None:
            kit.cyl(self.p(u, v, h), r, height, col, collide, seg)
        else:
            kit.check()
            kit.m.cyl(r, height, to_blender(self.p(u, v, h)), col, segments=seg, bevel=0, r2=r2)

    def tube(self, kit, a, b, r, col, seg=6):
        kit.check()
        kit.m.tube(to_blender(self.p(*a)), to_blender(self.p(*b)), r, col, segments=seg)


def road_side(ctx, x, z, vx, vz):
    """+1 if the nearest road lies on the +v side of (x, z), else -1."""
    best = None
    for r, k in ctx.index.near(x, z, 6):
        px, _, pz = r.pts[k]
        d = (px - x) ** 2 + (pz - z) ** 2
        if best is None or d < best[0]:
            best = (d, px, pz)
    if best is None:
        return 1
    return 1 if (best[1] - x) * vx + (best[2] - z) * vz > 0 else -1


def shore(ctx, x, z, reach=260):
    """Nearest water from (x, z): (water point, direction toward the water)."""
    best = None
    for a in range(0, 360, 10):
        dx, dz = math.cos(math.radians(a)), math.sin(math.radians(a))
        for d in range(0, reach, 3):
            if ctx.water(x + dx * d, z + dz * d) is not None:
                if best is None or d < best[0]:
                    best = (d, dx, dz)
                break
    if best is None:
        return None
    d, dx, dz = best
    return (x + dx * d, z + dz * d), (dx, dz)


def placed(ctx, l, half_w, half_l, reach=100):
    """Plan spot moved clear of roads and buildings: (x, y, z, ux, uz)."""
    x, y, z = l["p"]
    ux, uz = ctx.grid_dir(x, z)
    x2, y2, z2 = ctx.clear_spot(x, y, z, ux, uz, -uz, ux, half_w, half_l, reach)
    print(f"  {l['n']}: moved {math.hypot(x2 - x, z2 - z):.0f} studs off the plan spot")
    return x2, y2, z2, ux, uz


def plinth(f, kit, lu, lv, col="concrete", top=0.4):
    """Foundation slab whose top is at h = top, going 3 studs into the ground."""
    f.box(kit, 0, 0, (top - 3) / 2, lu, lv, top + 3, col)


# ------------------------------------------------------------------ cranes


def tower_crane(kit, l, ctx):
    """tower_crane() at 1.5x: a 90-stud lattice mast, jib out over the yard (away from the road), a parcel on the hook."""
    x, y, z, ux, uz = placed(ctx, l, 7, 7)
    side = road_side(ctx, x, z, -uz, ux)
    f = F(x, y, z, ux, uz, -side)  # +v points away from the road: the jib swings over the yard
    H, J, C, s = 90, 58, 20, 3.3
    plinth(f, kit, 14, 14, "concrete", 1.2)
    f.box(kit, 0, 0, 2.2, 10, 10, 2, "charcoal", collide=False)
    kit.boxes.append([round(v, 3) for v in (*f.p(0, 0, H / 2), 2 * s + 1, H, 2 * s + 1, ux, 0, uz)])
    corners = [(-s, -s), (s, -s), (s, s), (-s, s)]
    for a, b in corners:
        f.tube(kit, (a, b, 3), (a, b, H), 0.4, "yellow", 8)
    for k, hh in enumerate(range(3, H - 5, 6)):  # lattice braces, zigzag up each face
        for i in range(4):
            a, b = corners[i], corners[(i + 1) % 4]
            if k % 2:
                a, b = b, a
            f.tube(kit, (a[0], a[1], hh), (b[0], b[1], hh + 6), 0.16, "yellow", 4)
    f.box(kit, 0, 0, H + 0.5, 9, 9, 1, "yellow", collide=False)  # slewing ring
    f.cyl(kit, 0, 0, H + 1.6, 3.2, 1.2, "charcoal", seg=12)
    f.box(kit, -6.9, 2.5, H - 2.5, 6, 6, 5.5, "white", collide=False)  # cab, glass toward the jib
    f.box(kit, -6.9, 5.55, H - 2.2, 5, 0.2, 3, "tintdark", collide=False)
    f.box(kit, -9.95, 2.5, H - 2.2, 0.2, 5, 3, "tintdark", collide=False)
    top = H + 2.2
    for su in (-1, 1):  # jib (+v) and counter-jib (-v) chords
        f.tube(kit, (su * 1.8, 0, top), (su * 0.6, J, top), 0.28, "yellow", 6)
        f.tube(kit, (su * 1.8, 0, top), (su * 1.8, -C, top), 0.28, "yellow", 6)
    f.tube(kit, (0, 0, top + 4), (0, J, top + 1.2), 0.24, "yellow", 6)  # jib top chord
    for k, v in enumerate(range(0, J - 4, 4)):  # jib zigzag
        su = 1 if k % 2 else -1
        f.tube(kit, (su * (1.8 - 1.2 * v / J), v, top), (0, v + 4, top + 4 - 2.8 * (v + 4) / J), 0.12, "yellow", 4)
    f.box(kit, 0, -C / 2, top - 0.1, 4, C, 0.4, "steel", collide=False)  # counter-jib walkway
    f.tube(kit, (0, 0, top), (0, 0, top + 10), 0.6, "yellow", 8)  # apex
    f.tube(kit, (0, 0, top + 10), (0, J * 0.75, top + 3), 0.12, "charcoal", 4)  # pendant ties
    f.tube(kit, (0, 0, top + 10), (0, -C + 2, top + 1), 0.12, "charcoal", 4)
    f.box(kit, 0, -C + 4, top - 1.5, 7, 6, 6, "concrete", collide=False, bevel=0.3)  # counterweight
    f.box(kit, 0, -C + 4, top + 1.6, 7.2, 6.2, 0.4, "red", collide=False)
    f.cyl(kit, 0, J + 0.2, top + 0.8, 0.6, 1.2, "taillight", seg=8)  # tip beacon
    f.cyl(kit, 0, 0, top + 10.6, 0.6, 1.2, "taillight", seg=8)
    tv = J * 0.72  # trolley, cable, hook and a cardboard parcel being lifted
    f.box(kit, 0, tv, top - 0.9, 3, 2.4, 1.6, "charcoal", collide=False)
    hook = top - 34
    for o in (-0.5, 0.5):
        f.tube(kit, (o, tv, top - 1.6), (o, tv, hook + 1), 0.08, "black", 4)
    f.box(kit, 0, tv, hook + 0.2, 1.6, 1.6, 1.6, "orange", collide=False)
    for a, b in ((-2.6, -2.6), (2.6, -2.6), (2.6, 2.6), (-2.6, 2.6)):
        f.tube(kit, (0, tv, hook - 0.5), (a, tv + b, hook - 3.6), 0.06, "black", 4)
    f.box(kit, 0, tv, hook - 6.4, 6, 6, 5.6, "cardboard", collide=False, bevel=0.3)
    f.box(kit, 0, tv, hook - 3.55, 1.4, 6.1, 0.12, "tan", collide=False)  # tape


def gantry_crane(kit, l, ctx):
    """gantry_crane() at 1.3x on the quay edge: legs on the quay straddling a container stack, boom out over the
    water with a container hanging from the spreader."""
    x0, y0, z0 = l["p"]
    sh = shore(ctx, x0, z0)
    if sh is None:
        print("  Crane: no water near, building on the plan spot")
        (wx, wz), (nx, nz) = (x0, z0), ctx.grid_dir(x0, z0)
    else:
        (wx, wz), (nx, nz) = sh
    span, gap, h = 30, 18, 44
    # land footprint just inside the water's edge; u along the shore, v toward the water
    cx, cz = wx - nx * (span / 2 + 3), wz - nz * (span / 2 + 3)
    x, y, z = ctx.clear_spot(cx, y0, cz, -nz, nx, nx, nz, span / 2 + 3, gap / 2 + 3, 40)
    print(f"  Crane: moved {math.hypot(x - x0, z - z0):.0f} studs off the plan spot to the quay edge")
    y = max(y, ctx.ground(x, z))
    f = F(x, y, z, -nz, nx, -1)  # u along the shore; v = (nx, nz) toward the water
    wet = [ctx.water(*f.p(0, v)[::2]) is not None for v in (span / 2 + 2, span / 2 + 34)]
    print(f"  Crane: water beyond the sea legs {wet[0]}, under the hanging container {wet[1]}")
    f.box(kit, 0, 0, -1.3, gap + 8, span + 6, 3.4, "concrete")
    for sv in (-1, 1):
        f.box(kit, 0, sv * span / 2, 0.15, gap + 8, 1.2, 0.3, "steel", collide=False)  # crane rails
        for su in (-1, 1):
            f.box(kit, su * gap / 2, sv * span / 2, h / 2 + 1.5, 2.2, 2.2, h - 3, "red")
        f.box(kit, 0, sv * span / 2, h, gap + 2.4, 2.6, 2.2, "red", collide=False)
        f.box(kit, 0, sv * span / 2, 1.4, gap + 4, 3.2, 1.8, "charcoal", collide=False)  # bogies
        for su in (-1, 1):
            f.cyl(kit, su * (gap / 2 + 1), sv * span / 2 - 1.65, 0.9, 0.7, 0.3, "black", seg=8)
        f.tube(kit, (-gap / 2, sv * span / 2, 5), (gap / 2, sv * span / 2, h - 5), 0.45, "red", 6)  # bracing
    for su in (-1, 1):
        f.box(kit, su * gap / 2, 0, h, 2, span + 2.6, 2, "red", collide=False)
    bh = h + 4
    f.box(kit, 0, 20, bh, 5, 100, 3, "red", collide=False)  # boom: 15 behind the land legs, 55 out over the water
    f.box(kit, 0, -span / 2 - 7, bh + 0.2, 6, 9, 5.5, "concrete", collide=False, bevel=0.3)  # counterweight
    f.box(kit, 0, -span / 2 + 8, bh + 4, 6.5, 6.5, 5, "white", collide=False, bevel=0.3)  # cab
    f.box(kit, 0, -span / 2 + 11.3, bh + 4.3, 5.6, 0.2, 2.8, "tintdark", collide=False)
    f.box(kit, 0, 0, bh + 10, 2.6, 2.6, 16, "red", collide=False)  # A-frame mast
    for v in (span / 2 + 52, span / 2 + 24, -span / 2 - 6):
        f.tube(kit, (0, v, bh + 1.5), (0, 0, bh + 17.5), 0.3, "red", 6)  # stays
    f.cyl(kit, 0, 0, bh + 18.6, 0.7, 1.2, "taillight", seg=8)
    tv = span / 2 + 34  # trolley over the water, spreader and a hanging container
    f.box(kit, 0, tv, bh - 2, 7, 5, 1.6, "charcoal", collide=False)
    hy = bh - 22
    for o in (-2, 2):
        f.tube(kit, (o, tv, bh - 2.8), (o, tv, hy + 1), 0.12, "black", 4)
    f.box(kit, 0, tv, hy + 0.4, 14, 3.6, 1.2, "yellow", collide=False)
    f.box(kit, 0, tv, hy - 2.9, 13, 5.2, 5.4, "teal", collide=False, bevel=0.2)
    # container stack between the legs (collidable: a wall of steel boxes)
    cols = ("red", "blue", "orange", "teal", "yellow", "green", "purple", "navy", "coral")
    for row in range(3):
        for lev in range(3 - row % 2):
            v = -8 + row * 7.2
            f.box(kit, 0, v, 2.9 + lev * 5.5, 13, 6.6, 5.4, cols[(row * 3 + lev) % len(cols)], bevel=0.2)
            for t in (-4.5, -1.5, 1.5, 4.5):  # corrugation ribs on the ends
                f.box(kit, t, v - 3.38, 2.9 + lev * 5.5, 0.5, 0.15, 4.6, "charcoal", collide=False)


def crane(kit, l, ctx):
    (gantry_crane if ctx.sheet == "port_city" else tower_crane)(kit, l, ctx)


# ------------------------------------------------------------------ industrial


def recycling_plant(kit, l, ctx):
    """Two clad sheds, two conveyors climbing to a big hopper, a row of coloured skips and a tall banded stack."""
    x, y, z, ux, uz = placed(ctx, l, 21, 27, 120)
    side = road_side(ctx, x, z, -uz, ux)
    f = F(x, y, z, ux, uz, side)  # +v toward the road: shed doors and skips face it
    plinth(f, kit, 54, 42, "concrete", 0.4)
    for k in range(6):  # yard markings
        f.box(kit, -24 + k * 9.6, 14, 0.45, 5, 0.6, 0.1, "yellow", collide=False)
    # main shed (teal cladding, navy frame, low pitched roof)
    su, sv, L, D, Hs = -8, -8, 34, 22, 14
    f.box(kit, su, sv, Hs / 2 + 0.4, L, D, Hs, "teal")
    for k in range(15):  # cladding ribs on the long faces
        for s in (1, -1):
            f.box(kit, su - L / 2 + 1.5 + k * 2.2, sv + s * (D / 2 + 0.15), Hs / 2 + 0.4, 0.4, 0.3, Hs - 1, "skyblue", collide=False)
    for k in (-1, 0, 1):  # frame columns
        for s in (1, -1):
            f.box(kit, su + k * 16.5, sv + s * (D / 2 + 0.5), Hs / 2 + 0.4, 1, 1, Hs, "navy", collide=False)
    f.box(kit, su - 6, sv + D / 2 + 0.4, 5.4, 10, 0.4, 10, "charcoal", collide=False)  # open loading bay
    f.box(kit, su - 6, sv + D / 2 + 0.8, 10.6, 11, 0.4, 0.8, "yellow", collide=False)
    for s in (1, -1):
        f.box(kit, su - 6 + s * 5.6, sv + D / 2 + 0.8, 5.4, 0.8, 0.5, 10, "yellow", collide=False)
    f.box(kit, su + 8, sv + D / 2 + 0.4, 3.9, 3.4, 0.4, 7, "coral", collide=False)  # person door
    for k in range(4):
        f.box(kit, su - 12 + k * 8, sv + D / 2 + 0.3, 12, 5, 0.3, 1.6, "tint", collide=False)  # clerestory
    for s in (1, -1):  # roof
        f.slab(kit, su, sv + s * D / 4, Hs + 1.4, L + 2, D / 2 + 1.6, 0.8, "navy", -s * 10, along_v=True, collide=True)
    # second shed (coral) on the other end
    tu, tv, L2, D2, H2 = 17, -10, 14, 18, 10
    f.box(kit, tu, tv, H2 / 2 + 0.4, L2, D2, H2, "coral")
    for k in range(6):
        f.box(kit, tu - L2 / 2 + 1.5 + k * 2.2, tv + D2 / 2 + 0.15, H2 / 2 + 0.4, 0.4, 0.3, H2 - 1, "orange", collide=False)
    f.box(kit, tu, tv, H2 + 0.9, L2 + 1.2, D2 + 1.2, 1, "charcoal")
    f.box(kit, tu + 2, tv + D2 / 2 + 0.4, 4.4, 7, 0.4, 8, "lightgrey", collide=False)  # roller door
    for k in range(7):
        f.box(kit, tu + 2, tv + D2 / 2 + 0.65, 1.2 + k * 1.1, 7, 0.1, 0.2, "steel", collide=False)
    # hopper on legs between the sheds' fronts, fed by two conveyors
    hu, hv, hh = 6, 8, 22
    for a in (-2.6, 2.6):
        for b in (-2.6, 2.6):
            f.box(kit, hu + a, hv + b, (hh - 4) / 2 + 0.4, 1, 1, hh - 4, "yellow")
    f.box(kit, hu, hv, 6, 6.4, 0.5, 0.5, "yellow", collide=False)
    f.cyl(kit, hu, hv, hh - 4, 1.6, 6, "steel", seg=8, r2=6.5)  # the funnel
    f.cyl(kit, hu, hv, hh + 0.3, 6.5, 2.6, "green", seg=8)
    f.cyl(kit, hu, hv, hh + 1.65, 6.0, 0.1, "black", seg=8)  # the dark mouth
    kit.boxes.append([round(v, 3) for v in (*f.p(hu, hv, hh - 2), 9, 8, 9, ux, 0, uz)])
    for (u0, v0), col in (((-22, 15), "rubber"), ((24, 15), "rubber")):
        u1, v1 = hu + (2 if u0 > hu else -2), hv
        run = math.hypot(u1 - u0, v1 - v0)
        rise = hh + 1.2 - 3
        pitch = math.degrees(math.atan2(rise, run))
        ln = math.hypot(run, rise)
        du, dv = (u1 - u0) / run, (v1 - v0) / run
        mu, mv = (u0 + u1) / 2, (v0 + v1) / 2
        c = f.p(mu, mv, 3 + rise / 2)
        dx, dz = f.ux * du + f.vx * dv, f.uz * du + f.vz * dv
        cp, sp = math.cos(math.radians(pitch)), math.sin(math.radians(pitch))
        kit.box(c, (3.4, 0.9, ln), (dx * cp, sp, dz * cp), "steel", collide=False)  # frame
        kit.box((c[0], c[1] + 0.5, c[2]), (2.6, 0.2, ln), (dx * cp, sp, dz * cp), col, collide=False)  # belt
        for t in range(1, 10):  # junk riding up the belt
            q = t / 10
            p = f.p(u0 + (u1 - u0) * q, v0 + (v1 - v0) * q, 3 + rise * q + 1.1)
            kit.box(p, (1.2, 0.9, 1.2), (dx, 0, dz), ("blue", "green", "cardboard", "yellow", "red")[t % 5], collide=False)
        for q in (0.3, 0.65):  # legs under the belt
            hu_, hv_ = u0 + (u1 - u0) * q, v0 + (v1 - v0) * q
            hgt = 3 + rise * q - 0.4
            f.box(kit, hu_, hv_, hgt / 2, 0.8, 2.6, hgt, "yellow", collide=False)
        f.box(kit, u0, v0, 1.7, 4, 4, 2.6, "charcoal", collide=False)  # feed box at the foot
    # skips: open-topped bins in recycling colours along the road side, each full of its stuff
    for k, (col, fill) in enumerate((("green", "lime"), ("blue", "skyblue"), ("yellow", "cardboard"), ("orange", "steel"), ("red", "coral"))):
        u = -16 + k * 8
        f.box(kit, u, 17.5, 2.0, 6.4, 4.2, 3.2, col, bevel=0.2)
        f.box(kit, u, 17.5, 3.65, 6.8, 4.6, 0.4, "charcoal", collide=False)
        f.box(kit, u, 17.5, 3.95, 5.6, 3.4, 0.6, fill, collide=False)
        f.box(kit, u - 1.2, 17.2, 4.5, 1.8, 1.4, 1.2, fill, collide=False)
    # the stack: tall, banded, a dark crown, on its own base at the back corner
    cu, cv = 22, 8
    f.box(kit, cu, cv, 2.4, 7, 7, 4, "brick")
    f.cyl(kit, cu, cv, 4.4 + 26, 2.4, 52, "lightgrey", collide=True, seg=12)
    for k, hh2 in enumerate((40, 46, 52)):
        f.cyl(kit, cu, cv, hh2, 2.55, 2.4, "red" if k % 2 == 0 else "white", seg=12)
    f.cyl(kit, cu, cv, 56.9, 2.8, 1.2, "charcoal", seg=12)
    for k in range(12):  # ladder rungs up the back
        f.box(kit, cu + 2.55, cv, 6 + k * 3, 0.3, 1.4, 0.2, "steel", collide=False)


def chimney(kit, l, ctx):
    """A very tall brick factory chimney, tapering, with cream bands, a corbelled crown and a sooty lip."""
    x, y, z, ux, uz = placed(ctx, l, 10, 10)
    f = F(x, y, z, ux, uz)
    H, r0, r1, b = 120, 6.5, 4.2, 12  # shaft height above the base, radius at foot and top, base height
    plinth(f, kit, 19, 19, "stone", 0.6)
    f.box(kit, 0, 0, b / 2 + 0.6, 16, 16, b, "brick")
    f.box(kit, 0, 0, b + 1.1, 17.2, 17.2, 1.2, "stone")  # cornice
    f.box(kit, 0, 0, 1.6, 16.6, 16.6, 2, "stone", collide=False)  # plinth course
    for s in (1, -1):  # arched-door blanks on two faces
        f.box(kit, 0, s * 8.4, 4.2, 4, 0.3, 6.4, "darkbrown", collide=False)
        f.box(kit, 0, s * 8.45, 7.8, 4.8, 0.3, 0.8, "stone", collide=False)
    r_at = lambda hh: r0 + (r1 - r0) * hh / H  # noqa: E731
    f.cyl(kit, 0, 0, b + 1.7 + H / 2, r0, H, "brick", seg=16, r2=r1)
    for k, hh in enumerate((18, 40, 62, 84, 104)):  # cream bands
        f.cyl(kit, 0, 0, b + 1.7 + hh, r_at(hh) + 0.3, 2.6 if k < 4 else 4, "cream", seg=16)
    top = b + 1.7 + H
    f.cyl(kit, 0, 0, top - 2.5, r1 + 0.7, 2.2, "stone", seg=16)  # corbelled crown
    f.cyl(kit, 0, 0, top - 0.6, r1 + 1.1, 1.6, "brick", seg=16)
    f.cyl(kit, 0, 0, top + 0.35, r1 + 0.6, 0.3, "black", seg=16)  # soot in the mouth
    f.cyl(kit, 0, 0, top - 1.2, 0.6, 1.2, "taillight", seg=8)
    for k in range(4):  # aviation lights round the crown
        a = math.radians(45 + 90 * k)
        f.cyl(kit, math.cos(a) * (r1 + 1.25), math.sin(a) * (r1 + 1.25), top - 0.6, 0.45, 0.9, "taillight", seg=8)
    # collision: two stacked boxes inside the taper
    for h0, h1 in ((0, H / 2), (H / 2, H)):
        w = r_at(h1) * 1.4
        kit.boxes.append([round(v, 3) for v in (*f.p(0, 0, b + 1.7 + (h0 + h1) / 2), w, h1 - h0, w, ux, 0, uz)])


# ------------------------------------------------------------------ dust creek


def diner(kit, l, ctx):
    """A chrome roadside diner: a long stainless car with rounded ends, a wraparound window band, a red stripe, a
    door porch facing the road, and a tall blank sign on a pole."""
    x, y, z, ux, uz = placed(ctx, l, 9, 17)
    side = road_side(ctx, x, z, -uz, ux)
    f = F(x, y, z, ux, uz, side)  # +v toward the road
    L, R, Hd = 22, 6, 9  # straight length, end radius, body height
    plinth(f, kit, L + 2 * R + 2, 2 * R + 6, "concrete", 0.6)
    b0 = 1.6  # body sits on a dark skirt
    f.box(kit, 0, 0, 1.1, L + 2 * R - 1, 2 * R - 1, 1, "charcoal", collide=False)
    f.box(kit, 0, 0, b0 + Hd / 2, L, 2 * R, Hd, "chrome")
    for s in (1, -1):
        f.cyl(kit, s * L / 2, 0, b0 + Hd / 2, R, Hd, "chrome", seg=20)
    kit.boxes.append([round(v, 3) for v in (*f.p(0, 0, b0 + Hd / 2), 2 * R, Hd, L + 2 * R, ux, 0, uz)])
    wb = b0 + 5.4  # window band
    for s in (1, -1):
        f.box(kit, 0, s * (R + 0.1), wb, L, 0.3, 3.4, "tint", collide=False)
        f.cyl(kit, s * L / 2, 0, wb, R + 0.1, 3.4, "tint", seg=20)
        f.box(kit, 0, s * (R + 0.15), b0 + 2.6, L, 0.3, 1.2, "red", collide=False)  # red stripe
        f.cyl(kit, s * L / 2, 0, b0 + 2.6, R + 0.15, 1.2, "red", seg=20)
        for k in range(9):  # chrome mullions
            f.box(kit, -L / 2 + 1.4 + k * 2.4, s * (R + 0.3), wb, 0.3, 0.2, 3.4, "chrome", collide=False)
    f.box(kit, 0, 0, b0 + Hd + 0.5, L + 0.6, 2 * R + 0.6, 1, "white", collide=False)  # roof cap
    for s in (1, -1):
        f.cyl(kit, s * L / 2, 0, b0 + Hd + 0.5, R + 0.3, 1, "white", seg=20)
    f.box(kit, 0, 0, b0 + Hd + 1.6, L * 0.7, 2 * R - 4, 1.2, "lightgrey", collide=False)  # roof vents
    # door porch on the road side, steps down
    f.box(kit, 0, R + 1.5, b0 + 4.5, 5, 3, 9, "red")
    f.box(kit, 0, R + 3.05, b0 + 3.4, 3, 0.2, 6.6, "tint", collide=False)
    f.box(kit, 0, R + 1.5, b0 + 9.4, 6, 3.6, 0.8, "white", collide=False)
    for k in range(2):
        f.box(kit, 0, R + 3.8 + k * 1.2, 0.95 - k * 0.5, 5, 1.2, 0.5, "concrete", collide=False)
    for k in range(4):  # a little neon trim
        f.box(kit, (-L / 2 + 3, -L / 2 + 8.4, L / 2 - 8.4, L / 2 - 3)[k], R + 0.35, b0 + Hd - 0.4, 3.6, 0.2, 0.4, "neonblue", collide=False)
    # the pole sign at the road corner: tall, big blank board with a chunky border and a neon edge
    pu, pv = L / 2 + 4, R + 2  # inside the cleared footprint, clear of the rounded end
    f.box(kit, pu, pv, 0.4, 3, 3, 1.2, "concrete")
    f.cyl(kit, pu, pv, 14, 0.8, 28, "steel", collide=True, seg=12)
    f.box(kit, pu, pv, 31, 13, 1.4, 8, "red", collide=False, bevel=0.3)
    f.box(kit, pu, pv, 31, 11, 1.6, 6, "cream", collide=False)
    f.box(kit, pu, pv, 26.4, 9, 1.2, 1.8, "yellow", collide=False)
    f.cyl(kit, pu, pv, 36.2, 1.5, 2.4, "neonorange", seg=12)  # a star-ish beacon on top


def water_tower(kit, l, ctx):
    """A big wooden tank with iron hoops and a conical roof on a tall four-legged steel stand, cross-braced, with a
    catwalk and a ladder."""
    x, y, z, ux, uz = placed(ctx, l, 9, 9)
    f = F(x, y, z, ux, uz)
    legs, s, R, T = 34, 6.5, 8, 11  # leg height, leg half-spacing at the top, tank radius, tank height
    sb = s + 2.5  # splay at the foot
    for a in (-1, 1):
        for b in (-1, 1):
            f.box(kit, a * sb, b * sb, -0.6, 2.6, 2.6, 3.2, "concrete")  # footings
            f.tube(kit, (a * sb, b * sb, 1), (a * s, b * s, legs), 0.6, "steel", 8)
    for hh0, hh1 in ((2, 17), (17, 32)):  # X braces on each face
        k0, k1 = hh0 / legs, hh1 / legs
        w0, w1 = sb + (s - sb) * k0, sb + (s - sb) * k1
        for face in range(4):
            for o in (-1, 1):
                if face < 2:
                    sg = 1 if face == 0 else -1
                    f.tube(kit, (-w0 * o, sg * w0, hh0), (w1 * o, sg * w1, hh1), 0.16, "steel", 4)
                else:
                    sg = 1 if face == 2 else -1
                    f.tube(kit, (sg * w0, -w0 * o, hh0), (sg * w1, w1 * o, hh1), 0.16, "steel", 4)
        f.box(kit, 0, 0, hh1, 2 * w1 + 0.8, 0.5, 0.5, "steel", collide=False)
        f.box(kit, 0, 0, hh1, 0.5, 2 * w1 + 0.8, 0.5, "steel", collide=False)
    for a in (-1, 1):  # leg collision (straight boxes round the splayed legs)
        for b in (-1, 1):
            kit.boxes.append([round(v, 3) for v in (*f.p(a * (s + sb) / 2, b * (s + sb) / 2, legs / 2), 2.2, legs, 2.2, ux, 0, uz)])
    f.box(kit, 0, 0, legs + 0.5, 2 * s + 3, 2 * s + 3, 1, "darkbrown", collide=False)  # deck beams
    f.cyl(kit, 0, 0, legs + 1.3, R + 2.2, 0.6, "wood", seg=20)  # catwalk
    for k in range(16):
        a = k * math.pi / 8
        f.cyl(kit, math.cos(a) * (R + 1.9), math.sin(a) * (R + 1.9), legs + 2.6, 0.15, 2.2, "darkbrown", seg=4)
    for k in range(16):  # hand rail
        a0, a1 = k * math.pi / 8, (k + 1) * math.pi / 8
        f.tube(kit, (math.cos(a0) * (R + 1.9), math.sin(a0) * (R + 1.9), legs + 3.7), (math.cos(a1) * (R + 1.9), math.sin(a1) * (R + 1.9), legs + 3.7), 0.18, "darkbrown", 4)
    tb = legs + 1.6
    f.cyl(kit, 0, 0, tb + T / 2, R, T, "wood", seg=20)
    kit.boxes.append([round(v, 3) for v in (*f.p(0, 0, tb + T / 2), R * 1.6, T, R * 1.6, ux, 0, uz)])
    for hh in (1.2, 4.2, 7.2, 10.0):  # iron hoops
        f.cyl(kit, 0, 0, tb + hh, R + 0.15, 0.5, "charcoal", seg=20)
    for k in range(10):  # stave lines
        a = k * math.pi / 5 + 0.1
        f.box(kit, math.cos(a) * (R - 0.02), math.sin(a) * (R - 0.02), tb + T / 2, 0.3, 0.3, T - 0.2, "darkbrown", collide=False)
    f.cyl(kit, 0, 0, tb + T + 2.5, R + 0.8, 5, "rust", seg=20, r2=0.8)  # conical roof
    f.cyl(kit, 0, 0, tb + T + 5.6, 0.5, 1.6, "charcoal", seg=8)
    f.cyl(kit, 0, 0, tb + T + 6.6, 0.8, 0.8, "gold", seg=8)
    # ladder: up the front from the ground to the catwalk, then up the tank side
    lv = -(sb + 1.6)
    for o in (-1, 1):
        f.tube(kit, (o, lv, 0.4), (o, -(R + 2.4), legs + 1.3), 0.12, "steel", 4)
        f.tube(kit, (o, -(R + 0.5), tb), (o, -(R + 0.5), tb + T + 1), 0.1, "steel", 4)
    for k in range(17):
        q = k / 17
        vv = lv + (-(R + 2.4) - lv) * q
        f.box(kit, 0, vv, 1 + q * (legs - 0.4), 2, 0.2, 0.2, "steel", collide=False)
    for k in range(6):
        f.box(kit, 0, -(R + 0.5), tb + 1 + k * 1.8, 2, 0.2, 0.2, "steel", collide=False)
    f.tube(kit, (0, 0, tb - 0.2), (0, 0, 0.4), 0.7, "charcoal", 8)  # outflow pipe down the middle
    f.tube(kit, (0, 0, 8), (0, -s - 1, 8), 0.6, "charcoal", 8)  # and its spout
    f.cyl(kit, 0, -s - 1, 7, 0.8, 1, "charcoal", seg=8)


# ------------------------------------------------------------------ beach


def pier(kit, l, ctx):
    """A pleasure pier out over the sea on piles: plank deck (collidable), railings, lamp posts, a T-head with a
    striped kiosk where boats dock."""
    x0, y0, z0 = l["p"]
    sh = shore(ctx, x0, z0)
    if sh is None:
        print("  Pier: no water near the plan spot")
        return
    (wx, wz), (nx, nz) = sh
    # landward end: step back onto the beach, but never onto asphalt
    sx, sz = wx - nx * 10, wz - nz * 10
    for _ in range(12):
        if not ctx.index.covering(sx, sz, None, 1.0) and ctx.water(sx, sz) is None:
            break
        sx, sz = sx + nx * 2, sz + nz * 2
    g = ctx.ground(sx, sz)
    deck = max(g + 0.6, 4.0)
    print(f"  Pier: starts {math.hypot(sx - x0, sz - z0):.0f} studs from the plan spot, deck at {deck:.1f}")
    L, W = 80, 10
    f = F(sx, deck, sz, nx, nz)  # u runs out to sea, h = 0 at the deck top
    if deck - g > 0.8:  # a ramp up from the sand
        rl = (deck - g) * 4
        f.slab(kit, -rl / 2, 0, (g - deck) / 2 - 0.2, rl + 0.4, W, 0.8, "wood", math.degrees(math.atan2(deck - g, rl)), collide=True)
    f.box(kit, L / 2, 0, -0.5, L, W, 1, "wood")
    for k in range(int(L / 4)):  # plank seams
        f.box(kit, 2 + k * 4, 0, 0.03, 0.25, W - 0.4, 0.06, "darkbrown", collide=False)
    hu, hw, hl = L + 7, 30, 14  # the T-head
    f.box(kit, hu, 0, -0.5, hl, hw, 1, "wood")
    f.box(kit, L / 2 + hl / 2, 0, -1.6, L + hl, W + 0.8, 1.2, "darkbrown", collide=False)  # fascia beam
    f.box(kit, hu, 0, -1.6, hl + 0.8, hw + 0.8, 1.2, "darkbrown", collide=False)
    sea = ctx.water(*f.p(hu, 0)[::2]) or 0.0
    for k in range(11):  # piles in pairs, down into the seabed, with cross braces
        u = 4 + k * 8
        bot = sea - 10
        for s in (-1, 1):
            vv = s * (W / 2 - 1)
            if u > L:
                continue
            f.cyl(kit, u, vv, (bot - deck + -1) / 2, 0.8, -1 - (bot - deck), "darkbrown", collide=True, seg=8)
        if u <= L:
            f.tube(kit, (u, -(W / 2 - 1), -2), (u, W / 2 - 1, -(deck - sea) + 0.5), 0.25, "darkbrown", 4)
    for a in (-1, 1):
        for b in (-2, -1, 1, 2):
            f.cyl(kit, hu + a * 5, b * 6.5, (sea - 10 - deck - 1) / 2, 0.8, -1 - (sea - 10 - deck), "darkbrown", collide=True, seg=8)
    # railings: white posts and a top rail on both sides and round the head (open at the head's far edge for boats)
    def rail(u0, v0, u1, v1):
        n = max(1, int(math.hypot(u1 - u0, v1 - v0) / 3))
        for k in range(n + 1):
            q = k / n
            f.box(kit, u0 + (u1 - u0) * q, v0 + (v1 - v0) * q, 1.6, 0.4, 0.4, 3.2, "white", collide=False)
        f.tube(kit, (u0, v0, 3.2), (u1, v1, 3.2), 0.22, "white", 6)
        f.tube(kit, (u0, v0, 1.8), (u1, v1, 1.8), 0.14, "white", 4)

    for s in (-1, 1):
        rail(0, s * (W / 2 - 0.3), hu - hl / 2, s * (W / 2 - 0.3))
        rail(hu - hl / 2, s * (W / 2 - 0.3), hu - hl / 2, s * (hw / 2 - 0.3))
        rail(hu - hl / 2, s * (hw / 2 - 0.3), hu + hl / 2 - 0.3, s * (hw / 2 - 0.3))
    # lamp posts: navy columns, a bracket, globe lamps
    for k in range(5):
        u = 8 + k * 16
        s = 1 if k % 2 else -1
        f.cyl(kit, u, s * (W / 2 - 0.9), 4, 0.35, 8, "navy", seg=8)
        f.cyl(kit, u, s * (W / 2 - 0.9), 0.4, 0.7, 0.8, "navy", seg=8)
        f.box(kit, u, s * (W / 2 - 1.6), 8, 0.3, 1.6, 0.3, "navy", collide=False)
        f.cyl(kit, u, s * (W / 2 - 2.3), 7.3, 0.7, 1.4, "headlight", seg=8)
        f.cyl(kit, u, s * (W / 2 - 2.3), 8.1, 0.9, 0.3, "navy", seg=8)
    for s in (-1, 1):  # lamps on the head's corners
        f.cyl(kit, hu + hl / 2 - 1, s * (hw / 2 - 1.2), 4, 0.35, 8, "navy", seg=8)
        f.cyl(kit, hu + hl / 2 - 1, s * (hw / 2 - 1.2), 8.6, 0.9, 1.6, "headlight", seg=8)
    # the kiosk on the head: candy-striped walls, serving hatch, pitched roof, blank sign
    ku, kv = hu, -8
    f.box(kit, ku, kv, 3.5, 7, 7, 7, "white")
    for k in range(4):
        f.box(kit, ku - 2.625 + k * 1.75, kv + 3.6, 3.5, 0.9, 0.2, 7, "red", collide=False)
        f.box(kit, ku - 3.6, kv - 2.625 + k * 1.75, 3.5, 0.2, 0.9, 7, "red", collide=False)
    f.box(kit, ku + 3.55, kv, 4.2, 0.2, 4.4, 2.4, "charcoal", collide=False)  # hatch
    f.box(kit, ku + 4.2, kv, 2.9, 1.4, 5, 0.3, "yellow", collide=False)  # counter
    f.box(kit, ku + 4.6, kv, 5.8, 2.6, 5.4, 0.3, "red", collide=False)  # awning
    for s in (1, -1):
        f.slab(kit, ku, kv + s * 2.1, 8.0, 8.4, 4.8, 0.5, "teal", -s * 28, along_v=True, collide=False)
    f.box(kit, ku, kv, 9.3, 8.4, 0.6, 0.6, "white", collide=False)  # ridge
    f.box(kit, ku, kv, 11.5, 6, 0.6, 3, "yellow", collide=False, bevel=0.2)  # blank sign on the ridge
    f.box(kit, ku, kv, 11.5, 5, 0.7, 2.2, "cream", collide=False)
    for k in range(4):  # mooring bollards on the head's sea edge
        f.cyl(kit, hu + hl / 2 - 0.9, -10.5 + k * 7, 0.6, 0.5, 1.2, "charcoal", seg=8)
    for k in range(3):  # benches
        f.box(kit, 20 + k * 22, (W / 2 - 1.4) * (1 if k % 2 == 0 else -1), 1.0, 4.4, 1.4, 0.3, "teal", collide=False)
        f.box(kit, 20 + k * 22, (W / 2 - 0.8) * (1 if k % 2 == 0 else -1), 1.8, 4.4, 0.3, 1.4, "teal", collide=False)
    f.cyl(kit, hu + 3, 9, 1.6, 1.2, 3.2, "red", seg=10)  # life ring post
    f.cyl(kit, hu + 3, 9, 2.4, 1.3, 0.6, "white", seg=10)


def rollercoaster(kit, l, ctx):
    """A colourful steel coaster: station, chain lift hill, a big drop, a banked turn, a vertical loop and a camel
    hump home, on lattice and column supports. Only the station collides."""
    x, y, z, ux, uz = placed(ctx, l, 21, 48, 40)
    side = road_side(ctx, x, z, -uz, ux)
    f = F(x, y, z, ux, uz, -side)  # +v away from the road: the station sits on the road side
    # centre the circuit on the spot: the circuit spans u -36.5..57, v 0..30 (plus the station platform)
    U0, V0 = -10, -12
    pts = []

    def seg(a, b, n):
        for k in range(n):
            q = k / n
            pts.append(tuple(a[i] + (b[i] - a[i]) * q for i in range(3)))

    def arc(cu, cv, r, a0, a1, h0, h1, n):
        for k in range(n):
            q = k / n
            a = math.radians(a0 + (a1 - a0) * q)
            pts.append((cu + r * math.cos(a), cv + r * math.sin(a), h0 + (h1 - h0) * q))

    seg((-20, 0, 3), (2, 0, 3), 8)  # station
    seg((2, 0, 3), (6, 0, 5), 2)
    seg((6, 0, 5), (20, 0, 34), 8)  # lift hill
    seg((20, 0, 34), (26, 0, 36), 3)
    for k in range(12):  # the drop: an S from the crest down to ground level
        q = k / 12
        pts.append((26 + 16 * q, 0, 36 - 32 * (0.5 - 0.5 * math.cos(math.pi * q))))
    arc(42, 15, 15, -90, 90, 4, 12, 16)  # banked turn round to the back row
    seg((42, 30, 12), (34, 30, 6), 5)
    for k in range(20):  # vertical loop, drifting 4 studs sideways so the track clears itself
        q = k / 20
        a = 2 * math.pi * q
        pts.append((26 - 9 * math.sin(a), 30 - 4 * q, 6 + 9 * (1 - math.cos(a))))
    seg((26, 26, 6), (6, 26, 6), 6)
    for k in range(10):  # camel hump
        q = k / 10
        pts.append((6 - 20 * q, 26 + 3 * q, 6 + 10 * math.sin(math.pi * q)))
    arc(-22, 14.5, 14.5, 90, 270, 6, 3, 16)  # turn back to the station
    seg((-22, 0, 3), (-20, 0, 3), 1)
    pts = [(u + U0, v + V0, h) for u, v, h in pts]
    for _ in range(2):  # Chaikin: smooth corners, closed
        out = []
        for i in range(len(pts)):
            p, q = pts[i], pts[(i + 1) % len(pts)]
            out += [tuple(0.75 * p[c] + 0.25 * q[c] for c in range(3)), tuple(0.25 * p[c] + 0.75 * q[c] for c in range(3))]
        pts = out
    even, acc = [pts[0]], 0.0  # resample every ~3 studs (the triangle budget)
    for p, q in zip(pts, pts[1:] + pts[:1]):
        d = math.dist(p, q)
        while acc + d >= 3:
            t = (3 - acc) / d
            p = tuple(p[c] + (q[c] - p[c]) * t for c in range(3))
            even.append(p)
            d, acc = math.dist(p, q), 0.0
        acc += d
    pts = even
    W = [f.p(*p) for p in pts]  # world points
    bad = sum(1 for p in W if ctx.index.covering(p[0], p[2], None, 0) or ctx.water(p[0], p[2]) is not None)
    print(f"  Rollercoaster: {len(W)} track points, {bad} over a road or water")
    n = len(W)
    # frames by parallel transport: side vectors stay consistent through the loop
    tans, sides = [], []
    side_v = None
    for i in range(n):
        a, b = W[i - 1], W[(i + 1) % n]
        t = [b[c] - a[c] for c in range(3)]
        tl = math.sqrt(sum(c * c for c in t)) or 1
        t = [c / tl for c in t]
        if side_v is None:
            side_v = [-t[2], 0.0, t[0]]
        else:
            d = sum(side_v[c] * t[c] for c in range(3))
            side_v = [side_v[c] - t[c] * d for c in range(3)]
        sl = math.sqrt(sum(c * c for c in side_v)) or 1
        side_v = [c / sl for c in side_v]
        tans.append(t)
        sides.append(side_v)

    def up(i):
        t, s = tans[i], sides[i]
        return [s[1] * t[2] - s[2] * t[1], s[2] * t[0] - s[0] * t[2], s[0] * t[1] - s[1] * t[0]]

    sgn = 1 if up(0)[1] > 0 else -1  # make "up" point up at the station
    ups = [[c * sgn for c in up(i)] for i in range(n)]

    def off(i, s, u):
        return tuple(W[i][c] + sides[i][c] * s + ups[i][c] * u for c in range(3))

    kit.check()
    for s, col in ((-1.4, "red"), (1.4, "red")):
        kit.check()
        kit.m.sweep([to_blender(off(i % n, s, 0)) for i in range(n + 1)], 0.35, col, segments=6)
    kit.check()
    kit.m.sweep([to_blender(off(i % n, 0, -1.1)) for i in range(n + 1)], 0.6, "yellow", segments=5)
    for i in range(0, n, 2):  # ties
        kit.check()
        kit.m.tube(to_blender(off(i, -1.4, -0.2)), to_blender(off(i, 1.4, -0.2)), 0.18, "charcoal", segments=4)
        if i % 4 == 0:
            kit.m.tube(to_blender(off(i, 0, -1.1)), to_blender(off(i, 0, -0.2)), 0.15, "charcoal", segments=4)
    # supports: columns from the ground to the spine where the track is upright and nothing runs below it
    for i in range(0, n, 3):
        if ups[i][1] < 0.6:
            continue
        p = off(i, 0, -1.6)
        if ctx.index.covering(p[0], p[2], None, 1.0):
            continue
        g = ctx.ground(p[0], p[2])
        if p[1] - g < 1.5:
            continue
        if any(W[j][1] < p[1] - 2 and math.hypot(W[j][0] - p[0], W[j][2] - p[2]) < 2.5 for j in range(n)):
            continue  # another bit of track runs underneath
        tall = p[1] - g > 14
        col = "skyblue"
        if tall:  # lattice: two legs splayed across the track, with zigzag braces
            sx, sz = sides[i][0], sides[i][2]
            sl = math.hypot(sx, sz) or 1
            sx, sz = sx / sl, sz / sl
            feet = [(p[0] + sx * k * 3.5, g - 1, p[2] + sz * k * 3.5) for k in (-1, 1)]
            for ft in feet:
                kit.check()
                kit.m.tube(to_blender(ft), to_blender(p), 0.35, col, segments=6)
            hh = g + 3
            k = 0
            while hh < p[1] - 4:
                q0, q1 = (hh - g + 1) / (p[1] - g + 1), (hh + 5 - g + 1) / (p[1] - g + 1)
                a = tuple(feet[k % 2][c] + (p[c] - feet[k % 2][c]) * q0 for c in range(3))
                b = tuple(feet[1 - k % 2][c] + (p[c] - feet[1 - k % 2][c]) * min(q1, 1) for c in range(3))
                kit.m.tube(to_blender(a), to_blender(b), 0.15, col, segments=4)
                hh += 5
                k += 1
        else:
            kit.check()
            kit.m.tube(to_blender((p[0], g - 1, p[2])), to_blender(p), 0.45, col, segments=6)
    # the loop's two legs: from the ground to its sides at mid-height
    for i in range(n):
        if abs(ups[i][1]) < 0.15 and W[i][1] > y + 10:
            p = off(i, 0, -1.6)
            g = ctx.ground(p[0], p[2])
            kit.check()
            kit.m.tube(to_blender((p[0], g - 1, p[2])), to_blender(p), 0.5, "skyblue", segments=6)
    # station: platform on the road side of the track, posts, a striped canopy, a blank sign on top
    su, sv = U0 - 9, V0 - 5.2
    f.box(kit, su, sv, 0.6, 26, 7, 4.2, "concrete")  # platform top at h 2.7: the train floor
    f.box(kit, su, V0, -0.6, 30, 3.6, 2.4, "concrete")  # track bed under the station run
    for k in range(5):
        f.box(kit, su - 11 + k * 5.5, sv - 3.4, 4.9 + 0.2, 0.3, 0.3, 4.4, "white", collide=False)  # entry gates
    for a in (-12, 0, 12):
        for b in (-3, 5):
            f.box(kit, su + a, V0 + b - 5.2 + 3, 7.2, 0.8, 0.8, 9, "magenta")
    f.box(kit, su, V0 - 1.2, 12.1, 30, 13, 0.8, "white")
    for k in range(6):
        f.box(kit, su - 12.5 + k * 5, V0 - 1.2, 12.6, 2.5, 13.2, 0.2, "magenta", collide=False)
    f.box(kit, su, V0 - 7.8, 11.4, 30.4, 0.4, 2, "yellow", collide=False)  # canopy fascia
    f.box(kit, su, V0 - 1.2, 15.6, 16, 1, 6, "purple", collide=False, bevel=0.3)  # the blank sign
    f.box(kit, su, V0 - 1.2, 15.6, 14, 1.2, 4.4, "cream", collide=False)
    for a in (-5, 5):
        f.box(kit, su + a, V0 - 1.2, 13, 0.6, 0.6, 1.2, "purple", collide=False)
    # the train: four cars waiting in the station
    for k, col in enumerate(("blue", "lime", "orange", "pink")):
        cu = su - 8 + k * 5.4
        f.box(kit, cu, V0, 4.3, 4.6, 3.4, 1.8, col, collide=False, bevel=0.3)
        f.box(kit, cu - 1.2, V0, 5.6, 1, 3.4, 1.2, col, collide=False, bevel=0.2)
        f.box(kit, cu + 0.6, V0, 5.25, 2.2, 2.8, 0.2, "charcoal", collide=False)


PIECES = {
    "Crane": crane,
    "Recycling plant": recycling_plant,
    "Chimney": chimney,
    "Diner": diner,
    "Water tower": water_tower,
    "Pier": pier,
    "Rollercoaster": rollercoaster,
}
