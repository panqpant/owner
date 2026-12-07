"""Vehicles. Blender frame: +Y front, +Z up, origin = the invisible physics body centre.
Ground is at z = -1.8 for every vehicle, matching the kill test's ride height.

Parts per vehicle:
  Paint  - panels that take the vehicle's colour (in Roblox: no texture, Color set per vehicle/paint job).
           Modelled in the factory colour so previews look like the game.
  Body   - everything else that doesn't move (textured: trims, chrome, the courier box, badges)
  wheels - one part each, centred on the hub so code can spin them

Style (v2, Dec 2026): chunky toy proportions, soft rounded panels, two-tone trims in cream, and a
branded courier box (coloured body, reflective band, round badge with a parcel on it) so every vehicle
reads as "delivery" from the chase camera. Seat, wheels, suspension points and cargo space are the same
as v1: only the looks changed, so handling and parcel fit are untouched.
"""

import math

from lib import Mesh

GROUND = -1.8
FACTORY = {"Moped": "coral", "StuntBike": "lime", "Scooter": "red", "EBike": "blue", "CargoBike": "green", "Van": "orange", "RocketScooter": "purple"}


def _wheel(name, r, w, y, x=0.0, hub="chrome", cap="white"):
    """A fat toy tyre with a coloured hub and a cap, so the spin reads."""
    m = Mesh(name).tire(r, w, (0, 0, 0), "rubber", hub)
    for sx in (-1, 1):
        m.cyl(r * 0.24, 0.06, (sx * w * 0.5, 0, 0), cap, rot=(0, 90, 0), segments=16, bevel=0.02)
        for k in range(5):  # five lugs: the spin shows even on a plain hub
            a = k * math.tau / 5
            m.cyl(0.05, 0.05, (sx * w * 0.5, math.cos(a) * r * 0.36, math.sin(a) * r * 0.36), "charcoal", rot=(0, 90, 0), segments=8, bevel=0)
    return m.done((x, y, GROUND + r))


def _meta(seat, anchor, wheels, rays, capacity=1, size_class=1, extra=None):
    """Positions in Roblox vehicle space (x right, y up, -z forward)."""
    rb = lambda v: [round(v[0], 3), round(v[2], 3), round(-v[1], 3)]
    m = {
        "seat": rb(seat),
        "parcelAnchors": [rb(a) for a in anchor],
        "wheels": {n: {"centre": rb(c), "radius": r} for n, (c, r) in wheels.items()},
        "rayPoints": [rb(p) for p in rays],
        "capacity": capacity,
        "sizeClass": size_class,
        "rideHeight": 2.2,
        "groundY": GROUND,
    }
    m.update(extra or {})
    return m


def _badge(m: Mesh, loc, facing, r=0.42, ring="white", disc="red"):
    """The courier logo: a round badge with a little taped parcel on it. `facing` is the outward axis:
    "+x", "-x", "+y" or "-y"."""
    rot = {"+x": (0, 90, 0), "-x": (0, -90, 0), "+y": (-90, 0, 0), "-y": (90, 0, 0)}[facing]
    out = {"+x": (1, 0, 0), "-x": (-1, 0, 0), "+y": (0, 1, 0), "-y": (0, -1, 0)}[facing]
    x, y, z = loc
    at = lambda d: (x + out[0] * d, y + out[1] * d, z + out[2] * d)
    m.cyl(r, 0.06, at(0.03), ring, rot=rot, segments=24, bevel=0.02)
    m.cyl(r * 0.82, 0.06, at(0.07), disc, rot=rot, segments=24, bevel=0.02)
    # the parcel: a cardboard square, a tape cross
    side = r * 0.72
    flat = (side, side, 0.06) if facing in ("+y", "-y") else (0.06, side, side)
    if facing in ("+y", "-y"):
        m.box((side, 0.06, side), at(0.11), "cardboard", bevel=0.02)
        m.box((side * 1.02, 0.07, side * 0.16), at(0.13), "tape", bevel=0)
        m.box((side * 0.16, 0.07, side * 1.02), at(0.14), "tape", bevel=0)  # a hair in front: the crossed strips z-fought
    else:
        m.box((0.06, side, side), at(0.11), "cardboard", bevel=0.02)
        m.box((0.07, side * 1.02, side * 0.16), at(0.13), "tape", bevel=0)
        m.box((0.07, side * 0.16, side * 1.02), at(0.14), "tape", bevel=0)
    return flat


