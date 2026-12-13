"""Harbour set pieces: Port City (drawbridge, harbour helipad, ferry pier, hub slipway, lighthouse) and Gullhaven
(fish shed, slipway). The lighthouse and fish shed rebuild art/assets/landmarks.py's lighthouse() and fish_market()."""

import bisect
import math

from world_roads import to_blender


class F:
    """A local frame: u along `(ux, uz)`, v to its left, h up from `y`. Boxes: (w, h, l), l along u or v."""

    def __init__(self, kit, x, y, z, ux, uz):
        self.k, self.x, self.y, self.z, self.ux, self.uz = kit, x, y, z, ux, uz
        self.vx, self.vz = -uz, ux

    def at(self, u, h, v):
        return (self.x + self.ux * u + self.vx * v, self.y + h, self.z + self.uz * u + self.vz * v)

    def box(self, u, h, v, size, colour, along="u", collide=True, tilt=0.0, bevel=0.0):
        """`tilt` degrees: the length end at +along rises."""
        dx, dz = (self.ux, self.uz) if along == "u" else (self.vx, self.vz)
        c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
        self.k.box(self.at(u, h, v), size, (dx * c, s, dz * c), colour, collide, bevel)

    def cyl(self, u, h, v, r, ht, colour, collide=False, seg=16, r2=None):
        if r2 is None:
            self.k.cyl(self.at(u, h, v), r, ht, colour, collide, seg)
            return
        self.k.check()
        self.k.m.cyl(r, ht, to_blender(self.at(u, h, v)), colour, segments=seg, r2=r2, bevel=0)
        if collide:
            self.k.boxes.append([round(t, 3) for t in (*self.at(u, h, v), r * 1.6, ht, r * 1.6, 0, 0, -1)])

    def tube(self, a, b, r, colour, seg=8):
        self.k.check()
        self.k.m.tube(to_blender(self.at(*a)), to_blender(self.at(*b)), r, colour, segments=seg)


def _ground_span(ctx, f, hw, hl):
    """(lowest, highest) terrain over a 2*hl (u) x 2*hw (v) footprint."""
    hs = [ctx.ground(*(lambda p: (p[0], p[2]))(f.at(u, 0, v))) for u in (-hl, 0, hl) for v in (-hw, 0, hw)]
    return min(hs), max(hs)


def _placed(ctx, l, hw, hl, reach=100):
    """A frame on clear ground near the plan spot, lined up with the street; y = the footprint's highest ground.
    Returns (frame, lowest ground)."""
    x, y, z = l["p"]
    ux, uz = ctx.grid_dir(x, z)
    cx, _, cz = ctx.clear_spot(x, y, z, ux, uz, -uz, ux, hw, hl, reach)
    print(f"  {l['n']}: moved {math.hypot(cx - x, cz - z):.0f} studs off the plan spot")
    f = F(None, cx, 0, cz, ux, uz)
    lo, hi = _ground_span(ctx, f, hw, hl)
    f.y = hi
    return f, lo


def _shore(ctx, x, z, want_water, reach=140):
    """Nearest point from (x, z) where it turns to water (want_water) or to land: (distance, dx, dz)."""
    best = None
    for a in range(0, 360, 6):
        dx, dz = math.cos(math.radians(a)), math.sin(math.radians(a))
        for d in range(0, reach, 2):
            if (ctx.water(x + dx * d, z + dz * d) is not None) == want_water:
                if best is None or d < best[0]:
                    best = (d, dx, dz)
                break
    return best


def _on_road(ctx, x, z, pad=1.0):
    return bool(ctx.index.covering(x, z, None, pad))


def _road_y(ctx, x, z, default):
    near = ctx.index.covering(x, z, None, 40.0)
    return min(near.values())[1] + 0.4 if near else default


def _railing(f, pts, h, colour="yellow", post=3.0):
    """Posts and a top rail along the polyline pts [(u, v)] at height h (no collision: trim)."""
    for (u0, v0), (u1, v1) in zip(pts, pts[1:]):
        ln = math.hypot(u1 - u0, v1 - v0)
        n = max(1, round(ln / post))
        for i in range(n + 1):
            t = i / n
            f.box(u0 + (u1 - u0) * t, h + 1.6, v0 + (v1 - v0) * t, (0.35, 3.2, 0.35), colour, collide=False)
        f.k.box(f.at((u0 + u1) / 2, h + 3.3, (v0 + v1) / 2), (0.5, 0.5, ln + 0.5), (f.ux * (u1 - u0) + f.vx * (v1 - v0), 0, f.uz * (u1 - u0) + f.vz * (v1 - v0)), colour, False)


# ------------------------------------------------------------------ port city


