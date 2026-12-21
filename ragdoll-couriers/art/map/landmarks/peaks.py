"""Mountain set pieces (vault/Plans/Retention Plan.md, "the mountains"): Stillwater Dam on the lake's rock lip, the
Deepdelve Mine head inside the switchbacks, Tarn Falls off the tarn's cliff and the Highpoint Lookout on the summit.
They aren't plan landmarks: EXTRA places them, on their own "peaks" sheet (one FBX, World_peaks_lm_*). Each has a
door (kit.doors): WorldBuilder makes it a Mountain address. Coordinates are plan studs (Roblox local)."""

import math

from landmarks.mountains import Site
from world_roads import to_blender

TOP = 142.0  # dam crest: the lake stands at 137 on a plateau at 138
LAKE_X0, LAKE_X1, LAKE_Z = 3648, 3848, 1884  # the plateau's span at the crest line
WEIR0, WEIR1 = 3734, 3762
TARN = 386.6  # the tarn's surface
FALLS = ((4893, 1150), (0.64, 0.77))  # its lowest rim, and downhill from there over the cliff


def lists(kit):
    for name in ("carve", "signs", "doors"):
        if not hasattr(kit, name):
            setattr(kit, name, [])


def norm(*v):
    ln = math.sqrt(sum(c * c for c in v))
    return tuple(c / ln for c in v)


def sign(kit, p, face, w, h, text, colour="ffffff", board="navy", posts=False):
    """A board (mesh) with lettering (WorldBuilder SurfaceGui) on the side `face` (x, z) looks to."""
    fx, fz = norm(face[0], face[1])
    kit.box(p, (w + 0.6, h + 0.6, 0.4), (fx, 0, fz), board, collide=False)
    kit.signs.append([round(v, 3) for v in (p[0] + fx * 0.25, p[1], p[2] + fz * 0.25, fx, fz, w, h)] + [text, colour])


def door(kit, s, a, b, name):
    x, y, z = s.P(a, b, 0)
    kit.doors.append([round(x, 2), round(y + 0.4, 2), round(z, 2), name])


def house(s, a, b, su, sv, sh, wall, roof, name, colour="navy"):
    """A flat-roofed block, front (-v) with a door, two windows and a lettered board; its door is an address."""
    s.box(a, b, 0.4 + sh / 2, su, sv, sh, wall)
    s.box(a, b, 0.4 + sh + 0.3, su + 1, sv + 1, 0.6, roof)
    f = b - sv / 2
    s.box(a, f - 0.1, 0.4 + 2.2, 3, 0.2, 4.4, "darkbrown", collide=False)
    for o in (-su / 2 + 2.5, su / 2 - 2.5):
        s.box(a + o, f - 0.1, 0.4 + 3.4, 2.6, 0.2, 2.2, "glass", collide=False)
    (vx, vz) = s.v
    sign(s.kit, s.P(a, f - 0.4, 0.4 + sh - 1.2), (-vx, -vz), min(su - 1, 14), 1.6, name, board=colour)
    door(s.kit, s, a, f - 3, name)