def _courier_box(m: Mesh, centre, size, colour="yellow", band="white", badge="red", wall=0.18):
    """Open-top delivery box: thick rounded walls, a rim, a reflective band, rubber corner bumpers and the
    badge on the back and both sides. Same inner space as v1 (walls `wall` thick)."""
    x, y, z = centre
    w, d, h = size
    m.box((w, d, wall), (x, y, z - h / 2 + wall / 2), colour, bevel=0.1)
    for sx in (-1, 1):
        m.box((wall, d, h), (x + sx * (w / 2 - wall / 2), y, z), colour, bevel=0.07)
    for sy in (-1, 1):
        m.box((w, wall, h), (x, y + sy * (d / 2 - wall / 2), z), colour, bevel=0.07)
    # rim: a rounded lip round the top so the box looks solid, not like four boards
    top = z + h / 2
    for sx in (-1, 1):
        m.box((wall + 0.1, d + 0.1, 0.16), (x + sx * (w / 2 - wall / 2), y, top), "charcoal", bevel=0.07)
    for sy in (-1, 1):
        m.box((w + 0.1, wall + 0.1, 0.16), (x, y + sy * (d / 2 - wall / 2), top), "charcoal", bevel=0.07)
    # reflective band a third of the way up, all the way round
    bz = z - h * 0.18
    for sx in (-1, 1):
        m.box((0.04, d * 0.9, 0.2), (x + sx * (w / 2 + 0.01), y, bz), band, bevel=0)
    for sy in (-1, 1):
        m.box((w * 0.9, 0.04, 0.2), (x, y + sy * (d / 2 + 0.01), bz), band, bevel=0)
    # rubber corner bumpers
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.cyl(0.13, h + 0.06, (x + sx * (w / 2 - 0.02), y + sy * (d / 2 - 0.02), z), "rubber", segments=10, bevel=0.05)
    r = min(h, d, w) * 0.26
    _badge(m, (x, y - d / 2, z + h * 0.12), "-y", r, disc=badge)
    for sx, f in ((-1, "-x"), (1, "+x")):
        _badge(m, (x + sx * w / 2, y, z + h * 0.12), f, r, disc=badge)


def scooter(rocket=False):
    colour = FACTORY["RocketScooter" if rocket else "Scooter"]
    paint, body = Mesh("Paint"), Mesh("Body")
    r = 0.85
    fy, ry = 2.35, -2.25
    # Floorboard with rubber mat strips
    paint.box((1.4, 1.9, 0.32), (0, 0.75, -0.95), colour, bevel=0.14, segments=3)
    for k in range(4):
        body.box((1.1, 0.12, 0.06), (0, 0.15 + k * 0.4, -0.77), "rubber", bevel=0)
    # Leg shield: painted outside, cream inside
    paint.box((1.6, 0.34, 2.1), (0, 1.85, 0.0), colour, rot=(-14, 0, 0), bevel=0.16, segments=3)
    body.box((1.3, 0.06, 1.75), (0, 1.66, 0.02), "cream", rot=(-14, 0, 0), bevel=0.03)
    # Rear cowl: a fat rounded tail with side bulges (the classic scooter hips)
    paint.sphere(1, (0, -0.75, -0.35), colour, scale=(0.82, 1.65, 0.62), segments=28, rings=16)
    for sx in (-1, 1):
        paint.sphere(1, (sx * 0.42, -0.95, -0.42), colour, scale=(0.5, 1.15, 0.55), segments=20, rings=12)
        body.sphere(1, (sx * 0.62, -0.9, -0.5), "chrome", scale=(0.08, 0.7, 0.06), segments=12, rings=6)  # chrome trim spear
    # Headset: a rounded nose with a big friendly headlight
    paint.sphere(1, (0, 2.12, 1.28), colour, scale=(0.62, 0.55, 0.42), segments=20, rings=12)
    body.cyl(0.33, 0.14, (0, 2.6, 1.3), "chrome", rot=(80, 0, 0), segments=24)
    body.cyl(0.27, 0.16, (0, 2.64, 1.31), "headlight", rot=(80, 0, 0), segments=24, bevel=0.03)
    # Front mudguard: a smooth shell over the wheel
    for i, a in enumerate((-50, -25, 0, 25)):
        t = math.radians(a)
        paint.box((0.66, 0.5, 0.14), (0, fy + math.sin(t) * (r + 0.2), GROUND + r + math.cos(t) * (r + 0.2)), colour, rot=(-a, 0, 0), bevel=0.06)
    body.cyl(0.11, 0.1, (0, fy + 0.35, GROUND + r + 1.05), "white", rot=(60, 0, 0), bevel=0.02)  # mudguard light

    # Seat: black bench with cream piping
    body.box((1.0, 1.55, 0.36), (0, -0.35, 0.42), "black", bevel=0.17, segments=3)
    body.box((1.06, 1.62, 0.08), (0, -0.35, 0.25), "cream", bevel=0.04)
    body.tube((0, fy, GROUND + r), (0, 2.08, 1.1), 0.12, "chrome")  # fork + steering column
    body.tube((-1.1, 2.05, 1.55), (1.1, 2.05, 1.55), 0.08, "charcoal")  # handlebars
    for sx in (-1, 1):
        body.cyl(0.14, 0.5, (sx * 1.0, 2.05, 1.55), "rubber", rot=(0, 90, 0), segments=12)
        body.tube((sx * 0.55, 2.0, 1.55), (sx * 0.78, 1.9, 2.15), 0.04, "chrome")  # mirror stalks
        body.cyl(0.2, 0.08, (sx * 0.8, 1.9, 2.22), "chrome", rot=(90, 0, 0), segments=16, bevel=0.02)  # round mirrors
        body.cyl(0.16, 0.09, (sx * 0.8, 1.86, 2.22), "glass", rot=(90, 0, 0), segments=16, bevel=0)
        body.box((0.22, 0.18, 0.14), (sx * 0.55, -2.35, -0.05), "orange", bevel=0.05)  # indicators
    body.box((0.6, 0.22, 0.22), (0, -2.5, -0.05), "taillight", bevel=0.07)
    body.box((0.8, 0.08, 0.5), (0, -2.55, -0.55), "white", bevel=0.04)  # number plate
    body.tube((-0.7, -2.6, -0.85), (0.7, -2.6, -0.85), 0.07, "chrome")  # rear bumper bar
    # Rear rack and the courier box
    for sx in (-1, 1):
        body.tube((sx * 0.6, -1.1, 0.05), (sx * 0.6, -2.4, 0.3), 0.06, "charcoal")
        body.tube((sx * 0.35, ry, GROUND + r), (sx * 0.55, -1.5, -0.2), 0.08, "chrome")  # rear swingarm
    body.box((1.4, 1.6, 0.12), (0, -1.75, 0.35), "charcoal", bevel=0.03)
    box_colour, box_badge = ("yellow", "red") if not rocket else ("charcoal", "purple")
    _courier_box(body, (0, -1.75, 1.3), (2.6, 2.4, 1.8), box_colour, "white", box_badge)
    if rocket:
        for sx in (-1, 1):
            cx, cz = sx * 1.02, -0.2
            body.cyl(0.38, 2.2, (cx, -0.9, cz), "white", rot=(90, 0, 0), bevel=0.06, segments=24)
            body.cyl(0.39, 0.25, (cx, -0.4, cz), "red", rot=(90, 0, 0), bevel=0.02, segments=24)  # stripes
            body.cyl(0.39, 0.25, (cx, -1.4, cz), "red", rot=(90, 0, 0), bevel=0.02, segments=24)
            # smooth nose cone (lathe), pointing forward
            body.lathe([(0.0, 1.0), (0.12, 0.92), (0.26, 0.7), (0.35, 0.38), (0.38, 0.0)], (cx, 0.2, cz), "red", rot=(-90, 0, 0), segments=24)
            body.cyl(0.42, 0.55, (cx, -2.25, cz), "charcoal", rot=(90, 0, 0), r2=0.3, segments=24)  # nozzle
            body.cyl(0.26, 0.9, (cx, -2.95, cz), "neonorange", rot=(90, 0, 0), r2=0.02, segments=16, bevel=0)  # flame
            body.cyl(0.15, 0.6, (cx, -2.85, cz), "yellow", rot=(90, 0, 0), r2=0.02, segments=12, bevel=0)
            for ang in (0, 120, 240):  # three swept fins
                a = math.radians(ang)
                fx, fz = math.cos(a), math.sin(a)
                body.box((0.08, 0.8, 0.55), (cx + fx * 0.6, -1.85, cz + fz * 0.6), "red", rot=(0, -ang, 0), bevel=0.03)
    else:
        body.tube((0.55, -0.4, -1.05), (0.6, -2.3, -0.75), 0.13, "chrome")  # exhaust
        body.cyl(0.18, 0.38, (0.6, -2.45, -0.72), "charcoal", rot=(80, 0, 0))

    objs = [paint.done(), body.done(), _wheel("FrontWheel", r, 0.62, fy, hub="cream"), _wheel("RearWheel", r, 0.66, ry, hub="cream")]
    meta = _meta(
        seat=(0, -0.35, 0.6),
        anchor=[(0, -1.75, 1.3)],
        wheels={"FrontWheel": ((0, fy, GROUND + r), r), "RearWheel": ((0, ry, GROUND + r), r)},
        rays=[(-0.8, 2.3, -0.4), (0.8, 2.3, -0.4), (-0.8, -2.3, -0.4), (0.8, -2.3, -0.4)],
        extra={"boxInnerSize": [2.24, 1.62, 2.04]},
    )
    return objs, meta