def drawbridge(kit, l, ctx):
    """A balance-beam lifting bridge built round the coast road's existing deck: four red towers on piers in the
    water beside the deck, two overhead portals, balance arms with striped counterweights and chains down to the
    deck edge, red side girders along the lifting span, and a control hut on its own platform. Nothing on the
    asphalt; the road's own deck and railings stay."""
    x, y, z = l["p"]
    cov = ctx.index.covering(x, z, None, 0.0)
    if cov:
        road = max(cov, key=lambda r: r.hw)
        k0 = min(range(len(road.pts)), key=lambda k: (road.pts[k][0] - x) ** 2 + (road.pts[k][2] - z) ** 2)
        s0, edge = road.cum[k0], road.hw + 2.0  # the bridge deck's edge (world_roads: hw + 2 on country bridges)

        def at(u):
            i = max(0, min(len(road.pts) - 1, bisect.bisect_left(road.cum, s0 + u)))
            (px, py, pz), (lx, lz) = road.frame(i)
            return px, py, pz, lx, lz

        print(f"  Drawbridge: around {road.name} ({road.kind}, {road.w} wide)")
    else:  # no road here: a footbridge deck of our own
        ux, uz = ctx.grid_dir(x, z)
        wy = (ctx.water(x, z) or 0) + 6
        edge = 5.0

        def at(u):
            return x + ux * u, wy, z + uz * u, -uz, ux

        for u in range(-44, 45, 8):
            px, py, pz, lx, lz = at(u)
            kit.box((px, py - 0.6, pz), (2 * edge, 1.2, 8.4), (lz, 0, -lx), "wood")
        print("  Drawbridge: no road here, built a footbridge deck")

    def frame(u):
        px, py, pz, lx, lz = at(u)
        return F(kit, px, py, pz, lz, -lx)  # u along the road, v = left normal

    half, tw = 22.0, 6.0  # half the lifting span; tower width
    tv = edge + 1.5 + tw / 2
    for e in (-1, 1):
        f = frame(e * half)
        g = min(ctx.ground(*(lambda p: (p[0], p[2]))(f.at(0, 0, s * tv))) for s in (1, -1))
        bed = g - 3 - f.y
        for s in (1, -1):
            v = s * tv
            f.box(0, (bed - 1.5) / 2, v, (9, -1.5 - bed, 9), "stone", along="u")  # pier from the bed
            f.box(0, -1.4, v, (9.6, 0.5, 9.6), "concrete", along="u", collide=False)
            f.box(0, 15.0, v, (tw, 34, tw), "red", along="u")  # tower
            for hh in (6, 16, 26):
                f.box(0, hh, v, (tw + 0.3, 1.2, tw + 0.3), "white", along="u", collide=False)
            f.box(0, 32.4, v, (tw + 1.4, 1.0, tw + 1.4), "charcoal", along="u", collide=False)
            f.cyl(0, 33.6, v, 0.9, 1.4, "taillight", seg=12)
            # balance arm on a pivot block: 30 long, reaching 16 over the span, the counterweight out at the back
            f.box(0, 34.8, v, (2.6, 2.0, 3.0), "charcoal", along="u", collide=False)
            f.box(e * 21, 36.6, v, (2.2, 2.6, 30), "red", along="u", collide=False)
            f.box(e * 34, 31.6, v, (7, 7, 6), "charcoal", along="u", collide=False)  # counterweight
            for hh in (29.6, 33.6):
                f.box(e * 34, hh, v, (7.3, 1.0, 6.3), "yellow", along="u", collide=False)
            f.tube((e * 34, 35.0, v), (e * 34, 36.0, v), 0.5, "steel")
            # chain from the arm's tip down to the deck edge
            tip = frame(e * 7)
            f.tube((e * 6.5, 35.4, v), (e * 7 - e * half, tip.y - f.y + 1.0, s * (edge + 0.4)), 0.3, "charcoal", seg=6)
            tip.box(0, 1.2, s * (edge + 0.5), (1.2, 2.6, 1.6), "charcoal", along="u", collide=False)  # deck eye
        # overhead portal across the road (28 up: clear of every vehicle)
        f.box(0, 29.0, 0, (4, 4, 2 * tv + tw), "red", along="v")
        f.box(0, 29.0, 0, (4.3, 1.2, 2 * tv + tw - 1), "white", along="v", collide=False)
        f.box(0, 26.2, 0, (3, 1.6, 2 * tv - tw), "red", along="v", collide=False)
        for s in (1, -1):  # corner braces
            f.tube((0, 20.0, s * (tv - tw / 2)), (0, 26.0, s * (tv - tw / 2 - 6)), 0.6, "red", seg=6)
        f.box(0, 31.5, 0, (0.6, 3, 14), "navy", along="v", collide=False)  # blank sign board on the portal
    # red side girders along the lifting span (outside the deck), in pieces following the road's arch
    for s in (1, -1):
        for i in range(4):
            u0, u1 = -half + 2 * half * i / 4, -half + 2 * half * (i + 1) / 4
            a, b = frame(u0), frame(u1)
            pa, pb = a.at(0, 0, s * (edge + 0.4)), b.at(0, 0, s * (edge + 0.4))
            mid = [(pa[c] + pb[c]) / 2 for c in range(3)]
            fdir = (pb[0] - pa[0], pb[1] - pa[1], pb[2] - pa[2])
            ln = math.dist(pa, pb)
            kit.box((mid[0], mid[1] - 1.0, mid[2]), (0.6, 6, ln + 0.3), fdir, "red")
            kit.box((mid[0], mid[1] + 2.2, mid[2]), (1.2, 0.6, ln + 0.3), fdir, "white", collide=False)
    # control hut on a platform beside the far tower
    f = frame(half)
    hv = tv + tw / 2 + 6.5
    g = ctx.ground(*(lambda p: (p[0], p[2]))(f.at(0, 0, hv)))
    bed = g - 3 - f.y
    f.box(0, (bed - 0.5) / 2, hv, (12, -0.5 - bed, 13), "stone", along="v")
    f.box(0, -0.25, hv, (12.6, 0.5, 13.6), "concrete", along="v", collide=False)
    f.box(0, 3.5, hv + 1, (8, 7, 8), "cream", along="v")
    for side in (1, -1):
        f.box(side * 4.05, 4.4, hv + 1, (0.2, 2.6, 6.6), "tint", along="v", collide=False)
        f.box(0, 4.4, hv + 1 + side * 4.05, (6.6, 2.6, 0.2), "tint", along="v", collide=False)
    f.box(0, 2.0, hv - 3.05, (2.2, 4.0, 0.2), "navy", along="v", collide=False)  # door, facing the road
    f.box(0, 7.4, hv + 1, (10, 0.8, 10), "navy", along="v")
    f.cyl(2.5, 10, hv + 2.5, 0.15, 5, "steel", seg=6)
    _railing(f, [(-6, hv - 6.5), (-6, hv + 6.5), (6, hv + 6.5), (6, hv - 6.5)], 0.0)


