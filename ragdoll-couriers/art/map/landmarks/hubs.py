"""Hub set pieces: the Wobble Works tuning garage, one model at each of the three hubs. It rebuilds the approved
Hub_Garage (art/assets/landmarks.py _garage) at 1.5x: blue walls, a white roof band, three dark bay doors with
neon strips, a navy sign board and painted bay lines on the apron. Its drive-in bay (the tuning prompt, vault:
Tuning Garage) sits in front of the middle door; WorldBuilder turns `kit.bays` into GarageBaySpot parts."""

import math

S = 1.5
W, D, H = 40 * S, 24 * S, 14 * S  # along the street, deep, tall
APRON = 20 * S  # tarmac in front of the doors
BAY = 14 * S  # the bay spot's distance in front of the door wall (the old map's 26 from the middle, less 12)


def wobble_works(kit, l, ctx):
    x0, y0, z0 = l["p"]
    ux, uz = ctx.grid_dir(x0, z0)
    vx, vz = -uz, ux
    half_w = (D + APRON) / 2 + 2  # across the street: building plus apron
    x, y, z = ctx.clear_spot(x0, y0, z0, ux, uz, vx, vz, half_w, W / 2 + 3, 140)
    print(f"  Wobble Works: moved {math.hypot(x - x0, z - z0):.0f} studs off the plan spot")

    def road_dist(sign):  # how far the nearest road is past the footprint on the +v (sign 1) or -v side
        for r in range(0, 80, 2):
            px, pz = x + vx * sign * (half_w + r), z + vz * sign * (half_w + r)
            if ctx.index.covering(px, pz, None, 0.5):
                return r
        return 999

    f = 1 if road_dist(1) <= road_dist(-1) else -1  # the doors face the street
    fx, fz = vx * f, vz * f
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