def ebike():
    colour = FACTORY["EBike"]
    paint, body = Mesh("Paint"), Mesh("Body")
    r = 1.05
    fy, ry = 2.15, -1.95
    bb = (0, 0.05, -0.55)  # bottom bracket
    seat_top = (0, -0.55, 0.95)
    head_top, head_bot = (0, 1.55, 1.05), (0, 1.72, 0.35)
    front_hub, rear_hub = (0, fy, GROUND + r), (0, ry, GROUND + r)
    # Chunky frame: one swept top tube curving into the seat tube, a fat down tube
    paint.sweep([head_top, (0, 1.0, 1.0), (0, 0.2, 0.9), seat_top], 0.17, colour)
    paint.tube(bb, head_bot, 0.22, colour)
    paint.tube(bb, seat_top, 0.17, colour)
    paint.tube(head_top, head_bot, 0.19, colour)
    for sx in (-1, 1):
        paint.tube((sx * 0.18, rear_hub[1], rear_hub[2]), (sx * 0.1, bb[1], bb[2]), 0.1, colour)  # chainstays
        paint.tube((sx * 0.18, rear_hub[1], rear_hub[2]), (sx * 0.1, -0.5, 0.85), 0.1, colour)  # seatstays
        body.tube((sx * 0.22, front_hub[1], front_hub[2]), (sx * 0.14, 1.72, 0.35), 0.1, "chrome")  # fork
    body.box((0.48, 1.5, 0.46), (0, 0.85, -0.1), "white", rot=(-27, 0, 0), bevel=0.16, segments=3)  # battery
    for k in range(4):
        body.box((0.08, 0.14, 0.1), (0.25, 0.45 + k * 0.2, 0.08 - k * 0.1), "neongreen", rot=(-27, 0, 0), bevel=0.02)  # charge pips
    body.cyl(0.4, 0.34, bb, "charcoal", rot=(0, 90, 0), segments=20)  # motor
    body.cyl(0.55, 0.06, (0.3, bb[1], bb[2]), "steel", rot=(0, 90, 0), bevel=0.01)  # chainring
    for sx in (-1, 1):
        body.tube((sx * 0.3, bb[1], bb[2]), (sx * 0.45, bb[1] + 0.35 * sx, bb[2] - 0.35), 0.05, "charcoal")  # cranks
        body.box((0.45, 0.25, 0.08), (sx * 0.6, bb[1] + 0.35 * sx, bb[2] - 0.35), "black", bevel=0.03)  # pedals
    body.tube(head_top, (0, 1.45, 1.55), 0.09, "charcoal")  # stem
    body.sweep([(-1.05, 1.25, 1.75), (-0.5, 1.42, 1.6), (0.5, 1.42, 1.6), (1.05, 1.25, 1.75)], 0.07, "charcoal")  # swept bars
    for sx in (-1, 1):
        body.cyl(0.12, 0.42, (sx * 0.98, 1.28, 1.74), "rubber", rot=(0, 90, -12 * sx), segments=12)
    body.tube(seat_top, (0, -0.62, 1.3), 0.08, "chrome")  # seatpost
    body.box((0.62, 1.05, 0.28), (0, -0.55, 1.42), "black", bevel=0.13, segments=3)  # saddle
    body.cyl(0.24, 0.24, (0, 1.95, 1.0), "chrome", rot=(80, 0, 0), bevel=0.04, segments=20)
    body.cyl(0.19, 0.26, (0, 1.98, 1.0), "headlight", rot=(80, 0, 0), bevel=0.03, segments=20)
    body.box((0.32, 0.14, 0.16), (0, -2.75, 0.4), "taillight", bevel=0.05)
    # Front basket: a little wire crate on the handlebars
    bx, by, bz = 0, 2.35, 1.35
    for k in range(5):
        t = -0.4 + k * 0.2
        body.tube((bx + t, by - 0.35, bz - 0.25), (bx + t, by - 0.35, bz + 0.25), 0.025, "steel")
        body.tube((bx + t, by + 0.35, bz - 0.25), (bx + t, by + 0.35, bz + 0.25), 0.025, "steel")
    for sx in (-1, 1):
        for k in range(4):
            t = -0.3 + k * 0.2
            body.tube((bx + sx * 0.45, by + t, bz - 0.25), (bx + sx * 0.45, by + t, bz + 0.25), 0.025, "steel")
    for z in (bz - 0.25, bz + 0.25):
        body.sweep([(-0.45, by - 0.35, z), (0.45, by - 0.35, z), (0.45, by + 0.35, z), (-0.45, by + 0.35, z), (-0.45, by - 0.35, z)], 0.035, "steel", segments=8)
    body.box((0.9, 0.7, 0.05), (bx, by, bz - 0.25), "steel", bevel=0)
    body.box((0.45, 0.4, 0.3), (bx - 0.1, by, bz - 0.05), "cardboard", bevel=0.03)  # a small parcel riding in it
    body.box((0.46, 0.08, 0.31), (bx - 0.1, by, bz - 0.05), "tape", bevel=0)
    # Mudguards
    for y in (fy, ry):
        for a in (-30, 0, 30):
            t = math.radians(a)
            paint.box((0.5, 0.6, 0.08), (0, y + math.sin(t) * (r + 0.16), GROUND + r + math.cos(t) * (r + 0.16)), colour, rot=(-a, 0, 0), bevel=0.03)
    # Rear rack + courier box (orange: it pops against the blue)
    for sx in (-1, 1):
        body.tube((sx * 0.5, ry, GROUND + r), (sx * 0.55, -1.95, 0.4), 0.05, "charcoal")
    body.box((1.3, 1.7, 0.1), (0, -1.95, 0.42), "charcoal", bevel=0.02)
    _courier_box(body, (0, -1.95, 1.27), (2.3, 2.2, 1.6), "orange", "white", "blue")
    objs = [paint.done(), body.done(), _wheel("FrontWheel", r, 0.5, fy, hub="white"), _wheel("RearWheel", r, 0.56, ry, hub="white")]
    meta = _meta(
        seat=(0, -0.55, 1.6),
        anchor=[(0, -1.95, 1.3)],
        wheels={"FrontWheel": (front_hub, r), "RearWheel": (rear_hub, r)},
        rays=[(-0.6, 2.1, -0.4), (0.6, 2.1, -0.4), (-0.6, -1.9, -0.4), (0.6, -1.9, -0.4)],
        extra={"boxInnerSize": [1.94, 1.46, 1.84]},
    )
    return objs, meta