def dam(kit, ctx):
    """A concrete gravity dam wrapped round the lake's plateau: crest with parapets and lamps, a weir in the middle
    feeding a spillway chute down the face into a plunge pool, a valve tower in the lake with a footbridge, end
    abutments down to the valley sides, and a control house by the road below. Terrain in front of the face is cut
    back to it."""
    d = norm(0, -2, 1)  # down the face, south
    n = norm(0, 1, 2)  # out of the face
    top_z = LAKE_Z + 5

    def foot(x):
        """Length down the face to where it meets the valley floor at x."""
        for k in range(4, 200):
            y, z = TOP + d[1] * k, top_z + d[2] * k
            g = ctx.ground(x, z)
            if g < 130 and y <= g - 2:
                return k
        return 200

    def on_face(x, t, out=0.0):
        return (x, TOP + d[1] * t + n[1] * out, top_z + d[2] * t + n[2] * out)

    # crest: two sections and a lower weir between, parapets and lamps on the sections
    for a, b, top in ((LAKE_X0, WEIR0, TOP), (WEIR0, WEIR1, 139.0), (WEIR1, LAKE_X1, TOP)):
        kit.box(((a + b) / 2, top - 5, LAKE_Z), (10, 10, b - a), (1, 0, 0), "concrete")
        if top == TOP:
            for side in (-4.6, 4.6):
                kit.box(((a + b) / 2, TOP + 0.6, LAKE_Z + side), (0.8, 1.2, b - a), (1, 0, 0), "lightgrey")
            for x in range(a + 12, b - 4, 26):
                kit.cyl((x, TOP + 4.2, LAKE_Z + 4.6), 0.25, 6, "steel")
                kit.box((x, TOP + 7.4, LAKE_Z + 4.0), (0.6, 0.5, 1.6), (0, 0, 1), "headlight", collide=False)
    kit.box(((WEIR0 + WEIR1) / 2, 139.3, LAKE_Z), (9.6, 0.5, WEIR1 - WEIR0), (1, 0, 0), "water", collide=False)
    # the face, in 10-stud columns down to the valley floor at each, with terrain cut back in front of it
    mid_len = 0
    for x0 in range(LAKE_X0, LAKE_X1, 10):
        x = x0 + 5
        L = foot(x) + 2
        c = on_face(x, L / 2, -1)
        kit.box(c, (10, 2, L), d, "concrete")
        # from 5 behind the face: voxels are 4, and a part-filled one straddling the face pokes through it
        kit.carve.append([round(v, 3) for v in (*on_face(x, L / 2 - 2, 8.5), 14, 27, L - 4, *d)])
        if WEIR0 <= x <= WEIR1:
            mid_len = max(mid_len, L)
    for x in range(LAKE_X0 + 20, LAKE_X1 - 10, 40):  # buttress ribs
        if WEIR0 - 3 < x < WEIR1 + 3:
            continue
        L = foot(x)
        kit.box(on_face(x, L / 2, 1.2), (3, 2.4, L), d, "lightgrey", collide=False)
    # spillway: a chute proud of the face between walls, water down it, foam and a plunge pool at the foot
    cx = (WEIR0 + WEIR1) / 2
    w = WEIR1 - WEIR0
    kit.box(on_face(cx, mid_len / 2, 0.3), (w, 0.6, mid_len), d, "concrete", collide=False)
    kit.box(on_face(cx, mid_len / 2, 0.8), (w - 3, 0.4, mid_len), d, "water", collide=False)
    for o in (-w / 2 + 0.75, w / 2 - 0.75):
        kit.box(on_face(cx + o, mid_len / 2, 1.5), (1.5, 3, mid_len), d, "lightgrey")
    fx, fy, fz = on_face(cx, mid_len)
    pz = fz + 14
    g = min(ctx.ground(cx + dx, pz + dz) for dx in (-12, 0, 12) for dz in (-12, 0, 12))
    kit.cyl((cx, g + 0.3, pz), 15, 0.8, "water")
    kit.cyl((cx, g + 0.8, pz - 9), 6, 0.3, "white")
    kit.carve.append([round(v, 3) for v in (cx, g + 12.6, pz, 36, 24, 36, 0, 0, 1)])
    for k in range(12):
        a = k * math.tau / 12
        r = 16 + (k % 3)
        kit.m.rock(2 + (k * 7 % 5) * 0.4, to_blender((cx + math.cos(a) * r, g + 0.5, pz + math.sin(a) * r)), "stone", seed=k)
    for k in range(5):  # foam where the chute hits the pool
        kit.box((cx - 8 + k * 4, g + 1.2, fz + 3 + (k % 2) * 2), (3, 1.2, 3), (1, 0, 0), "white", collide=False, bevel=0.4)
    # end abutments down to the valley sides
    for x, side in ((LAKE_X0 - 4, -1), (LAKE_X1 + 4, 1)):
        gw = min(ctx.ground(x + side * 6, LAKE_Z + dz) for dz in (-6, 0, 6))
        kit.box((x, (TOP + gw - 4) / 2, LAKE_Z), (8, TOP - gw + 4, 14), (0, 0, 1), "concrete")
    # valve tower in the lake, footbridge to the crest
    tx, tz = 3796, 1852
    kit.cyl((tx, 139, tz), 5, 22, "concrete", collide=True)
    kit.cyl((tx, 150.5, tz), 6, 1, "charcoal")
    for a in range(4):
        ang = a * math.pi / 2
        kit.box((tx + math.cos(ang) * 5.05, 146, tz + math.sin(ang) * 5.05), (1.6, 2, 0.2), (math.cos(ang), 0, math.sin(ang)), "glass", collide=False)
    kit.box((tx, TOP + 0.2, (tz + 5 + LAKE_Z - 5) / 2), (3, 0.4, LAKE_Z - tz - 10), (0, 0, 1), "steel")
    for o in (-1.4, 1.4):
        kit.box((tx + o, TOP + 1.3, (tz + 5 + LAKE_Z - 5) / 2), (0.2, 0.2, LAKE_Z - tz - 10), (0, 0, 1), "yellow", collide=False)
    # control house by the dam road below the east end
    s = Site(kit, ctx, {"n": "Stillwater Dam", "p": [3866, ctx.ground(3866, 1975), 1975]}, 8, 10, 90)
    s.plinth(24, 20, "concrete")
    house(s, 0, 1, 18, 11, 8, "concrete", "charcoal", "Stillwater Dam")
    s.done()