def harbour_helipad(kit, l, ctx):
    """The harbour master's office: a white two-storey block with navy bands and ribbon windows, an outside stair,
    and a helipad over the whole roof."""
    f, lo = _placed(ctx, l, 23, 18)
    f.k = kit
    W, H = 30.0, 15.0
    f.box(0, (lo - 3 - f.y + 0.6) / 2, 0, (W + 2, 0.6 - (lo - 3 - f.y), W + 2), "stone")  # plinth
    f.box(0, 0.6 + H / 2, 0, (W, H, W), "white")
    for hh, c in ((5.2, "navy"), (12.6, "navy")):
        for s in (1, -1):
            f.box(s * (W / 2 + 0.05), hh, 0, (0.2, 1.0, W + 0.3), c, along="v", collide=False)
            f.box(0, hh, s * (W / 2 + 0.05), (0.2, 1.0, W + 0.3), c, along="u", collide=False)
    for hh in (3.4, 9.4):  # ribbon windows, four sides
        for s in (1, -1):
            f.box(s * (W / 2 + 0.1), hh, 0, (0.2, 2.6, W - 6), "tint", along="v", collide=False)
            f.box(0, hh, s * (W / 2 + 0.1), (0.2, 2.6, W - 6), "tint", along="u", collide=False)
    f.box(W / 2 + 0.15, 2.8, 0, (0.3, 4.4, 4), "teal", along="v", collide=False)  # door
    f.box(W / 2 + 2.0, 5.6, 0, (8, 0.5, 4), "teal", along="u", collide=False)  # canopy
    f.box(W / 2 + 0.2, 7.0, 7.5, (0.3, 2.4, 9), "navy", along="v", collide=False)  # blank sign
    # roof deck and pad: collidable deck, the marking on top
    top = 0.6 + H + 0.6
    f.box(0, top, 0, (W + 6, 1.2, W + 6), "concrete")
    f.cyl(0, top + 0.75, 0, 15.5, 0.3, "charcoal", seg=28)
    f.cyl(0, top + 0.95, 0, 14, 0.2, "yellow", seg=28)
    f.cyl(0, top + 1.1, 0, 12.8, 0.2, "charcoal", seg=28)
    for o in (-3.6, 3.6):
        f.box(o, top + 1.3, 0, (1.8, 0.2, 10), "white", along="v", collide=False)
    f.box(0, top + 1.3, 0, (5.4, 0.2, 1.8), "white", along="v", collide=False)
    for a in range(0, 360, 45):  # edge lights round the pad
        r = 17.3
        f.cyl(math.cos(math.radians(a)) * r, top + 1.0, math.sin(math.radians(a)) * r, 0.5, 0.8, "neongreen", seg=8)
    edge = W / 2 + 3
    for s in (1, -1):  # low safety nets on the deck edge
        f.box(s * (edge - 0.3), top + 1.0, 0, (0.4, 0.8, 2 * edge), "yellow", along="v", collide=False)
        f.box(0, top + 1.0, s * (edge - 0.3), (0.4, 0.8, 2 * edge - 1), "yellow", along="u", collide=False)
    # windsock on a corner
    f.cyl(edge - 1.5, top + 4.5, edge - 1.5, 0.2, 7, "steel", seg=6)
    f.tube((edge - 1.5, top + 7.4, edge - 1.5), (edge - 1.5, top + 7.4, edge - 5.5), 0.7, "orange", seg=8)
    f.tube((edge - 1.5, top + 7.4, edge - 2.8), (edge - 1.5, top + 7.4, edge - 4.1), 0.75, "white", seg=8)
    # outside stair up the +v side: 15 steps of 1.05 rise, a landing at the top
    sv = W / 2 + 3.5
    for i in range(15):
        f.box(-W / 2 + 3 + i * 1.7, 0.6 + (i + 1) * 1.05 - 0.5, sv, (5, 1.0, 1.8), "concrete", along="u")
    f.box(-W / 2 + 3 + 15 * 1.7 + 1.5, top - 0.5, sv, (5, 1.0, 4), "concrete", along="u")
    f.box(-W / 2 + 3 + 7 * 1.7, 0.6 + 8.6, sv + 2.7, (0.4, 1.0, 27.5), "teal", along="u", collide=False, tilt=31.7)
    f.box(-W / 2 + 3 + 7 * 1.7, 0.6 + 7.3, sv + 2.7, (0.3, 16, 0.4), "steel", along="u", collide=False)