def cargobike():
    """Long-john: the big box sits low in front of the rider. Painted box, a tall safety flag."""
    colour = FACTORY["CargoBike"]
    paint, body = Mesh("Paint"), Mesh("Body")
    rf, rr = 0.75, 1.0
    fy, ry = 3.6, -2.2
    front_hub, rear_hub = (0, fy, GROUND + rf), (0, ry, GROUND + rr)
    # Frame: long low spine under the box, then up to the rider.
    paint.box((0.36, 4.0, 0.34), (0, 1.3, -1.05), colour, bevel=0.14, segments=3)
    paint.tube((0, -0.5, -1.0), (0, -0.85, 0.85), 0.19, colour)  # seat tube
    paint.sweep([(0, -0.2, -0.95), (0, -0.05, 0.1), (0, 0.15, 1.0)], 0.17, colour)  # to the handlebar post
    paint.tube((0, -0.85, 0.85), (0, 0.15, 1.0), 0.15, colour)
    for sx in (-1, 1):
        paint.tube((sx * 0.2, rear_hub[1], rear_hub[2]), (sx * 0.12, -0.5, -1.0), 0.1, colour)
        paint.tube((sx * 0.2, rear_hub[1], rear_hub[2]), (sx * 0.1, -0.8, 0.75), 0.1, colour)
        body.tube((sx * 0.17, front_hub[1], front_hub[2]), (sx * 0.1, 3.35, -0.2), 0.09, "chrome")
    body.tube((0, 3.35, -0.2), (0, 3.25, 0.25), 0.11, "chrome")  # head tube by the front wheel
    body.tube((0, 0.15, 1.0), (0, 3.25, 0.2), 0.045, "steel")  # steering linkage rod
    body.tube((0, 0.15, 1.0), (0, 0.3, 1.6), 0.09, "charcoal")
    body.sweep([(-1.1, 0.15, 1.75), (-0.5, 0.3, 1.65), (0.5, 0.3, 1.65), (1.1, 0.15, 1.75)], 0.07, "charcoal")
    for sx in (-1, 1):
        body.cyl(0.12, 0.42, (sx * 1.02, 0.17, 1.74), "rubber", rot=(0, 90, -12 * sx), segments=12)
    body.tube((0, -0.85, 0.85), (0, -0.95, 1.25), 0.08, "chrome")
    body.box((0.66, 1.1, 0.28), (0, -0.95, 1.38), "black", bevel=0.13, segments=3)
    body.cyl(0.4, 0.32, (0, -0.5, -1.0), "charcoal", rot=(0, 90, 0), segments=20)
    for sx in (-1, 1):
        body.box((0.45, 0.25, 0.08), (sx * 0.55, -0.5 + 0.3 * sx, -1.3), "black", bevel=0.03)
    # The box: cream planks, dark posts, a painted front panel with the badge
    bx, by, bz = 0, 1.75, -0.3
    w, d, h = 2.8, 2.6, 1.6
    body.box((w, d, 0.2), (bx, by, bz - h / 2 + 0.1), "wood", bevel=0.05)
    for i in range(3):
        z = bz - h / 2 + 0.25 + i * 0.5
        for sx in (-1, 1):
            body.box((0.16, d, 0.44), (bx + sx * (w / 2 - 0.08), by, z + 0.22), "cream", bevel=0.06)
        body.box((w, 0.16, 0.44), (bx, by - (d / 2 - 0.08), z + 0.22), "cream", bevel=0.06)
    paint.box((w, 0.2, h - 0.15), (bx, by + d / 2 - 0.1, bz + 0.05), colour, bevel=0.08)  # front panel
    _badge(body, (bx, by + d / 2, bz + 0.1), "+y", 0.5, disc="yellow")
    for sx in (-1, 1):
        for sy in (-1, 1):
            body.box((0.22, 0.22, h + 0.12), (bx + sx * (w / 2 - 0.05), by + sy * (d / 2 - 0.05), bz + 0.06), "darkbrown", bevel=0.07)
        _badge(body, (bx + sx * w / 2, by, bz + 0.1), "+x" if sx > 0 else "-x", 0.42, disc="yellow")
    body.cyl(0.22, 0.2, (0.9, by + d / 2 + 0.15, bz + 0.55), "headlight", rot=(90, 0, 0), bevel=0.04)
    body.cyl(0.22, 0.2, (-0.9, by + d / 2 + 0.15, bz + 0.55), "headlight", rot=(90, 0, 0), bevel=0.04)
    body.box((0.35, 0.12, 0.15), (0, -2.95, 0.15), "taillight", bevel=0.04)
    # Tall safety flag behind the rider: a silhouette you can spot across the city
    body.tube((0.35, -2.0, 0.3), (0.35, -2.25, 4.2), 0.035, "white")
    body.box((0.04, 0.9, 0.5), (0.35, -2.7, 3.9), "orange", bevel=0)
    body.box((0.05, 0.3, 0.5), (0.35, -2.7, 3.9), "yellow", bevel=0)
    paint.box((0.44, 1.4, 0.1), (0, ry, GROUND + rr * 2 + 0.14), colour, bevel=0.04)
    objs = [paint.done(), body.done(), _wheel("FrontWheel", rf, 0.36, fy, hub="yellow"), _wheel("RearWheel", rr, 0.42, ry, hub="yellow")]
    meta = _meta(
        seat=(0, -0.95, 1.55),
        anchor=[(-0.6, 1.75, -0.2), (0.6, 1.75, -0.2)],
        wheels={"FrontWheel": (front_hub, rf), "RearWheel": (rear_hub, rr)},
        rays=[(-0.9, 3.5, -0.6), (0.9, 3.5, -0.6), (-0.9, -2.1, -0.6), (0.9, -2.1, -0.6)],
        capacity=2,
        size_class=2,
        extra={"boxInnerSize": [2.48, 1.4, 2.28]},
    )
    return objs, meta


