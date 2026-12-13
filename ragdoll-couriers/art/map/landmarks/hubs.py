"""Hub set pieces: the Wobble Works tuning garage, one model at each of the three hubs. It rebuilds the approved
Hub_Garage (art/assets/landmarks.py _garage) at 1.5x: blue walls, a white roof band, three dark bay doors with
neon strips, a navy sign board and painted bay lines on the apron. Its drive-in bay (the tuning prompt, vault:
Tuning Garage) sits in front of the middle door; WorldBuilder turns `kit.bays` into GarageBaySpot parts."""

import math

S = 1.5
W, D, H = 40 * S, 24 * S, 14 * S  # along the street, deep, tall
APRON = 20 * S  # tarmac in front of the doors
BAY = 14 * S  # the bay spot's distance in front of the door wall (the old map's 26 from the middle, less 12)


DRIVE = 40 * 1.5 + 2  # driveway width: the whole forecourt opens onto the street


def driveway(kit, ctx, at, ux, uz, fx, fz, y, v0):
    """A tarmac drive from the apron's front edge (v0 ahead of the building's middle) onto the street: it runs
    until it is on a road's surface, eases from the apron's height to the road's, and carries kerbs either side
    and an IN arrow. Collidable, so WorldBuilder clears any trees or lamps standing on it."""
    road_y, end = None, None
    for r in range(0, 160):
        px, _, pz = at(0, 0, v0 + r)
        hit = ctx.index.covering(px, pz, None, -1.0)  # well onto the asphalt, not just the kerb
        if hit:
            road_y, end = min(hit.values())[1], r + 2  # run 2 studs onto the road surface
            break
    if road_y is None:
        print("  Wobble Works: no road within 160 studs ahead, no driveway")
        return
    top0, top1 = y + 0.5, road_y + 0.05  # apron top, road surface
    length = end + 1
    mid = v0 + length / 2 - 1
    rise = top1 - top0
    pitch = math.atan2(rise, length)
    slope = math.hypot(length, rise)
    cx, _, cz = at(0, 0, mid)
    fy = math.sin(pitch)
    f3 = (fx * math.cos(pitch), fy, fz * math.cos(pitch))
    ymid = (top0 + top1) / 2
    # the drive: 1.2 thick, its top on the line from apron to road
    kit.box((cx, ymid - 0.6, cz), (DRIVE, 1.2, slope), f3, "asphalt")
    # under it, fill down to the ground so the drive never floats over a dip
    low = min(ctx.ground(*at(0, 0, v0 + t)[::2]) for t in (0, length / 2, length))
    if low < min(top0, top1) - 1.5:
        kit.box((cx, (low + min(top0, top1)) / 2 - 1, cz), (DRIVE + 2, min(top0, top1) - low, length), (fx, 0, fz), "concrete")
    # kerbs either side, stopping short of the street so the mouth stays open
    for s in (-1, 1):
        kx, _, kz = at(s * (DRIVE / 2 + 0.6), 0, mid - 1.5)
        kit.box((kx, ymid + 0.2, kz), (1.2, 0.9, slope - 4), f3, "concrete", collide=False)
    # white edge lines and an IN arrow pointing at the doors
    for s in (-1, 1):
        lx, _, lz = at(s * (DRIVE / 2 - 1), 0, mid)
        kit.box((lx, ymid + 0.04, lz), (0.5, 0.1, slope - 3), f3, "white", collide=False)
    ax, _, az = at(0, 0, mid + 2)
    ay = top0 + rise * ((mid + 2 - v0) / length) + 0.05
    kit.box((ax, ay, az), (1.0, 0.1, 6), f3, "white", collide=False)  # shaft
    tx, tz = ax - fx * 3.5, az - fz * 3.5  # the tip, toward the doors
    for s in (-1, 1):  # head: two bars running back and out from the tip
        dx, dz = fx + ux * s, fz + uz * s
        n = math.hypot(dx, dz)
        dx, dz = dx / n, dz / n
        kit.box((tx + dx * 1.8, ay + 0.15, tz + dz * 1.8), (0.9, 0.1, 3.6), (dx, 0, dz), "white", collide=False)
    print(f"  Wobble Works: driveway {length:.0f} studs to the road, drop {rise:+.1f}")