def ferry_pier(kit, l, ctx):
    """A concrete ferry pier from the bank out into the water: bollards, a waiting shelter, a lifebuoy post and a
    steel link ramp at the end dipping toward the water for the ferry."""
    x, y, z = l["p"]
    found = _shore(ctx, x, z, want_water=False)
    if found is None:
        print("  Ferry pier: no shore found")
        return
    d, dx, dz = found
    ux, uz = -dx, -dz  # pier runs from the bank out to the water
    lx, lz = x + dx * d, z + dz * d  # first land
    while _on_road(ctx, lx, lz, 1.0) and d > 0:  # back out over the water off the quay asphalt
        d -= 1
        lx, lz = x + dx * d, z + dz * d
    deck = _road_y(ctx, lx, lz, ctx.ground(lx, lz))
    length = max(40.0, min(60.0, d + 12))
    wl = ctx.water(lx + ux * length, lz + uz * length)
    wl = wl if wl is not None else 0.0
    f = F(kit, lx + ux * length / 2, deck, lz + uz * length / 2, ux, uz)
    print(f"  Ferry pier: root {d} studs from the plan spot, {length:.0f} long, deck {deck:.1f}, water {wl:.1f}")
    Wd = 12.0
    f.box(0, -0.6, 0, (Wd, 1.2, length), "concrete")
    for s in (1, -1):
        f.box(0, 0.1, s * (Wd / 2 - 0.4), (0.8, 0.3, length), "yellow", along="u", collide=False)
        f.box(0, -1.6, s * (Wd / 2 - 0.3), (0.6, 1.4, length), "darkbrown", along="u", collide=False)  # fender
    bed = min(ctx.ground(lx + ux * t, lz + uz * t) for t in (length * 0.3, length * 0.7, length)) - 2 - deck
    for t in range(4, int(length) + 1, 8):  # piles
        for s in (1, -1):
            f.cyl(t - length / 2, (bed - 1.2) / 2, s * (Wd / 2 - 1.2), 0.8, -1.2 - bed, "wood", seg=8)
    for t in range(6, int(length) - 2, 8):  # bollards
        for s in (1, -1):
            f.cyl(t - length / 2, 0.8, s * (Wd / 2 - 1.2), 0.55, 1.6, "charcoal", seg=10)
            f.cyl(t - length / 2, 1.75, s * (Wd / 2 - 1.2), 0.8, 0.3, "charcoal", seg=10)
    # waiting shelter near the far end, on the left side, open toward the middle
    su, sv = length / 2 - 12, Wd / 2 - 2.0
    f.box(su, 2.8, sv + 0.9, (10, 5.6, 0.4), "tint", along="u")  # back glass
    for o in (-5, 5):
        f.box(su + o, 2.8, sv - 0.4, (0.5, 5.6, 3.0), "teal", along="v")
    f.box(su, 5.9, sv - 0.4, (12, 0.6, 5.0), "teal", along="u")  # roof
    f.box(su, 6.45, sv - 0.4, (12.4, 0.5, 5.4), "white", along="u", collide=False)
    f.box(su, 0.9, sv + 0.1, (8, 0.4, 1.6), "wood", along="u", collide=False)  # bench
    f.box(su, 4.8, sv + 0.6, (6, 1.6, 0.2), "navy", along="u", collide=False)  # blank timetable board
    # lifebuoy post on the other side
    f.cyl(su, 2.0, -sv, 0.2, 4, "steel", seg=6)
    f.tube((su - 0.2, 3.6, -sv), (su + 0.2, 3.6, -sv), 1.0, "orange", seg=12)
    # link ramp off the end: down toward the water, with a lifting gantry over its hinge
    rl, rw = 14.0, 8.0
    drop = max(1.0, deck - (wl + 1.5))
    tilt = math.degrees(math.atan2(drop, rl))
    f.box(length / 2 + rl / 2 * math.cos(math.radians(tilt)), -0.6 - drop / 2, 0, (rw, 1.0, math.hypot(rl, drop)), "steel", tilt=-tilt)
    for s in (1, -1):
        f.box(length / 2 + rl / 2, -drop / 2 + 0.2, s * (rw / 2 + 0.2), (0.4, 1.0, math.hypot(rl, drop)), "yellow", collide=False, tilt=-tilt)
        f.box(length / 2 + 0.5, 5.5, s * (rw / 2 + 1.2), (1.2, 11, 1.2), "yellow")
    f.box(length / 2 + 0.5, 11.4, 0, (1.4, 1.4, rw + 4), "yellow", along="v", collide=False)
    for s in (1, -1):
        f.tube((length / 2 + 0.5, 11, s * (rw / 2 - 0.5)), (length / 2 + rl - 0.5, -drop + 0.4, s * (rw / 2 - 0.5)), 0.12, "charcoal", seg=4)