def van():
    """Rounded cab-over delivery truck with an open, railed bed so parcels can fly out."""
    colour = FACTORY["Van"]
    paint, body = Mesh("Paint"), Mesh("Body")
    r = 1.15
    fy, ry = 3.9, -3.6
    hz = GROUND + r
    # Chassis and bed
    body.box((5.4, 12.6, 0.6), (0, -0.2, -0.25), "charcoal", bevel=0.12)
    paint.box((6.2, 7.4, 0.4), (0, -2.6, 0.25), colour, bevel=0.14)  # bed floor
    for sx in (-1, 1):
        paint.box((0.28, 7.4, 1.3), (sx * 2.98, -2.6, 1.05), colour, bevel=0.1)  # bed sides
        body.box((0.05, 7.0, 0.3), (sx * 3.13, -2.6, 0.75), "cream", bevel=0)  # cream stripe
        _badge(body, (sx * 3.12, -2.6, 1.15), "+x" if sx > 0 else "-x", 0.5, disc="red")
        for y in (-5.9, -4.3, -0.9):
            body.box((0.44, 0.3, 2.2), (sx * 2.98, y, 1.5), "steel", bevel=0.1)  # rail posts: 0.08 proud of the bed sides each way (0.01 z-fought in play)
        body.tube((sx * 2.98, -6.2, 2.6), (sx * 2.98, 1.0, 2.6), 0.13, "steel")
        body.box((0.12, 0.6, 0.9), (sx * 2.6, -6.3, -0.75), "rubber", bevel=0.03)  # mud flaps
    paint.box((6.2, 0.28, 1.3), (0, -6.18, 1.05), colour, bevel=0.1)  # tailgate
    _badge(body, (0, -6.33, 1.05), "-y", 0.48, disc="red")
    body.box((6.4, 0.5, 0.5), (0, -6.45, -0.25), "charcoal", bevel=0.18)  # rear bumper
    for sx in (-1, 1):
        body.box((0.7, 0.12, 0.42), (sx * 2.5, -6.34, 0.6), "taillight", bevel=0.08)
    # Cab: soft and round, like a toy truck
    paint.box((6.2, 4.6, 5.2), (0, 3.65, 2.65), colour, bevel=0.9, segments=4)  # tall enough for a seated rider's head (headroom measured in play)
    body.box((6.24, 4.4, 0.32), (0, 3.65, 0.55), "cream", bevel=0.15)  # cream belt line
    body.box((5.2, 0.2, 2.4), (0, 5.93, 3.3), "glass", rot=(-8, 0, 0), bevel=0.3)  # windscreen
    body.box((5.4, 0.12, 2.6), (0, 5.85, 3.3), "charcoal", rot=(-8, 0, 0), bevel=0.32)  # its rubber surround
    for sx in (-1, 1):
        body.box((0.15, 2.2, 2.0), (sx * 3.08, 4.3, 3.4), "glass", bevel=0.25)  # side windows
        body.box((0.12, 0.6, 0.12), (sx * 3.12, 2.6, 1.35), "chrome", bevel=0.04)  # door handles
        body.tube((sx * 3.05, 5.2, 3.0), (sx * 3.6, 5.5, 3.0), 0.05, "charcoal")
        body.box((0.18, 0.55, 0.85), (sx * 3.65, 5.55, 2.8), "charcoal", bevel=0.08)  # mirrors
        body.cyl(0.5, 0.16, (sx * 2.15, 5.96, 0.95), "chrome", rot=(90, 0, 0), segments=24)  # big round headlights
        body.cyl(0.4, 0.18, (sx * 2.15, 5.99, 0.95), "headlight", rot=(90, 0, 0), segments=24)
        body.box((0.5, 0.12, 0.25), (sx * 2.15, 5.98, 1.65), "orange", bevel=0.05)  # indicators
        body.box((0.3, 0.5, 0.25), (sx * 3.0, 1.6, -0.75), "steel", bevel=0.05)  # step
    # grille: a smiling arc of slats
    for i in range(5):
        x = -1.0 + i * 0.5
        body.box((0.3, 0.16, 0.7 - abs(x) * 0.25), (x, 5.98, 0.75 + abs(x) * 0.12), "charcoal", bevel=0.06)
    body.box((6.4, 0.6, 0.55), (0, 6.15, -0.1), "charcoal", bevel=0.2)  # front bumper
    body.box((1.6, 0.1, 0.45), (0, 6.47, -0.1), "white", bevel=0.04)  # plate
    # Roof: a sign box with the badge, lit beacons at each end
    body.box((3.2, 1.0, 0.9), (0, 3.6, 5.8), "white", bevel=0.25, segments=3)
    _badge(body, (0, 4.1, 5.8), "+y", 0.36, disc="red")
    _badge(body, (0, 3.1, 5.8), "-y", 0.36, disc="red")
    for sx in (-1, 1):
        body.cyl(0.3, 0.45, (sx * 1.95, 3.6, 5.65), "neonorange", segments=16, bevel=0.1)
        body.cyl(0.33, 0.12, (sx * 1.95, 3.6, 5.4), "charcoal", segments=16, bevel=0.03)
    # Wheel arches
    for y in (fy, ry):
        for sx in (-1, 1):
            body.box((0.45, 2.9, 0.4), (sx * 3.0, y, hz + r + 0.25), "black", bevel=0.15)
    wheels, objs = {}, []
    for name, y in (("FrontLeft", fy), ("FrontRight", fy), ("RearLeft", ry), ("RearRight", ry)):
        x = -2.55 if "Left" in name else 2.55
        objs.append(_wheel(name, r, 0.9, y, x=x, hub="white"))
        wheels[name] = ((x, y, hz), r)
    objs = [paint.done(), body.done()] + objs
    meta = _meta(
        seat=(0, 3.6, 0.2),  # centred and low: heads stay under the roof and arms inside the doors (measured in play)
        anchor=[(-1.5, -1.3, 1.4), (1.5, -1.3, 1.4), (-1.5, -4.2, 1.4), (1.5, -4.2, 1.4)],
        wheels=wheels,
        rays=[(-2.5, 3.9, -0.6), (2.5, 3.9, -0.6), (-2.5, -3.6, -0.6), (2.5, -3.6, -0.6)],
        capacity=4,
        size_class=3,
        extra={"boxInnerSize": [5.7, 2.5, 7.2]},
    )
    return objs, meta