def mine(kit, ctx):
    """Deepdelve Mine: a rusty steel headframe over the shaft with sheave wheels and cables to the winding house, a
    track with ore carts, and a spoil heap, on a levelled pad inside the switchbacks."""
    s = Site(kit, ctx, {"n": "Deepdelve Mine", "p": [4125, ctx.ground(4125, 1525), 1525]}, 18, 26, 140)
    s.plinth(54, 38, "concrete")
    # cut the hillside back off the pad: snow buried the winding house's door and the headframe's feet
    kit.carve.append([round(v, 3) for v in (*s.P(0, 0, 15.4), 60, 30, 44, s.v[0], 0, s.v[1])])
    a, b, H = -12, 4, 30
    for dx in (-1, 1):
        for dy in (-1, 1):
            s.tube((a + dx * 4.5, b + dy * 4.5, 0.4), (a + dx * 2, b + dy * 2, H), 0.5, "rust")
    for h in range(6, H, 7):
        e = 4.5 - 2.5 * h / H
        for o in (-e, e):
            s.box(a, b + o, h, 2 * e, 0.4, 0.4, "rust", collide=False)
            s.box(a + o, b, h, 0.4, 2 * e, 0.4, "rust", collide=False)
    s.box(a, b, H + 0.3, 6, 6, 0.6, "steel")
    for o in (-1.2, 1.2):
        s.log(a, b + o, H + 3.4, 3.2, 0.6, "charcoal", d=(0, 1), seg=20)
    s.log(a, b, H + 3.4, 0.6, 3.6, "steel", d=(0, 1))
    for dx in (-1, 1):  # back-stays to the ground on the winding house side
        s.tube((a + 2, b + dx * 2, H), (a + 9, b + dx * 4, 0.4), 0.4, "rust")
    s.box(a, b, 0.65, 6, 6, 0.1, "black", collide=False)  # the shaft
    for o in (-3.2, 3.2):
        s.box(a, b + o, 1.0, 6.8, 0.4, 0.8, "yellow", collide=False)
        s.box(a + o, b, 1.0, 0.4, 6.8, 0.8, "yellow", collide=False)
    # winding house, its stack, and the cables up to the wheels
    house(s, 12, 4, 16, 12, 9, "brick", "charcoal", "Deepdelve Mine", "darkbrown")
    s.cyl(17, 8, 0.4 + 9 + 4, 1.0, 8, "brick")
    for o in (-1.2, 1.2):
        s.tube((4, 4 + o, 7), (a + 3.2, b + o, H + 3.4), 0.15, "charcoal", seg=6)
    # a track across the pad with two ore carts
    for o in (-0.75, 0.75):
        s.box(-3, -11 + o, 0.55, 46, 0.2, 0.3, "steel", collide=False)
    for k in range(-25, 20, 3):
        s.box(k, -11, 0.45, 0.6, 2.6, 0.1, "darkbrown", collide=False)
    for ca in (-18, 4):
        s.box(ca, -11, 1.9, 3.2, 2.4, 1.6, "rust")
        for wa in (-1, 1):
            for wb in (-1.25, 1.25):
                s.log(ca + wa, -11 + wb, 0.9, 0.45, 0.3, "charcoal", d=(0, 1))
        s.kit.check()
        s.kit.m.rock(1.1, to_blender(s.P(ca, -11, 2.8)), "charcoal", scale=(1.2, 1, 0.6), seed=ca)
    s.kit.check()
    s.kit.m.rock(12, to_blender(s.P(-24, 14, -2)), "stone", scale=(1.4, 1, 0.5), seed=3)
    s.done()