def _slipway(kit, f, length, width, h_top, h_toe, bed, colour, ribs):
    """A slab from (u=0, h_top) down to (u=length, h_toe) with kerbs and a footing to the bed. Returns its tilt."""
    drop = h_top - h_toe
    run = math.hypot(length, drop)
    tilt = math.degrees(math.atan2(drop, length))
    f.box(length / 2, (h_top + h_toe) / 2 - 0.6, 0, (width, 1.2, run), colour, tilt=-tilt)
    c, s = math.cos(math.radians(tilt)), math.sin(math.radians(tilt))
    for side in (1, -1):  # kerbs
        f.box(length / 2 + s * 0.5, (h_top + h_toe) / 2 + 0.4 * c, side * (width / 2 + 0.5), (1.0, 2.0, run), "concrete", collide=False, tilt=-tilt)
    for i in range(1, int(run / 3)):  # grip ribs
        t = i * 3
        f.box(t * c + s * 0.1, h_top - t * s + 0.1 * c, 0, (width - 1, 0.2, 0.5), ribs, collide=False, tilt=-tilt)
    for i in range(4):  # footing under it, stepping down to the bed
        u0 = length * i / 4
        top = h_top - drop * (i + 1) / 4 - 1.4
        f.box(u0 + length / 8, (top + bed) / 2, 0, (width + 2, top - bed, length / 4), "stone", collide=False)
    return tilt