def wobble_works(kit, l, ctx):
    x0, y0, z0 = l["p"]
    gx, gz = ctx.grid_dir(x0, z0)
    half_w = (D + APRON) / 2 + 2  # deep: building plus apron
    half_l = W / 2 + 3

    def road_dist(x, z, fx, fz, reach):  # how far past the front of the footprint the nearest road is
        for r in range(0, 160, 2):
            px, pz = x + fx * (reach + r), z + fz * (reach + r)
            if ctx.index.covering(px, pz, None, 0.5):
                return r
        return 999

    # the doors face the street: of the four grid directions, the one with a road nearest in front (hubs sit in
    # parks, so the plan's own facing can point the apron into the trees)
    best = None
    for fx, fz in ((-gz, gx), (gz, -gx), (gx, gz), (-gx, -gz)):
        ux, uz = fz, -fx  # u along the frontage
        x, y, z = ctx.clear_spot(x0, y0, z0, ux, uz, fx, fz, half_w, half_l, 140)
        d = road_dist(x, z, fx, fz, half_w) + 0.5 * math.hypot(x - x0, z - z0)
        if best is None or d < best[0]:
            best = (d, fx, fz, ux, uz, x, y, z)
    _, fx, fz, ux, uz, x, y, z = best
    print(f"  Wobble Works: moved {math.hypot(x - x0, z - z0):.0f} studs off the plan spot, road {best[0]:.0f} ahead")
    # the footprint's centre splits building (back) and apron (front)
    bx, bz = x - fx * APRON / 2, z - fz * APRON / 2
    # floor at the street's pavement height (clear_spot's y), so vehicles drive straight onto the apron; on a
    # slope the uphill back wall sinks into the ground and the plinth fills down to the lowest ground
    lo = min(ctx.ground(x + ux * a + fx * b, z + uz * a + fz * b) for a in (-W / 2, 0, W / 2) for b in (-half_w, 0, half_w))

    def at(u, h, v):  # u along the street, v toward the street (front), h up from y; centred on the building
        return (bx + ux * u + fx * v, y + h, bz + uz * u + fz * v)

    def box(u, h, v, size_u, size_h, size_v, col, collide=True, bevel=0.0):
        kit.box(at(u, h, v), (size_v, size_h, size_u), (ux, 0, uz), col, collide, bevel)

    # plinth under building and apron, down past the lowest ground so slopes don't leave it floating
    depth = y - lo + 3
    box(0, -depth / 2 + 0.2, APRON / 2, W + 4, depth + 0.4, D + APRON + 4, "concrete")
    box(0, 0.45, D / 2 + APRON / 2 + 0.5, W + 2, 0.1, APRON + 1, "asphalt", collide=False)  # apron tarmac
    driveway(kit, ctx, at, ux, uz, fx, fz, y, D / 2 + APRON + 1)
    # body (the approved Paint box, blue) and the white roof band
    box(0, H / 2 + 0.4, 0, W, H, D, "blue", bevel=0.3 * S)
    box(0, H + 0.4 + 0.75, 0, W + 1.5, 1.5, D + 1.5, "white", bevel=0.3 * S)
    for bu in (-12 * S, 0, 12 * S):  # three bays: frame, dark door, neon strip
        box(bu, 0.4 + 4.5 * S, D / 2 + 0.3, 10.5 * S, 9 * S, 0.6, "charcoal", collide=False, bevel=0.1)
        box(bu, 0.4 + 4.2 * S, D / 2 + 0.65, 9.6 * S, 8.4 * S, 0.3, "black", collide=False)
        for i in range(1, 6):  # roller-door slats
            box(bu, 0.4 + i * 1.5 * S, D / 2 + 0.85, 9.4 * S, 0.12, 0.1, "charcoal", collide=False)
        box(bu, 0.4 + 9.2 * S, D / 2 + 0.5, 10.5 * S, 0.8 * S, 0.8, "neonblue", collide=False, bevel=0.1)
        for s in (-1, 1):  # bay lines either side of each door
            box(bu + s * 5.25 * S, 0.53, D / 2 + APRON / 2 + 0.5, 0.6 * S, 0.08, APRON - 2, "white", collide=False)
    box(0, 0.4 + 11.6 * S, D / 2 + 0.5, 26 * S, 3.4 * S, 0.8 * S, "navy", collide=False, bevel=0.2)  # sign board
    box(0, 0.4 + 11.6 * S, D / 2 + 0.5 + 0.45 * S, 24 * S, 2.6 * S, 0.1, "white", collide=False)  # blank sign face
    # rooftop: AC units and a beacon, so it reads from the air too
    for au in (-W / 4, W / 4):
        box(au, H + 2.9, -D / 6, 6, 2.6, 5, "lightgrey", collide=False, bevel=0.3)
    kit.cyl(at(0, H + 2.3, -D / 4), 0.6, 3, "steel")
    kit.cyl(at(0, H + 4.1, -D / 4), 1.1, 1.2, "neonorange")
    # the drive-in bay: in front of the middle door, facing the door
    bay = at(0, 0.5, D / 2 + BAY)
    kit.bays = getattr(kit, "bays", [])
    kit.bays.append([round(v, 3) for v in (*bay, -fx, -fz)])


PIECES = {"Wobble Works": wobble_works}