def falls(kit, ctx):
    """Tarn Falls: a channel cut through the tarn's rim, the water over the cliff, a cascade down the slope to a
    pool, rocks along both banks, foam at the foot, and a ranger hut beside the pool."""
    (x0, z0), (ux, uz) = FALLS
    sx, sz = -uz, ux
    pts = []
    for t in range(-6, 134, 4):
        x, z = x0 + ux * t, z0 + uz * t
        pts.append((x, z, min(ctx.ground(x, z) + 0.7, TARN) if t < 38 else ctx.ground(x, z) + 0.7))
    for k in range(1, len(pts)):  # the water never runs uphill
        if pts[k][2] > pts[k - 1][2]:
            pts[k] = (pts[k][0], pts[k][1], pts[k - 1][2])
    left = [to_blender((x + sx * 4, y, z + sz * 4)) for x, z, y in pts]
    right = [to_blender((x - sx * 4, y, z - sz * 4)) for x, z, y in pts]
    kit.check()
    kit.m.strip(left, right, "water", thickness=0.8)
    for (xa, za, ya), (xb, zb, yb) in zip(pts, pts[1:]):  # a channel: no terrain over the water
        dx, dy, dz = xb - xa, yb - ya, zb - za
        ln = math.sqrt(dx * dx + dy * dy + dz * dz)
        kit.carve.append([round(v, 3) for v in ((xa + xb) / 2, (ya + yb) / 2 + 4, (za + zb) / 2, 10, 14, ln + 1, dx / ln, dy / ln, dz / ln)])
    for k, (x, z, y) in enumerate(pts[1::2]):  # rocks on the banks
        for side in (-1, 1):
            r = 1.6 + ((k * 5 + side) % 4) * 0.5
            px, pz = x + sx * side * (6 + r * 0.6), z + sz * side * (6 + r * 0.6)
            kit.check()
            kit.m.rock(r, to_blender((px, ctx.ground(px, pz) + r * 0.3, pz)), "stone" if k % 2 else "grey", seed=k * 2 + side)
    drop = max(range(1, len(pts)), key=lambda k: pts[k - 1][2] - pts[k][2])  # the fall: foam at its lip and foot
    for k, col in ((drop, "white"), (drop + 1, "white"), (drop - 1, "white")):
        x, z, y = pts[min(k, len(pts) - 1)]
        kit.check()
        kit.m.sphere(3.2, to_blender((x, y + 0.6, z)), col, scale=(1.4, 1.4, 0.35), segments=12, rings=6)
    x, z, y = pts[-1]
    kit.cyl((x + ux * 6, y - 0.3, z + uz * 6), 10, 0.8, "water")
    kit.carve.append([round(v, 3) for v in (x + ux * 6, y + 6, z + uz * 6, 26, 12, 26, 0, 0, 1)])
    hx, hz = x + sx * 22, z + sz * 22
    s = Site(kit, ctx, {"n": "Tarn Falls", "p": [hx, ctx.ground(hx, hz), hz]}, 7, 8, 40)
    s.plinth(18, 16, "stone")
    house(s, 0, 0, 12, 9, 7, "wood", "darkgreen", "Tarn Falls Ranger Hut", "darkgreen")
    s.done()