def hub_slipway(kit, l, ctx):
    """A concrete slipway off the quay edge down into the harbour, a boat on its trolley halfway down, and a winch
    hut on a piled platform beside the slipway's head with the cable running down."""
    x, y, z = l["p"]
    found = _shore(ctx, x, z, want_water=True)
    d, dx, dz = found
    hx, hz = x + dx * d, z + dz * d  # the quay edge
    while _on_road(ctx, hx, hz, 1.0):
        d += 1
        hx, hz = x + dx * d, z + dz * d
    top = _road_y(ctx, hx, hz, ctx.ground(hx, hz))
    wl = ctx.water(hx + dx * 20, hz + dz * 20) or top - 4
    f = F(kit, hx, top, hz, dx, dz)
    length, width = 32.0, 12.0
    bed = min(ctx.ground(hx + dx * t, hz + dz * t) for t in (8, 16, 32)) - 2 - top
    print(f"  Hub slipway: head {d} studs from the plan spot, top {top:.1f}, water {wl:.1f}")
    tilt = _slipway(kit, f, length, width, 0.0, wl - 3.5 - top, bed, "concrete", "grey")
    s, c = math.sin(math.radians(tilt)), math.cos(math.radians(tilt))
    # a boat on its trolley, halfway down
    bu = 14.0
    bh = -bu * s / c
    f.box(bu, bh + 0.6, 0, (5, 1.0, 8), "charcoal", collide=False, tilt=-tilt)
    f.box(bu, bh + 2.4, 0, (5.4, 2.6, 11), "white", collide=False, tilt=-tilt, bevel=0.4)
    f.box(bu, bh + 2.0, 0, (5.6, 0.6, 11.2), "red", collide=False, tilt=-tilt)
    f.box(bu - 2.0, bh + 4.6, 0, (3.6, 2.0, 3.6), "skyblue", collide=False, tilt=-tilt)
    # winch hut on a piled platform beside the head
    pv = width / 2 + 1.0 + 6.0
    f.box(5, -0.6, pv, (12, 1.2, 10), "concrete", along="u")
    for pu in (1, 9):
        for pvv in (pv - 4.5, pv + 4.5):
            f.cyl(pu, (bed - 1.2) / 2, pvv, 0.7, -1.2 - bed, "wood", seg=8)
    f.box(6, 3.4, pv + 1, (6, 6.8, 6), "blue")
    f.box(6, 7.2, pv + 1, (7.4, 0.8, 7.4), "white")
    f.box(6, 4.2, pv - 2.05, (3.0, 2.0, 0.2), "tint", collide=False)  # window to the slipway
    f.box(9.05, 2.6, pv + 1, (0.2, 4.4, 2.2), "navy", along="v", collide=False)  # door
    f.tube((1.5, 1.6, pv - 3.4), (1.5, 1.6, pv - 0.6), 1.2, "yellow", seg=12)  # winch drum
    f.box(1.5, 1.0, pv - 2.0, (1.4, 2.0, 3.6), "charcoal", along="v", collide=False)
    f.tube((1.5, 2.4, pv - 2.0), (bu - 5.5, bh + 1.5, 0), 0.12, "charcoal", seg=4)
    _railing(f, [(-1, pv + 5), (11, pv + 5), (11, pv - 5)], 0.0)


def lighthouse_view(kit, l, ctx):
    """The approved lighthouse at 2.4x: red and white tapering bands on a concrete base over chunky rocks, a
    watch room, gallery with railing, glowing lantern and red cap. Benches and a coin telescope for the view."""
    f, lo = _placed(ctx, l, 14, 14)
    f.k = kit
    k = 2.4
    rocks = ((0, 0, 26, 24), (6, -5, 14, 12), (-7, 6, 12, 16), (8, 7, 10, 9))
    bottom = lo - 3 - f.y
    for i, (ru, rv, a, b) in enumerate(rocks):
        top = 2.2 if i else 1.2
        f.box(ru, (bottom + top) / 2, rv, (a, top - bottom, b), "stone", along="u" if i % 2 else "v", bevel=0.8 if i == 0 else 0.5, collide=i == 0)
    base_top = 1.2 + 1.5 * k
    f.cyl(0, (1.2 + base_top) / 2, 0, 5 * k, base_top - 1.2, "concrete", collide=True, seg=24)
    band_h = 4.5 * k
    r = 4.2 * k
    for b in range(6):
        r2 = r - 0.32 * k
        f.cyl(0, base_top + band_h * (b + 0.5), 0, r, band_h, "red" if b % 2 == 0 else "white", seg=24, r2=r2)
        r = r2
    tower_top = base_top + band_h * 6
    f.k.boxes.append([round(t, 3) for t in (*f.at(0, (base_top + tower_top) / 2, 0), 3.4 * k * 1.6, tower_top - base_top, 3.4 * k * 1.6, f.ux, 0, f.uz)])
    f.cyl(0, tower_top + 1.5, 0, r, 3.0, "white", seg=24)  # watch room
    gal = tower_top + 3.0
    f.cyl(0, gal + 0.6, 0, 3.2 * k, 1.2, "charcoal", collide=True, seg=24)
    n = 16
    for i in range(n):
        a0, a1 = i / n * math.tau, (i + 1) / n * math.tau
        rr = 3.1 * k - 0.3
        f.box(math.cos(a0) * rr, gal + 2.6, math.sin(a0) * rr, (0.3, 2.8, 0.3), "charcoal", collide=False)
        mu, mv = (math.cos(a0) + math.cos(a1)) / 2 * rr, (math.sin(a0) + math.sin(a1)) / 2 * rr
        f.k.box(f.at(mu, gal + 4.0, mv), (0.4, 0.4, 2 * rr * math.sin(math.pi / n) + 0.3), (f.ux * (-math.sin((a0 + a1) / 2)) + f.vx * math.cos((a0 + a1) / 2), 0, f.uz * (-math.sin((a0 + a1) / 2)) + f.vz * math.cos((a0 + a1) / 2)), "charcoal", False)
    lan = gal + 1.2
    f.cyl(0, lan + 3.6, 0, 2.0 * k, 7.2, "headlight", seg=16)
    for i in range(6):
        a = i / 6 * math.tau
        f.box(math.cos(a) * 2.0 * k, lan + 3.6, math.sin(a) * 2.0 * k, (0.5, 7.2, 0.5), "charcoal", collide=False)
    f.cyl(0, lan + 7.4, 0, 2.2 * k, 0.4, "charcoal", seg=16)
    f.cyl(0, lan + 7.6 + 1.9, 0, 2.4 * k, 3.8, "red", seg=16, r2=0.3 * k)
    f.cyl(0, lan + 11.8, 0, 0.5, 1.4, "charcoal", seg=8)
    # door and slit windows facing +u
    f.box(4.2 * k - 0.1, base_top + 2.6, 0, (0.6, 5.2, 3.2), "navy", along="v", collide=False)
    for hh in (16, 30, 44):
        rr = 4.2 * k - 0.32 * k * hh / band_h
        f.box(rr - 0.05, base_top + hh, 0, (0.4, 2.6, 1.4), "tintdark", along="v", collide=False)
    # the view: benches and a telescope on the rock
    for bv in (-6.5, 6.5):
        f.box(10.5, 1.2 + 0.9, bv, (1.6, 0.4, 4.4), "wood", along="v", collide=False)
        f.box(11.3, 1.2 + 1.6, bv, (0.3, 1.6, 4.4), "wood", along="v", collide=False)
    f.cyl(11, 1.2 + 1.5, 0, 0.25, 3, "steel", seg=6)
    f.tube((10.2, 3.4, 0), (12.2, 3.9, 0), 0.45, "navy", seg=8)