def moped():
    """Tier 1's Beat-up Moped: the style-bible hero (style/heroes.py) with an open crate for cargo."""
    from style import heroes

    objs = heroes.moped(game=True)
    x, y, z, w, d, h = heroes.CRATE
    r, fy, ry = 0.78, 2.15, -2.05
    meta = _meta(
        seat=(0, -0.35, 0.41),
        anchor=[(x, y, z)],
        wheels={"FrontWheel": ((0, fy, GROUND + r), r), "RearWheel": ((0, ry, GROUND + r), r)},
        rays=[(-0.8, 2.1, -0.4), (0.8, 2.1, -0.4), (-0.8, -2.1, -0.4), (0.8, -2.1, -0.4)],
        extra={"boxInnerSize": [round(w - 0.36, 3), round(h - 0.18, 3), round(d - 0.36, 3)]},
    )
    return objs, meta


def stuntbike():
    """Tier 2's Stunt BMX: small fat wheels, a low frame, tall riser bars with a crossbar pad, a gyro on the head
    tube, four chrome pegs and a race plate. The courier box is the E-Bike's size (it carries E-Bike parcels)."""
    colour = FACTORY["StuntBike"]
    paint, body = Mesh("Paint"), Mesh("Body")
    r = 0.82
    fy, ry = 1.85, -1.75
    hz = GROUND + r
    front_hub, rear_hub = (0, fy, hz), (0, ry, hz)
    bb = (0, 0.05, -0.85)
    seat_top = (0, -0.45, 0.35)
    head_top, head_bot = (0, 1.3, 0.4), (0, 1.48, -0.15)
    # Frame: fat tubes, a gusset plate at the head
    paint.tube(head_top, seat_top, 0.17, colour)
    paint.tube(bb, head_bot, 0.2, colour)
    paint.tube(bb, seat_top, 0.17, colour)
    paint.tube(head_top, head_bot, 0.19, colour)
    paint.box((0.12, 0.55, 0.35), (0, 1.0, 0.12), colour, rot=(30, 0, 0), bevel=0.05)  # gusset
    for sx in (-1, 1):
        paint.tube((sx * 0.18, ry, hz), (sx * 0.1, bb[1], bb[2]), 0.1, colour)  # chainstays
        paint.tube((sx * 0.18, ry, hz), (sx * 0.1, -0.4, 0.25), 0.1, colour)  # seatstays
        body.tube((sx * 0.2, fy, hz), (sx * 0.13, head_bot[1], head_bot[2]), 0.1, "chrome")  # fork
        # pegs: chrome tubes off both hubs
        for y in (fy, ry):
            body.cyl(0.12, 0.42, (sx * 0.52, y, hz), "chrome", rot=(0, 90, 0), segments=16, bevel=0.03)
            body.cyl(0.13, 0.04, (sx * 0.74, y, hz), "charcoal", rot=(0, 90, 0), segments=16, bevel=0.01)
    # Gyro: a chrome ring round the head tube so the bars can spin all the way
    body.cyl(0.36, 0.1, (0, 1.42, 0.05), "chrome", rot=(-18, 0, 0), segments=24, bevel=0.03)
    body.cyl(0.24, 0.12, (0, 1.42, 0.05), "charcoal", rot=(-18, 0, 0), segments=24, bevel=0.02)
    # Drivetrain: a star chainring, cranks, fat platform pedals
    body.cyl(0.42, 0.06, (0.26, bb[1], bb[2]), "chrome", rot=(0, 90, 0), segments=10, bevel=0.01)
    body.cyl(0.18, 0.08, (0.28, bb[1], bb[2]), "magenta", rot=(0, 90, 0), segments=16, bevel=0.02)
    body.cyl(0.13, 0.08, (0.26, ry, hz), "chrome", rot=(0, 90, 0), segments=12, bevel=0.01)  # rear sprocket
    for sz in (-1, 1):
        body.tube((0.26, bb[1], bb[2] + sz * 0.4), (0.26, ry, hz + sz * 0.12), 0.025, "charcoal")  # chain
    for sx in (-1, 1):
        body.tube((sx * 0.3, bb[1], bb[2]), (sx * 0.42, bb[1] + 0.4 * sx, bb[2] - 0.3), 0.06, "charcoal")  # cranks
        body.box((0.5, 0.42, 0.1), (sx * 0.62, bb[1] + 0.4 * sx, bb[2] - 0.3), "black", bevel=0.03)  # pedals
        for k in (-1, 1):
            body.box((0.52, 0.06, 0.12), (sx * 0.62, bb[1] + 0.4 * sx + k * 0.17, bb[2] - 0.3), "magenta", bevel=0)  # pins
    # Cockpit: short stem, tall riser bars with a crossbar and pad
    gy, gz = 1.2, 1.45
    body.tube(head_top, (0, 1.28, 0.72), 0.12, "charcoal")  # stem
    body.box((0.5, 0.3, 0.16), (0, 1.28, 0.72), "charcoal", bevel=0.05)  # clamp
    for sx in (-1, 1):
        body.tube((sx * 0.22, 1.28, 0.72), (sx * 0.5, gy, gz), 0.07, "chrome")  # risers
        body.tube((sx * 0.5, gy, gz), (sx * 0.98, gy - 0.05, gz + 0.03), 0.07, "chrome")
        body.cyl(0.13, 0.42, (sx * 0.95, gy - 0.05, gz + 0.03), "magenta", rot=(0, 90, 0), segments=12)  # grips
        body.cyl(0.15, 0.05, (sx * 1.18, gy - 0.05, gz + 0.03), "black", rot=(0, 90, 0), segments=12, bevel=0.01)  # bar ends
    body.tube((-0.38, gy + 0.02, 1.12), (0.38, gy + 0.02, 1.12), 0.06, "chrome")  # crossbar
    body.cyl(0.13, 0.62, (0, gy + 0.02, 1.12), "black", rot=(0, 90, 0), segments=12, bevel=0.04)  # crossbar pad
    # Race plate on the bars: white, a big black disc
    body.box((0.8, 0.08, 0.62), (0, 1.5, 0.72), "white", bevel=0.06)
    body.cyl(0.24, 0.04, (0, 1.55, 0.72), "black", rot=(90, 0, 0), segments=20, bevel=0.01)
    body.cyl(0.16, 0.05, (0, 1.56, 0.72), "lime", rot=(90, 0, 0), segments=20, bevel=0.01)
    # Saddle: a slim padded seat, low
    body.tube(seat_top, (0, -0.42, 0.62), 0.08, "chrome")
    body.box((0.5, 0.95, 0.22), (0, -0.38, 0.7), "black", bevel=0.1, segments=3)
    body.box((0.52, 0.5, 0.05), (0, -0.52, 0.79), "magenta", bevel=0.02)  # logo stripe
    # Rear rack and the courier box (teal, magenta badge: loud against lime)
    bx, by, bz = 0, -2.3, 0.85
    for sx in (-1, 1):
        body.tube((sx * 0.45, ry, hz), (sx * 0.55, by, 0.02), 0.05, "charcoal")
        body.tube((sx * 0.3, -0.45, 0.28), (sx * 0.55, -1.2, 0.02), 0.05, "charcoal")
    body.box((1.3, 1.9, 0.1), (bx, by, 0.02), "charcoal", bevel=0.02)
    _courier_box(body, (bx, by, bz), (2.3, 2.2, 1.6), "teal", "white", "magenta")
    body.box((0.32, 0.14, 0.16), (0, by - 1.18, 0.3), "taillight", bevel=0.05)
    objs = [paint.done(), body.done(), _wheel("FrontWheel", r, 0.5, fy, hub="magenta"), _wheel("RearWheel", r, 0.55, ry, hub="magenta")]
    meta = _meta(
        seat=(0, -0.38, 0.92),
        anchor=[(bx, by, bz)],
        wheels={"FrontWheel": (front_hub, r), "RearWheel": (rear_hub, r)},
        rays=[(-0.6, 1.8, -0.4), (0.6, 1.8, -0.4), (-0.6, -1.7, -0.4), (0.6, -1.7, -0.4)],
        extra={"boxInnerSize": [1.94, 1.46, 1.84]},
    )
    return objs, meta


ASSETS = {
    "Vehicle_Moped": moped,
    "Vehicle_StuntBike": stuntbike,
    "Vehicle_Scooter": scooter,
    "Vehicle_EBike": ebike,
    "Vehicle_CargoBike": cargobike,
    "Vehicle_Van": van,
    "Vehicle_RocketScooter": lambda: scooter(rocket=True),
}