def lookout(kit, ctx):
    """Highpoint Lookout: a timber fire-lookout on the summit, four splayed legs with cross braces and a ladder, a
    glazed cabin under a red pyramid roof, a flag, and a ticket hut at the foot."""
    s = Site(kit, ctx, {"n": "Highpoint Lookout", "p": [4616, ctx.ground(4616, 1192), 1192]}, 10, 14, 60)
    s.plinth(30, 22, "stone")
    F = 20.4  # cabin floor
    for dx in (-1, 1):
        for dy in (-1, 1):
            s.tube((dx * 6.5, dy * 6.5, 0.4), (dx * 4.5, dy * 4.5, F), 0.6, "wood")
            s.coll(dx * 5.5, dy * 5.5, F / 2, 1.2, 1.2, F)
    for o in (-1, 1):  # cross braces on each side
        s.tube((-6.5, o * 6.5, 0.6), (4.5, o * 4.5, F - 0.4), 0.25, "wood", seg=6)
        s.tube((6.5, o * 6.5, 0.6), (-4.5, o * 4.5, F - 0.4), 0.25, "wood", seg=6)
        s.tube((o * 6.5, -6.5, 0.6), (o * 4.5, 4.5, F - 0.4), 0.25, "wood", seg=6)
        s.tube((o * 6.5, 6.5, 0.6), (o * 4.5, -4.5, F - 0.4), 0.25, "wood", seg=6)
    for o in (-0.6, 0.6):  # ladder up the front
        s.box(o, -5.8, F / 2 + 0.4, 0.2, 0.2, F, "darkbrown", collide=False)
    for h in range(2, int(F), 2):
        s.box(0, -5.8, h, 1.4, 0.15, 0.15, "darkbrown", collide=False)
    s.box(0, 0, F, 12, 12, 0.8, "wood")
    s.box(0, 0, F + 1.4, 10, 10, 2, "darkbrown")
    s.box(0, 0, F + 3.9, 9.8, 9.8, 3, "glass", collide=False)
    for dx in (-1, 1):
        for dy in (-1, 1):
            s.box(dx * 4.7, dy * 4.7, F + 3.9, 0.6, 0.6, 3, "wood", collide=False)
    s.coll(0, 0, F + 3.9, 10, 10, 3)
    ux, uz = s.u
    yaw = math.degrees(math.atan2(-uz, ux))
    s.kit.check()
    s.kit.m.cyl(8.6, 3.6, to_blender(s.P(0, 0, F + 5.4 + 1.8)), "red", rot=(0, 0, yaw + 45), segments=4, bevel=0, r2=0.3)
    s.cyl(0, 0, F + 10.5, 0.15, 6, "steel")
    s.box(1.3, 0, F + 12.6, 2.4, 0.1, 1.4, "red", collide=False)
    house(s, 11, -2, 7, 6, 5, "wood", "red", "Highpoint Lookout", "red")
    for k, (a, b) in enumerate(((-12, 6), (-11, -7), (13, 8))):
        s.kit.check()
        s.kit.m.rock(2.2 + k * 0.6, to_blender(s.P(a, b, 0.2)), "stone", seed=40 + k)
    s.done()


def build(kit, l, ctx):
    lists(kit)
    {"Stillwater Dam": dam, "Deepdelve Mine": mine, "Tarn Falls": falls, "Highpoint Lookout": lookout}[l["n"]](kit, ctx)


EXTRA = [{"n": n, "k": "peak", "p": [0, 0, 0], "r": 10, "s": "peaks"} for n in ("Stillwater Dam", "Deepdelve Mine", "Tarn Falls", "Highpoint Lookout")]
PIECES = {l["n"]: build for l in EXTRA}