# ------------------------------------------------------------------ gullhaven


def fish_shed(kit, l, ctx):
    """The approved fish market at 1.15x: white posts, pitched teal canopy, navy sign board, three white stalls with
    ice and fish, crates of catch, plus a plank back wall, ice boxes and a fish weathervane on the ridge."""
    s = 1.15
    w, d = 30 * s, 20 * s
    f, lo = _placed(ctx, l, d / 2 + 2, w / 2 + 2)
    f.k = kit
    f.box(0, (lo - 3 - f.y + 0.4) / 2, 0, (d + 2, 0.4 - (lo - 3 - f.y), w + 2), "stone")  # floor and plinth
    ph = 9 * s
    for su in (-1, 0, 1):
        for sv in (-1, 1):
            f.box(su * (w / 2 - 1), 0.4 + ph / 2, sv * (d / 2 - 1), (0.9, ph, 0.9), "white")
    f.box(0, 0.4 + 3.6, -(d / 2 - 0.6), (w - 2, 7.2, 0.6), "wood", along="u")  # plank back wall
    for i in range(-6, 7):
        f.box(i * 2.4, 0.4 + 3.6, -(d / 2 - 0.25), (0.25, 7.2, 0.2), "darkbrown", along="u", collide=False)
    pitch = 14.0
    for sv in (1, -1):  # pitched canopy: each half rises to the ridge
        f.box(0, 10.4 * s + 0.6, sv * d / 4, (w + 2, 0.5, d / 2 + 2), "teal", along="v", tilt=-sv * pitch)
    ridge = 10.4 * s + 0.6 + (d / 4) * math.tan(math.radians(pitch)) + 0.4
    f.box(0, ridge, 0, (1.2, 0.6, w + 2.4), "white", collide=False)
    f.box(0, 12.4 * s, d / 2 + 0.6, (24 * s, 2.6 * s, 0.6), "navy", collide=False)  # sign board
    f.box(0, 12.4 * s - 1.4 * s, d / 2 + 0.95, (24 * s, 0.5, 0.2), "yellow", collide=False)
    for su in (-9 * s, 0, 9 * s):  # stalls with ice and fish
        f.box(su, 0.4 + 1.5 * s, 2 * s, (7 * s, 3 * s, 4 * s), "white")
        f.box(su, 0.4 + 3 * s + 0.25, 2 * s, (6.6 * s, 0.5, 3.6 * s), "lightgrey", collide=False)
        for i in range(5):
            f.box(su - 2.4 * s + i * 1.2 * s, 0.4 + 3 * s + 0.75, 2 * s + (i % 2) * 0.6 - 0.3, (0.7, 0.5, 1.9), "skyblue" if i % 2 else "pink", along="v", collide=False)
    for i in range(6):  # crates of catch
        f.box(-12 * s + i * 4.6 * s, 0.4 + 0.6 * s + (i % 2) * 1.2 * s, -6 * s, (2.4 * s, 1.2 * s, 1.8 * s), "wood", collide=False)
    for su in (-(w / 2 + 0.5), w / 2 + 0.5):  # ice boxes outside the corners
        f.box(su * 0.86, 0.4 + 1.1, d / 2 + 0.2, (3.2, 2.2, 2.2), "white", collide=False)
        f.box(su * 0.86, 0.4 + 2.35, d / 2 + 0.2, (3.4, 0.3, 2.4), "skyblue", collide=False)
    # fish weathervane on the ridge
    f.cyl(0, ridge + 2.2, 0, 0.18, 4, "steel", seg=6)
    f.box(0, ridge + 4.6, 0, (1.0, 1.8, 4.2), "coral", collide=False, bevel=0.3)
    f.box(-2.7, ridge + 4.6, 0, (0.4, 2.4, 1.2), "coral", collide=False)
    f.box(1.6, ridge + 4.9, 0.52, (0.3, 0.3, 0.3), "black", collide=False)


def slipway(kit, l, ctx):
    """A small stone slipway from the beach into the sea, a rowing boat on it, a hand winch at its head and a stack
    of lobster pots with buoys beside it."""
    x, y, z = l["p"]
    found = _shore(ctx, x, z, want_water=False)
    d, dx, dz = found
    ux, uz = -dx, -dz  # head on land, running out to sea
    hx, hz = x + dx * (d + 4), z + dz * (d + 4)
    while _on_road(ctx, hx, hz, 2.0) and d > -10:
        d -= 1
        hx, hz = x + dx * (d + 4), z + dz * (d + 4)
    top = max(ctx.ground(hx, hz), ctx.ground(hx + dx * 4, hz + dz * 4)) + 0.4
    wl = ctx.water(x, z) or 0.0
    f = F(kit, hx, top, hz, ux, uz)
    length, width = 30.0, 10.0
    bed = min(ctx.ground(hx + ux * t, hz + uz * t) for t in (6, 15, 30)) - 2 - top
    print(f"  Slipway: head {d + 4} studs from the plan spot, top {top:.1f}, water {wl:.1f}")
    gb = ctx.ground(hx, hz) - 3 - top
    f.box(-3, (gb - 0.2) / 2, 0, (width + 2, -0.2 - gb, 6), "stone", collide=False)  # head apron into the beach
    tilt = _slipway(kit, f, length, width, 0.0, wl - 3 - top, bed, "stone", "lightgrey")
    s, c = math.sin(math.radians(tilt)), math.cos(math.radians(tilt))
    # rowing boat part way down
    bu = 9.0
    bh = -bu * s / c
    f.box(bu, bh + 1.0, 0, (3.6, 1.6, 8), "red", collide=False, tilt=-tilt, bevel=0.4)
    f.box(bu, bh + 1.75, 0, (3.0, 0.3, 7), "wood", collide=False, tilt=-tilt)
    f.box(bu, bh + 1.6, 0, (3.4, 0.4, 0.8), "wood", along="u", collide=False)
    # hand winch at the head
    wu = -4.5
    for sv in (1.6, -1.6):
        f.box(wu, 1.6, sv, (0.6, 3.2, 0.6), "darkbrown")
    f.tube((wu, 2.4, -1.3), (wu, 2.4, 1.3), 0.7, "wood", seg=10)
    f.tube((wu, 2.4, 1.9), (wu, 2.4, 2.8), 0.15, "steel", seg=6)
    f.box(wu, 2.4, 2.9, (0.3, 1.6, 0.3), "steel", collide=False)
    f.tube((wu + 0.5, 2.4, 0), (bu - 4.0, bh + 1.0, 0), 0.08, "tan", seg=4)
    # lobster pots and buoys beside the head
    pv = width / 2 + 3.5
    for i, (pu, ph) in enumerate(((-4, 0), (-1.6, 0), (0.8, 0), (-2.8, 1.5), (-0.4, 1.5), (-1.6, 3.0))):
        f.box(pu, 0.65 + ph, pv, (2.2, 1.3, 1.6), "wood" if i % 2 else "tan", along="v", collide=False)
        f.box(pu, 0.65 + ph, pv, (2.3, 0.2, 1.7), "darkgreen", along="v", collide=False)
    for i, bv in enumerate((pv + 2.4, pv + 3.6)):
        f.cyl(-3 + i * 1.5, 0.7, bv, 0.6, 1.4, "orange" if i else "yellow", seg=10)


PIECES = {
    "Drawbridge": drawbridge,
    "Harbour helipad": harbour_helipad,
    "Ferry pier": ferry_pier,
    "Hub slipway": hub_slipway,
    "Lighthouse view": lighthouse_view,
    "Fish shed": fish_shed,
    "Slipway": slipway,
}
