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
FACTORY = {"Moped": "coral", "StuntBike": "lime", "BoxVan": "blue", "PickupTruck": "teal", "DeliveryTruck": "red", "Semi": "purple", "Snowmobile": "magenta", "MonsterTruck": "lime", "Scooter": "red", "EBike": "blue", "CargoBike": "green", "Van": "orange", "RocketScooter": "purple", "CargoBoat": "navy", "Hovercraft": "orange", "CargoHeli": "yellow", "CargoPlane": "skyblue"}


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


_pending = []  # zone parts the helpers make (glass, lights, plates); the next _extra() call adds them


def _zones(body: Mesh):
    """The tuning garage's paint zones (vault: Tuning Garage): the cream trims go to their own Trim part, and a Box
    part waits for the courier box walls (or a truck's cargo box). Both keep the palette texture in game, tinted.
    Glass and headlights go to Glass and Lights parts, for the window tint and headlight colour."""
    trim, box = Mesh("Trim"), Mesh("Box")
    trim.flat = box.flat = "white"
    glass, lights = Mesh("Glass"), Mesh("Lights")
    body.route = {"cream": trim, "glass": glass, "tint": glass, "headlight": lights}
    _pending[:] = [glass, lights]
    return trim, box


def _plate(name, size, loc):
    """A number plate as its own part ("Plate" at the back, "PlateFront"); the game writes the owner's text on it."""
    p = Mesh(name)
    p.box(size, loc, "white", bevel=0.04)
    _pending.append(p)


def _extra(*meshes):
    """The zone parts that got any faces (a vehicle with no cream trim has no Trim part)."""
    meshes = (*meshes, *_pending)
    _pending.clear()
    return [m.done() for m in meshes if len(m.bm.faces)]


def _courier_box(m: Mesh, centre, size, colour="yellow", band="white", badge="red", wall=0.18, walls=None):
    """Open-top delivery box: thick rounded walls, a rim, a reflective band, rubber corner bumpers and the
    badge on the back and both sides. Same inner space as v1 (walls `wall` thick)."""
    x, y, z = centre
    w, d, h = size
    k = walls or m  # the walls are the Box paint zone where the vehicle has one
    k.box((w, d, wall), (x, y, z - h / 2 + wall / 2), colour, bevel=0.1)
    for sx in (-1, 1):
        k.box((wall, d, h), (x + sx * (w / 2 - wall / 2), y, z), colour, bevel=0.07)
    for sy in (-1, 1):
        k.box((w, wall, h), (x, y + sy * (d / 2 - wall / 2), z), colour, bevel=0.07)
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
    trim, boxz = _zones(body)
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
    _plate("Plate", (0.8, 0.08, 0.5), (0, -2.55, -0.55))  # number plate
    body.tube((-0.7, -2.6, -0.85), (0.7, -2.6, -0.85), 0.07, "chrome")  # rear bumper bar
    # Rear rack and the courier box
    for sx in (-1, 1):
        body.tube((sx * 0.6, -1.1, 0.05), (sx * 0.6, -2.4, 0.3), 0.06, "charcoal")
        body.tube((sx * 0.35, ry, GROUND + r), (sx * 0.55, -1.5, -0.2), 0.08, "chrome")  # rear swingarm
    body.box((1.4, 1.6, 0.12), (0, -1.75, 0.35), "charcoal", bevel=0.03)
    box_colour, box_badge = ("yellow", "red") if not rocket else ("charcoal", "purple")
    _courier_box(body, (0, -1.75, 1.3), (2.6, 2.4, 1.8), box_colour, "white", box_badge, walls=boxz)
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

    objs = [paint.done(), body.done(), *_extra(trim, boxz), _wheel("FrontWheel", r, 0.62, fy, hub="cream"), _wheel("RearWheel", r, 0.66, ry, hub="cream")]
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
    trim, boxz = _zones(body)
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
    _courier_box(body, (0, -1.95, 1.27), (2.3, 2.2, 1.6), "orange", "white", "blue", walls=boxz)
    objs = [paint.done(), body.done(), *_extra(trim, boxz), _wheel("FrontWheel", r, 0.5, fy, hub="white"), _wheel("RearWheel", r, 0.56, ry, hub="white")]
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
    trim, boxz = _zones(body)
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
    objs = [paint.done(), body.done(), *_extra(trim, boxz), _wheel("FrontWheel", rf, 0.36, fy, hub="yellow"), _wheel("RearWheel", rr, 0.42, ry, hub="yellow")]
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


def van(box=False):
    """Rounded cab-over delivery truck with an open, railed bed so parcels can fly out. box=True is tier 3's Box
    Van: the same cab with a tall courier box, open at the back so the chase camera sees the load."""
    colour = FACTORY["BoxVan" if box else "Van"]
    paint, body = Mesh("Paint"), Mesh("Body")
    trim, boxz = _zones(body)
    r = 1.15
    fy, ry = 3.9, -3.6
    hz = GROUND + r
    # Chassis and bed
    body.box((5.4, 12.6, 0.6), (0, -0.2, -0.25), "charcoal", bevel=0.12)
    if box:
        _box_body(paint, body, colour)
    else:
        _open_bed(paint, body, colour)
    for sx in (-1, 1):
        body.box((0.12, 0.6, 0.9), (sx * 2.6, -6.3, -0.75), "rubber", bevel=0.03)  # mud flaps
    body.box((6.4, 0.5, 0.5), (0, -6.45, -0.25), "charcoal", bevel=0.18)  # rear bumper
    _plate("Plate", (1.5, 0.1, 0.42), (0, -6.74, -0.25))
    for sx in (-1, 1):
        body.box((0.7, 0.12, 0.42), (sx * (2.15 if box else 2.5), -6.5 if box else -6.34, 0.6), "taillight", bevel=0.08)
    _cabover(paint, body, colour)
    # Wheel arches
    for y in (fy, ry):
        for sx in (-1, 1):
            body.box((0.45, 2.9, 0.4), (sx * 3.0, y, hz + r + 0.25), "black", bevel=0.15)
    wheels, objs = {}, []
    for name, y in (("FrontLeft", fy), ("FrontRight", fy), ("RearLeft", ry), ("RearRight", ry)):
        x = -2.55 if "Left" in name else 2.55
        objs.append(_wheel(name, r, 0.9, y, x=x, hub="white"))
        wheels[name] = ((x, y, hz), r)
    objs = [paint.done(), body.done(), *_extra(trim, boxz)] + objs
    az, inner = (2.25, [5.7, 3.6, 7.0]) if box else (1.4, [5.7, 2.5, 7.2])  # anchors sit half the box height up off the floor (0.45)
    meta = _meta(
        seat=(0, 3.6, 0.2),  # centred and low: heads stay under the roof and arms inside the doors (measured in play)
        anchor=[(-1.5, -1.3, az), (1.5, -1.3, az), (-1.5, -4.2, az), (1.5, -4.2, az)],
        wheels=wheels,
        rays=[(-2.5, 3.9, -0.6), (2.5, 3.9, -0.6), (-2.5, -3.6, -0.6), (2.5, -3.6, -0.6)],
        capacity=4,
        size_class=3,
        extra={"boxInnerSize": inner},
    )
    return objs, meta


def _open_bed(paint, body, colour):
    """The Van's bed: low painted sides, steel rails, a tailgate."""
    paint.box((6.2, 7.4, 0.4), (0, -2.6, 0.25), colour, bevel=0.14)  # bed floor
    for sx in (-1, 1):
        paint.box((0.28, 7.4, 1.3), (sx * 2.98, -2.6, 1.05), colour, bevel=0.1)  # bed sides
        body.box((0.05, 7.0, 0.3), (sx * 3.13, -2.6, 0.75), "cream", bevel=0)  # cream stripe
        _badge(body, (sx * 3.12, -2.6, 1.15), "+x" if sx > 0 else "-x", 0.5, disc="red")
        for y in (-5.9, -4.3, -0.9):
            body.box((0.44, 0.3, 2.2), (sx * 2.98, y, 1.5), "steel", bevel=0.1)  # rail posts: 0.08 proud of the bed sides each way (0.01 z-fought in play)
        body.tube((sx * 2.98, -6.2, 2.6), (sx * 2.98, 1.0, 2.6), 0.13, "steel")
    paint.box((6.2, 0.28, 1.3), (0, -6.18, 1.05), colour, bevel=0.1)  # tailgate
    _badge(body, (0, -6.33, 1.05), "-y", 0.48, disc="red")


def _box_body(paint, body, colour, y=-2.6, d=7.4, z0=0.45, h=4.95, w=6.2, badge="red"):
    """A courier box over a truck bed: painted outside, cream inside so the load reads, open at the back with the
    shutter rolled up, a big badge, speed stripes and a reflective band down each side. z0 is the deck's top."""
    zc, hw = z0 + h / 2, w / 2
    body.box((w, d, 0.4), (0, y, z0 - 0.2), "charcoal", bevel=0.1)  # floor
    body.box((w - 0.6, d - 0.4, 0.06), (0, y, z0 + 0.02), "wood", bevel=0)  # deck boards, inside only
    for sx in (-1, 1):
        paint.box((0.12, d, h), (sx * (hw - 0.06), y, zc), colour, bevel=0.05)  # outer skin
        body.box((0.12, d - 0.3, h - 0.1), (sx * (hw - 0.18), y + 0.05, zc), "cream", bevel=0.03)  # inner lining
        body.box((0.04, d - 0.4, 0.45), (sx * (hw + 0.01), y, z0 + 0.75), "white", bevel=0)  # reflective band
        _badge(body, (sx * hw, y + d * 0.15, z0 + h * 0.54), "+x" if sx > 0 else "-x", h * 0.21, disc=badge)
        for k, c in enumerate(("yellow", "orange", "red")):  # speed stripes raking back, proud of the band
            body.box((0.04, 0.42 * h / 4.95, h * 0.85), (sx * (hw + 0.07), y - d * 0.22 - k * 0.62 * h / 4.95, zc), c, rot=(-28, 0, 0), bevel=0)
        for k in range(4):
            body.box((0.06, 0.3, 0.16), (sx * (hw + 0.01), y + d / 2 - 0.6 - k * (d - 1.2) / 3, z0 + 0.3), "orange", bevel=0.03)  # side markers
        body.box((0.36, 0.34, h + 0.1), (sx * (hw - 0.15), y - d / 2 - 0.05, zc), "steel", bevel=0.08)  # rear corner posts
    paint.box((w, 0.24, h), (0, y + d / 2 - 0.12, zc), colour, bevel=0.05)  # front wall, against the cab
    paint.box((w + 0.24, d + 0.24, 0.3), (0, y, z0 + h + 0.1), colour, bevel=0.12)  # roof
    body.box((w - 0.2, d - 0.3, 0.06), (0, y + 0.05, z0 + h - 0.08), "cream", bevel=0)  # ceiling lining
    body.box((w, 0.36, 0.75), (0, y - d / 2 - 0.05, z0 + h - 0.3), "steel", bevel=0.08)  # rear header
    body.cyl(0.42, w - 0.7, (0, y - d / 2 + 0.4, z0 + h - 0.55), "charcoal", rot=(0, 90, 0), segments=20, bevel=0.05)  # rolled-up shutter
    for sx in (-1, 1):
        body.box((0.25, 0.1, 0.25), (sx * (hw - 0.6), y - d / 2 - 0.25, z0 + h + 0.05), "orange", bevel=0.04)  # top clearance lights


def _offroad_wheel(name, r, w, y, x, hub):
    """A big knobbly tyre: the toy tyre plus chunky tread blocks round the outside."""
    m = Mesh(name).tire(r, w, (0, 0, 0), "rubber", hub)
    for k in range(18):
        a = k * math.tau / 18
        for sx in (-1, 1):
            m.box((w * 0.42, 0.34, 0.2), (sx * w * 0.22, math.cos(a) * (r + 0.04), math.sin(a) * (r + 0.04)), "rubber", rot=(-math.degrees(a) + 90, 0, 0), bevel=0.05)
    for sx in (-1, 1):
        m.cyl(r * 0.3, 0.08, (sx * w * 0.5, 0, 0), "chrome", rot=(0, 90, 0), segments=16, bevel=0.03)
        for k in range(6):
            a = k * math.tau / 6
            m.cyl(0.07, 0.06, (sx * w * 0.52, math.cos(a) * r * 0.42, math.sin(a) * r * 0.42), "charcoal", rot=(0, 90, 0), segments=8, bevel=0)
    return m.done((x, y, GROUND + r))


def pickup():
    """Tier 4's Pickup Truck, the depot boss's own ride: a bonneted cab, a bull bar, a roll bar of spotlights and an
    open bed with tie-down rails (a Van-sized load, lashed down)."""
    colour = FACTORY["PickupTruck"]
    paint, body = Mesh("Paint"), Mesh("Body")
    trim, boxz = _zones(body)
    r = 1.15
    fy, ry = 4.6, -4.4
    hz = GROUND + r
    body.box((5.2, 14.4, 0.6), (0, -0.6, -0.3), "charcoal", bevel=0.12)  # chassis
    # Bonnet: long, a bulge down the middle
    paint.box((6.0, 3.8, 1.9), (0, 4.95, 0.95), colour, bevel=0.55, segments=3)
    paint.box((2.2, 3.4, 0.4), (0, 4.95, 1.9), colour, bevel=0.18)  # bulge
    body.box((0.5, 0.8, 0.12), (0, 4.0, 2.1), "charcoal", bevel=0.04)  # scoop
    # Grille, lights, bull bar
    body.box((4.4, 0.24, 1.3), (0, 6.82, 0.95), "chrome", bevel=0.12)
    for i in range(4):
        body.box((3.8, 0.12, 0.14), (0, 6.95, 0.5 + i * 0.3), "charcoal", bevel=0.03)
    _badge(body, (0, 6.95, 0.95), "+y", 0.32, disc="red")
    for sx in (-1, 1):
        body.box((0.9, 0.2, 0.6), (sx * 2.45, 6.82, 1.25), "chrome", bevel=0.1)
        body.box((0.72, 0.22, 0.44), (sx * 2.45, 6.86, 1.25), "headlight", bevel=0.08)
        body.box((0.5, 0.16, 0.2), (sx * 2.45, 6.86, 0.7), "orange", bevel=0.05)
        body.tube((sx * 1.6, 7.35, -0.3), (sx * 1.6, 7.35, 1.6), 0.12, "steel")  # bull bar uprights
    body.sweep([(-2.6, 7.3, 0.2), (-2.4, 7.4, 1.6), (2.4, 7.4, 1.6), (2.6, 7.3, 0.2)], 0.12, "steel")
    body.box((6.4, 0.6, 0.6), (0, 7.0, -0.2), "charcoal", bevel=0.2)  # front bumper
    _plate("PlateFront", (1.5, 0.1, 0.42), (0, 7.32, -0.2))
    # Cab: tall enough for a seated rider (the Van's 5.25 roof, measured in play)
    paint.box((6.0, 4.0, 5.0), (0, 1.05, 2.75), colour, bevel=0.6, segments=3)
    body.box((6.04, 3.9, 0.3), (0, 1.05, 0.7), "charcoal", bevel=0.12)  # belt line
    body.box((5.0, 0.2, 2.2), (0, 3.08, 3.6), "glass", rot=(-14, 0, 0), bevel=0.25)  # windscreen
    body.box((5.2, 0.12, 2.4), (0, 3.0, 3.6), "charcoal", rot=(-14, 0, 0), bevel=0.28)
    body.box((4.4, 0.15, 1.5), (0, -0.97, 3.8), "glass", bevel=0.2)  # rear window
    for sx in (-1, 1):
        body.box((0.15, 3.0, 1.9), (sx * 3.03, 1.1, 3.6), "glass", bevel=0.25)  # side windows
        body.box((0.12, 0.6, 0.12), (sx * 3.07, 0.3, 2.2), "chrome", bevel=0.04)  # door handles
        body.tube((sx * 3.0, 2.8, 2.9), (sx * 3.55, 3.2, 2.9), 0.05, "charcoal")
        body.box((0.18, 0.55, 0.8), (sx * 3.6, 3.25, 2.7), "charcoal", bevel=0.08)  # mirrors
        body.box((0.6, 4.2, 0.16), (sx * 3.1, 0.9, -0.55), "steel", bevel=0.05)  # running boards
    # Roof: a light bar of four round spotlights
    body.box((4.2, 0.6, 0.4), (0, 2.0, 5.4), "charcoal", bevel=0.15)
    for k in range(4):
        x = -1.5 + k
        body.cyl(0.32, 0.3, (x, 2.3, 5.45), "chrome", rot=(90, 0, 0), segments=18, bevel=0.05)
        body.cyl(0.25, 0.32, (x, 2.33, 5.45), "headlight", rot=(90, 0, 0), segments=18, bevel=0.03)
    # Bed: low sides with tie-down rails and yellow hooks, a tailgate
    by, bd = -5.0, 6.8
    body.box((6.0, bd, 0.4), (0, by, 0.2), "charcoal", bevel=0.1)  # floor
    body.box((5.4, bd - 0.4, 0.06), (0, by, 0.42), "steel", bevel=0)  # ribbed liner
    for k in range(6):
        body.box((5.4, 0.12, 0.08), (0, by - bd / 2 + 0.7 + k * 1.08, 0.48), "charcoal", bevel=0)
    for sx in (-1, 1):
        paint.box((0.3, bd, 1.5), (sx * 2.95, by, 1.0), colour, bevel=0.1)
        body.tube((sx * 2.95, by - bd / 2 + 0.2, 1.95), (sx * 2.95, by + bd / 2 - 0.2, 1.95), 0.08, "chrome")  # rail
        for k in range(4):
            yk = by - bd / 2 + 0.8 + k * (bd - 1.6) / 3
            body.tube((sx * 2.95, yk, 1.75), (sx * 2.95, yk, 1.95), 0.06, "chrome")  # rail posts
            body.box((0.12, 0.3, 0.22), (sx * 2.75, yk, 1.45), "yellow", bevel=0.04)  # tie-down hooks
        _badge(body, (sx * 3.1, by + 1.6, 1.0), "+x" if sx > 0 else "-x", 0.5, disc="red")
        body.box((0.12, 0.6, 0.9), (sx * 2.6, by - bd / 2 + 0.2, -0.75), "rubber", bevel=0.03)  # mud flaps
        body.box((0.6, 0.15, 0.75), (sx * 2.45, by - bd / 2 - 0.12, 1.0), "taillight", bevel=0.08)
    paint.box((5.6, 0.28, 1.4), (0, by - bd / 2 + 0.14, 0.95), colour, bevel=0.1)  # tailgate
    _badge(body, (0, by - bd / 2, 1.0), "-y", 0.45, disc="red")
    body.box((6.4, 0.5, 0.5), (0, by - bd / 2 - 0.3, -0.25), "charcoal", bevel=0.18)  # rear bumper
    _plate("Plate", (1.5, 0.1, 0.42), (0, by - bd / 2 - 0.59, -0.25))
    # Roll bar behind the cab with two more spotlights
    for sx in (-1, 1):
        body.tube((sx * 2.6, -1.6, 1.8), (sx * 2.3, -1.6, 4.4), 0.14, "chrome")
        body.cyl(0.3, 0.3, (sx * 1.2, -1.45, 4.75), "chrome", rot=(90, 0, 0), segments=18, bevel=0.05)
        body.cyl(0.23, 0.32, (sx * 1.2, -1.42, 4.75), "headlight", rot=(90, 0, 0), segments=18, bevel=0.03)
    body.tube((-2.3, -1.6, 4.4), (2.3, -1.6, 4.4), 0.14, "chrome")
    # Flared arches
    for y in (fy, ry):
        for sx in (-1, 1):
            body.box((0.6, 3.0, 0.45), (sx * 3.05, y, hz + r + 0.25), "black", bevel=0.18)
    wheels, objs = {}, []
    for name, y in (("FrontLeft", fy), ("FrontRight", fy), ("RearLeft", ry), ("RearRight", ry)):
        x = -2.55 if "Left" in name else 2.55
        objs.append(_offroad_wheel(name, r, 0.95, y, x, "white"))
        wheels[name] = ((x, y, hz), r)
    objs = [paint.done(), body.done(), *_extra(trim, boxz)] + objs
    az = 0.45 + 1.25  # half the 2.5 load height above the bed floor
    meta = _meta(
        seat=(0, 1.05, 0.2),
        anchor=[(-1.4, -3.4, az), (1.4, -3.4, az), (-1.4, -6.6, az), (1.4, -6.6, az)],
        wheels=wheels,
        rays=[(-2.5, fy, -0.6), (2.5, fy, -0.6), (-2.5, ry, -0.6), (2.5, ry, -0.6)],
        capacity=4,
        size_class=3,
        extra={"boxInnerSize": [5.3, 2.5, 6.2]},
    )
    return objs, meta


def deliverytruck():
    """Tier 4's Delivery Truck, the backbone of the fleet: a big square cab-over with a sun visor and air horns,
    wide rear tyres, a chrome fuel tank and a huge courier box."""
    colour = FACTORY["DeliveryTruck"]
    paint, body = Mesh("Paint"), Mesh("Body")
    trim, boxz = _zones(body)
    r = 1.35
    fy, ry = 5.4, -4.9
    hz = GROUND + r
    z0 = 1.15  # deck top
    body.box((5.6, 16.4, 0.7), (0, -0.6, 0.05), "charcoal", bevel=0.14)  # chassis
    _box_body(boxz, body, "white", y=-3.0, d=10.6, z0=z0, h=5.6, w=7.4, badge="red")  # a fleet-white box: the Box zone; the cab takes the paint job
    # Cab: square and tall, a big flat windscreen
    cy, cd, cw, ch = 6.0, 4.6, 7.2, 6.6
    paint.box((cw, cd, ch), (0, cy, ch / 2 - 0.25), colour, bevel=0.45, segments=3)
    body.box((cw + 0.04, cd - 0.3, 0.35), (0, cy, 1.0), "white", bevel=0.12)  # belt line
    body.box((6.2, 0.2, 2.6), (0, cy + cd / 2 + 0.02, 4.0), "glass", rot=(-6, 0, 0), bevel=0.3)
    body.box((6.4, 0.12, 2.8), (0, cy + cd / 2 - 0.06, 4.0), "charcoal", rot=(-6, 0, 0), bevel=0.32)
    body.box((6.8, 0.9, 0.25), (0, cy + cd / 2 + 0.35, 5.55), "charcoal", rot=(8, 0, 0), bevel=0.08)  # sun visor
    for k in range(5):
        body.box((0.3, 0.12, 0.2), (-2.4 + k * 1.2, cy + cd / 2 + 0.05, ch - 0.45), "orange", bevel=0.05)  # roof markers
    # Grille: tall chrome slats, square headlights, a deep bumper with fog lamps
    body.box((3.4, 0.22, 2.0), (0, cy + cd / 2 + 0.02, 1.55), "chrome", bevel=0.15)
    for i in range(6):
        body.box((0.24, 0.14, 1.7), (-1.25 + i * 0.5, cy + cd / 2 + 0.12, 1.55), "charcoal", bevel=0.04)
    _badge(body, (0, cy + cd / 2 + 0.14, 2.9), "+y", 0.4, disc="red")
    for sx in (-1, 1):
        body.box((1.3, 0.2, 0.75), (sx * 2.6, cy + cd / 2 + 0.02, 1.55), "chrome", bevel=0.1)
        body.box((1.1, 0.22, 0.56), (sx * 2.6, cy + cd / 2 + 0.06, 1.55), "headlight", bevel=0.08)
        body.box((0.15, 2.4, 2.0), (sx * (cw / 2 + 0.02), cy + 0.6, 4.1), "glass", bevel=0.25)  # side windows
        body.tube((sx * (cw / 2), cy + 1.6, 4.3), (sx * (cw / 2 + 0.7), cy + 2.0, 4.3), 0.06, "chrome")
        body.box((0.2, 0.6, 1.3), (sx * (cw / 2 + 0.75), cy + 2.05, 4.0), "charcoal", bevel=0.08)  # tall mirrors
        body.cyl(0.18, 1.3, (sx * 0.9, cy - 0.6, ch - 0.1), "chrome", rot=(90, 0, 0), r2=0.3, segments=16, bevel=0.03)  # air horns
        body.box((0.6, 0.6, 0.3), (sx * (cw / 2 - 0.1), cy - 0.4, -0.35), "steel", bevel=0.05)  # steps
        body.box((0.6, 0.6, 0.3), (sx * (cw / 2 - 0.1), cy - 0.4, 0.25), "steel", bevel=0.05)
    body.box((7.6, 0.8, 0.8), (0, cy + cd / 2 + 0.3, 0.0), "charcoal", bevel=0.25)  # bumper
    for sx in (-1, 1):
        body.cyl(0.24, 0.2, (sx * 2.9, cy + cd / 2 + 0.72, 0.0), "headlight", rot=(90, 0, 0), segments=16, bevel=0.03)  # fog lamps
    _plate("PlateFront", (1.8, 0.1, 0.5), (0, cy + cd / 2 + 0.72, 0.0))
    # Under the box: a chrome fuel tank, side guards, mud flaps
    body.cyl(0.6, 2.4, (3.0, 0.3, -0.1), "chrome", rot=(90, 0, 0), segments=24, bevel=0.1)
    for sx in (-1, 1):
        body.box((0.12, 5.0, 0.25), (sx * 3.5, -2.0, 0.0), "steel", bevel=0.04)
        body.box((0.12, 5.0, 0.25), (sx * 3.5, -2.0, -0.6), "steel", bevel=0.04)
        body.box((0.12, 0.9, 1.1), (sx * 3.0, ry - 1.9, -0.6), "rubber", bevel=0.03)
        body.box((0.9, 0.15, 0.5), (sx * 2.8, -8.45, 0.5), "taillight", bevel=0.08)
    body.box((7.2, 0.5, 0.5), (0, -8.5, -0.2), "charcoal", bevel=0.18)  # rear bumper
    _plate("Plate", (1.6, 0.1, 0.45), (0, -8.79, -0.2))
    # Arches
    for y in (fy, ry):
        for sx in (-1, 1):
            body.box((0.6, 3.4, 0.45), (sx * 3.35, y, hz + r + 0.25), "black", bevel=0.18)
    wheels, objs = {}, []
    for name, y, w in (("FrontLeft", fy, 1.0), ("FrontRight", fy, 1.0), ("RearLeft", ry, 1.5), ("RearRight", ry, 1.5)):
        x = (-1 if "Left" in name else 1) * (2.65 if w < 1.2 else 2.9)
        objs.append(_wheel(name, r, w, y, x=x, hub="white"))
        wheels[name] = ((x, y, hz), r)
    objs = [paint.done(), body.done(), *_extra(trim, boxz)] + objs
    az = z0 + 2.2
    meta = _meta(
        seat=(0, 5.8, 0.9),  # the cab floor sits higher than the Van's: seat and roof keep the Van's headroom
        anchor=[(-1.8, -0.8, az), (1.8, -0.8, az), (-1.8, -5.2, az), (1.8, -5.2, az)],
        wheels=wheels,
        rays=[(-2.6, fy, -0.6), (2.6, fy, -0.6), (-2.6, ry, -0.6), (2.6, ry, -0.6)],
        capacity=4,
        size_class=4,
        extra={"boxInnerSize": [6.6, 4.4, 9.4]},
    )
    return objs, meta


def _cabover(paint, body, colour):
    """The Van family's cab: soft and round like a toy truck, a smiling grille and a roof sign."""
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
    _plate("PlateFront", (1.6, 0.1, 0.45), (0, 6.47, -0.1))
    # Roof: a sign box with the badge, lit beacons at each end
    body.box((3.2, 1.0, 0.9), (0, 3.6, 5.8), "white", bevel=0.25, segments=3)
    _badge(body, (0, 4.1, 5.8), "+y", 0.36, disc="red")
    _badge(body, (0, 3.1, 5.8), "-y", 0.36, disc="red")
    for sx in (-1, 1):
        body.cyl(0.3, 0.45, (sx * 1.95, 3.6, 5.65), "neonorange", segments=16, bevel=0.1)
        body.cyl(0.33, 0.12, (sx * 1.95, 3.6, 5.4), "charcoal", segments=16, bevel=0.03)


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
    trim, boxz = _zones(body)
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
    bx, by, bz = 0, -2.4, 0.85  # 0.24 studs behind the rider's back (measured in Play, as the moped)
    for sx in (-1, 1):
        body.tube((sx * 0.45, ry, hz), (sx * 0.55, by, 0.02), 0.05, "charcoal")
        body.tube((sx * 0.3, -0.45, 0.28), (sx * 0.55, -1.2, 0.02), 0.05, "charcoal")
    body.box((1.3, 1.9, 0.1), (bx, by, 0.02), "charcoal", bevel=0.02)
    _courier_box(body, (bx, by, bz), (2.3, 2.2, 1.6), "teal", "white", "magenta", walls=boxz)
    body.box((0.32, 0.14, 0.16), (0, by - 1.18, 0.3), "taillight", bevel=0.05)
    objs = [paint.done(), body.done(), *_extra(trim, boxz), _wheel("FrontWheel", r, 0.5, fy, hub="magenta"), _wheel("RearWheel", r, 0.55, ry, hub="magenta")]
    meta = _meta(
        seat=(0, -0.38, 0.92),
        anchor=[(bx, by, bz)],
        wheels={"FrontWheel": (front_hub, r), "RearWheel": (rear_hub, r)},
        rays=[(-0.6, 1.8, -0.4), (0.6, 1.8, -0.4), (-0.6, -1.7, -0.4), (0.6, -1.7, -0.4)],
        extra={"boxInnerSize": [1.94, 1.46, 1.84]},
    )
    return objs, meta


def semi():
    """Tier 5's Semi with Trailer: a long-nosed tractor (chrome grille, twin stacks, a sleeper) and a 22-stud box
    trailer on a kingpin. The trailer is its own physics body in the game (see Vehicles.luau): it sways and can
    jack-knife. Trailer parts are named Trailer* so the game welds them to the trailer, not the tractor."""
    colour = FACTORY["Semi"]
    paint, body = Mesh("Paint"), Mesh("Body")
    trim, boxz = _zones(body)
    r = 1.35
    fy, ry = 5.8, -3.9
    hz = GROUND + r
    body.box((5.2, 15.2, 0.7), (0, 1.0, 0.05), "charcoal", bevel=0.14)  # chassis
    # Long bonnet and a tall chrome grille
    paint.box((6.4, 4.6, 2.7), (0, 6.5, 1.55), colour, bevel=0.6, segments=3)
    body.box((4.2, 0.3, 2.6), (0, 8.85, 1.35), "chrome", bevel=0.2)
    for i in range(7):
        body.box((0.22, 0.16, 2.2), (-1.5 + i * 0.5, 9.0, 1.35), "charcoal", bevel=0.04)
    _badge(body, (0, 8.95, 2.95), "+y", 0.38, disc="red")
    for sx in (-1, 1):
        body.box((1.1, 0.3, 0.7), (sx * 2.65, 8.7, 1.65), "chrome", bevel=0.12)
        body.box((0.9, 0.32, 0.5), (sx * 2.65, 8.73, 1.65), "headlight", bevel=0.1)
        for k in range(3):
            body.box((0.25, 0.12, 0.18), (sx * (0.9 + k * 0.6), 7.8, 2.95), "orange", bevel=0.04)  # bonnet markers
    body.box((7.4, 0.9, 0.9), (0, 9.2, -0.15), "chrome", bevel=0.3)  # bumper
    body.box((1.8, 0.1, 0.45), (0, 9.66, -0.15), "white", bevel=0.04)
    # Cab and sleeper: the Van's headroom over the seat (roof 5.2 above it, measured in play)
    paint.box((6.6, 3.6, 5.5), (0, 2.4, 2.95), colour, bevel=0.55, segments=3)
    paint.box((6.6, 2.8, 6.3), (0, -0.7, 3.35), colour, bevel=0.55, segments=3)  # sleeper
    body.box((6.64, 6.2, 0.35), (0, 1.1, 0.9), "white", bevel=0.12)  # belt stripe
    body.box((5.4, 0.2, 2.1), (0, 4.22, 4.1), "glass", rot=(-10, 0, 0), bevel=0.25)
    body.box((5.6, 0.12, 2.3), (0, 4.15, 4.1), "charcoal", rot=(-10, 0, 0), bevel=0.28)
    body.box((5.8, 1.2, 0.3), (0, 4.6, 5.5), "charcoal", rot=(10, 0, 0), bevel=0.1)  # visor
    for sx in (-1, 1):
        body.box((0.15, 2.4, 1.9), (sx * 3.32, 2.6, 4.0), "glass", bevel=0.25)
        body.box((0.15, 1.2, 0.9), (sx * 3.32, -0.7, 4.6), "glass", bevel=0.2)  # sleeper bunk window
        body.tube((sx * 3.3, 3.6, 4.4), (sx * 4.1, 4.2, 4.4), 0.06, "chrome")
        body.box((0.2, 0.6, 1.5), (sx * 4.15, 4.25, 4.0), "chrome", bevel=0.08)  # west-coast mirrors
        # twin chrome stacks behind the cab
        body.tube((sx * 3.55, -2.3, 0.3), (sx * 3.55, -2.3, 8.2), 0.26, "chrome")
        body.cyl(0.3, 0.5, (sx * 3.55, -2.3, 8.3), "charcoal", segments=16, bevel=0.05)
        body.box((0.12, 1.2, 1.6), (sx * 3.45, -2.3, 4.3), "steel", bevel=0.04)  # heat shields
        body.cyl(0.75, 2.6, (sx * 3.0, 1.6, -0.05), "chrome", rot=(90, 0, 0), segments=24, bevel=0.12)  # fuel tanks
        body.box((0.6, 0.7, 0.28), (sx * 3.25, 3.2, 0.25), "steel", bevel=0.05)  # steps
        body.box((0.12, 0.9, 1.2), (sx * 2.9, ry - 1.9, -0.55), "rubber", bevel=0.03)  # mud flaps
    # Roof air horns and a light bar
    for sx in (-1, 1):
        body.cyl(0.2, 1.4, (sx * 0.8, 1.5, 5.85), "chrome", rot=(90, 0, 0), r2=0.34, segments=16, bevel=0.03)
    for k in range(5):
        body.box((0.3, 0.14, 0.22), (-2.0 + k, 4.05, 5.85), "orange", bevel=0.05)
    body.cyl(1.25, 0.25, (0, -3.6, 0.55), "steel", segments=28, bevel=0.05)  # fifth wheel
    # Arches
    for y in (fy, ry):
        for sx in (-1, 1):
            body.box((0.6, 3.4, 0.45), (sx * 3.3, y, hz + r + 0.25), "black", bevel=0.18)
    wheels, objs = {}, []
    for name, y, w in (("FrontLeft", fy, 1.0), ("FrontRight", fy, 1.0), ("RearLeft", ry, 1.5), ("RearRight", ry, 1.5)):
        x = (-1 if "Left" in name else 1) * (2.7 if w < 1.2 else 2.85)
        objs.append(_wheel(name, r, w, y, x=x, hub="white"))
        wheels[name] = ((x, y, hz), r)

    # The trailer: a fleet-white box on a kingpin just behind the sleeper
    trailer = Mesh("TrailerBody")
    tbox = Mesh("TrailerBox")  # the Box paint zone, welded to the trailer (its name starts "Trailer")
    tbox.flat = "white"
    ty, td, tz0, th, tw = -13.7, 22.0, 1.5, 5.8, 7.6
    kingpin = (0, -3.6, 0.8)
    _box_body(tbox, trailer, "white", y=ty, d=td, z0=tz0, h=th, w=tw, badge="red")
    trailer.box((5.0, td - 1.0, 0.5), (0, ty, tz0 - 0.55), "charcoal", bevel=0.1)  # frame rails
    for sx in (-1, 1):
        trailer.box((0.3, 0.3, 1.9), (sx * 2.2, -7.5, 0.0), "steel", bevel=0.05)  # landing gear legs
        trailer.box((0.8, 0.5, 0.15), (sx * 2.2, -7.5, -0.9), "charcoal", bevel=0.04)
        trailer.box((0.1, 9.0, 0.9), (sx * 3.6, -12.5, 0.75), "steel", bevel=0.04)  # side skirts
        trailer.box((0.12, 0.9, 1.2), (sx * 3.0, -23.6, -0.55), "rubber", bevel=0.03)  # mud flaps
        trailer.box((1.0, 0.15, 0.5), (sx * 3.0, ty - td / 2 - 0.15, 0.9), "taillight", bevel=0.08)
    trailer.box((6.4, 0.3, 0.3), (0, ty - td / 2 - 0.2, -0.3), "steel", bevel=0.08)  # under-ride bar
    _plate("TrailerPlate", (1.5, 0.1, 0.42), (0, ty - td / 2 - 0.4, -0.3))  # "Trailer...": welds to the trailer
    trailer.cyl(0.35, 0.3, kingpin, "steel", segments=16, bevel=0.03)
    objs += [paint.done(), body.done(), *_extra(trim, boxz), trailer.done(), tbox.done()]
    twheels = {}
    for name, x, y in (("TrailerWheelL1", -2.85, -20.4), ("TrailerWheelR1", 2.85, -20.4), ("TrailerWheelL2", -2.85, -22.2), ("TrailerWheelR2", 2.85, -22.2)):
        objs.append(_wheel(name, r, 1.5, y, x=x, hub="white"))
        twheels[name] = (x, y, hz)
    rb = lambda v: [round(v[0], 3), round(v[2], 3), round(-v[1], 3)]
    meta = _meta(
        seat=(0, 2.4, 0.4),
        anchor=[(-1.8, -9.0, tz0 + 2.2), (1.8, -9.0, tz0 + 2.2), (-1.8, -18.4, tz0 + 2.2), (1.8, -18.4, tz0 + 2.2)],
        wheels=wheels,
        rays=[(-2.6, fy, -0.6), (2.6, fy, -0.6), (-2.6, ry, -0.6), (2.6, ry, -0.6)],
        capacity=4,
        size_class=5,
        extra={
            "boxInnerSize": [tw - 0.6, 4.4, td - 1.4],
            # physics: a slab under the deck on a ball joint at the kingpin, four free-rolling wheels
            "trailer": {
                "kingpin": rb(kingpin),
                "body": [tw - 1.0, 0.5, td - 0.6],
                "bodyCentre": rb((0, ty, 1.25)),
                "wheels": {n: {"centre": rb(c), "radius": r, "width": 1.5} for n, c in twheels.items()},
            },
        },
    )
    return objs, meta


def snowmobile():
    """Tier 6's Snowmobile: skis in front, a rubber track, and a hitched cargo sled behind (it carries a Van's
    load). No spinning wheels: the suspension rays sit on the skis and the sled's runners."""
    colour = FACTORY["Snowmobile"]
    paint, body = Mesh("Paint"), Mesh("Body")
    trim, boxz = _zones(body)
    g = GROUND
    # Skis: long, upturned tips, chrome struts up to the hood
    for sx in (-1, 1):
        x = sx * 1.55
        body.box((0.55, 3.4, 0.14), (x, 4.3, g + 0.1), "black", bevel=0.05)
        body.box((0.55, 0.9, 0.14), (x, 6.25, g + 0.35), "black", rot=(35, 0, 0), bevel=0.05)
        body.box((0.12, 3.0, 0.12), (x, 4.3, g + 0.2), "neonorange", bevel=0)  # keel stripe
        body.tube((x, 4.3, g + 0.2), (sx * 0.9, 3.9, -0.6), 0.12, "chrome")
        body.tube((x, 4.0, g + 0.2), (sx * 0.8, 2.6, -0.7), 0.09, "chrome")
        body.cyl(0.18, 0.9, (sx * 1.2, 3.7, -0.9), "yellow", rot=(25 * sx, 0, 0), segments=12, bevel=0.04)  # shock
    # Hood: a fat rounded nose with twin headlights and a tinted screen
    paint.sphere(1, (0, 3.4, -0.35), colour, scale=(1.55, 2.6, 0.95), segments=28, rings=16)
    paint.box((3.0, 3.6, 0.8), (0, 1.3, -0.75), colour, bevel=0.3, segments=3)  # side panels
    body.box((3.1, 6.6, 0.5), (0, 0.6, -1.15), "charcoal", bevel=0.2)  # belly pan
    for sx in (-1, 1):
        body.cyl(0.33, 0.2, (sx * 0.65, 5.75, -0.2), "chrome", rot=(70, 0, 0), segments=20, bevel=0.03)
        body.cyl(0.26, 0.22, (sx * 0.65, 5.8, -0.18), "headlight", rot=(70, 0, 0), segments=20, bevel=0.03)
        body.box((0.06, 2.6, 0.18), (sx * 1.52, 2.6, -0.4), "neonorange", bevel=0)  # side flash
        _badge(body, (sx * 1.5, 1.2, -0.75), "+x" if sx > 0 else "-x", 0.38, disc="red")
    body.box((2.2, 0.12, 1.3), (0, 2.45, 0.6), "tint", rot=(-35, 0, 0), bevel=0.15)  # windscreen
    body.tube((-1.1, 1.75, 0.75), (1.1, 1.75, 0.75), 0.07, "charcoal")  # handlebar
    body.tube((0, 2.3, 0.2), (0, 1.8, 0.75), 0.1, "charcoal")
    for sx in (-1, 1):
        body.cyl(0.12, 0.42, (sx * 1.0, 1.75, 0.75), "rubber", rot=(0, 90, 0), segments=12)
        body.box((0.3, 0.12, 0.3), (sx * 0.9, 1.95, 0.8), "black", bevel=0.05)  # hand guards
    # Track: a rubber belt with lugs, bogie wheels showing at the sides
    body.box((2.2, 5.6, 1.1), (0, -1.6, g + 0.6), "rubber", bevel=0.45, segments=3)
    for k in range(14):
        body.box((2.24, 0.16, 0.12), (0, -4.1 + k * 0.38, g + 0.06), "black", bevel=0.02)
    for sx in (-1, 1):
        for k in range(4):
            body.cyl(0.32, 0.12, (sx * 1.13, -3.6 + k * 1.3, g + 0.5), "charcoal", rot=(0, 90, 0), segments=16, bevel=0.03)
    # Seat, grab rail, tail light, snow flap
    body.box((1.5, 3.2, 0.5), (0, -0.9, 0.15), "black", bevel=0.22, segments=3)
    body.box((1.54, 1.2, 0.08), (0, -1.5, 0.42), "neonorange", bevel=0.02)
    body.tube((-0.8, -2.6, 0.2), (0.8, -2.6, 0.2), 0.06, "chrome")
    paint.box((2.6, 1.6, 0.45), (0, -3.3, -0.5), colour, bevel=0.18)  # tunnel cover
    body.box((0.7, 0.14, 0.24), (0, -4.12, -0.45), "taillight", bevel=0.05)
    body.box((2.0, 0.08, 0.7), (0, -4.3, -1.0), "black", bevel=0.03)  # snow flap
    body.tube((0.7, -3.4, -0.9), (0.9, -4.2, -0.4), 0.1, "chrome")  # exhaust
    # Hitch and the cargo sled: wooden tub on steel runners, the courier badge on the back
    body.tube((0, -4.1, -1.0), (0, -5.4, -1.0), 0.1, "steel")
    body.tube((-1.2, -5.4, -1.0), (1.2, -5.4, -1.0), 0.08, "steel")
    sy, sd, sw = -9.2, 7.6, 6.2
    for sx in (-1, 1):
        x = sx * 2.6
        body.box((0.3, sd, 0.14), (x, sy, g + 0.1), "steel", bevel=0.05)
        body.box((0.3, 0.8, 0.14), (x, sy + sd / 2 + 0.3, g + 0.3), "steel", rot=(30, 0, 0), bevel=0.05)
        for k in range(3):
            body.tube((x, sy - 2.8 + k * 2.8, g + 0.15), (x * 0.95, sy - 2.8 + k * 2.8, -1.0), 0.07, "steel")  # stanchions
        body.tube((x, sy + sd / 2 - 0.1, -1.0), (sx * 1.2, -5.4, -1.0), 0.07, "steel")  # A-frame to the hitch
    body.box((sw, sd, 0.4), (0, sy, -1.0), "wood", bevel=0.1)  # deck: top at -0.8
    for sx in (-1, 1):
        body.box((0.25, sd, 1.4), (sx * (sw / 2 - 0.125), sy, -0.1), "wood", bevel=0.06)
        body.box((0.06, sd - 0.4, 0.25), (sx * (sw / 2 + 0.01), sy, 0.1), "neonorange", bevel=0)
    body.box((sw, 0.25, 1.4), (0, sy + sd / 2 - 0.125, -0.1), "wood", bevel=0.06)
    body.box((sw, 0.25, 1.4), (0, sy - sd / 2 + 0.125, -0.1), "wood", bevel=0.06)
    for sx in (-1, 1):
        for sy2 in (-1, 1):
            body.box((0.35, 0.35, 1.6), (sx * (sw / 2 - 0.1), sy + sy2 * (sd / 2 - 0.1), -0.05), "steel", bevel=0.08)
    _badge(body, (0, sy - sd / 2, -0.1), "-y", 0.5, disc="red")
    for sx in (-1, 1):
        body.box((0.5, 0.14, 0.25), (sx * 2.4, sy - sd / 2 - 0.08, 0.35), "taillight", bevel=0.05)
    objs = [paint.done(), body.done(), *_extra(trim, boxz)]
    az = -0.8 + 1.25
    meta = _meta(
        seat=(0, -0.7, 0.45),
        anchor=[(-1.4, sy + 1.7, az), (1.4, sy + 1.7, az), (-1.4, sy - 1.7, az), (1.4, sy - 1.7, az)],
        wheels={},
        rays=[(-1.55, 4.6, -0.6), (1.55, 4.6, -0.6), (-2.6, sy - 2.8, -0.6), (2.6, sy - 2.8, -0.6)],
        capacity=4,
        size_class=3,
        extra={"boxInnerSize": [sw - 0.5, 2.5, sd - 0.5]},
    )
    return objs, meta


def monstertruck():
    """Tier 6's Monster Truck: chest-high tyres on long chrome shocks, a blower through the bonnet, a roll cage,
    flames down the sides and a bed up top for the load."""
    colour = FACTORY["MonsterTruck"]
    paint, body = Mesh("Paint"), Mesh("Body")
    trim, boxz = _zones(body)
    r = 2.3
    fy, ry = 5.4, -4.8
    hz = GROUND + r
    wx = 4.3  # wheel centres, either side
    # Chassis: tube frame, axles, shocks
    body.box((3.4, 14.0, 0.7), (0, 0.3, 1.6), "charcoal", bevel=0.15)
    for y in (fy, ry):
        body.tube((-wx, y, hz), (wx, y, hz), 0.35, "charcoal")  # axle
        body.cyl(0.8, 0.9, (0, y, hz), "steel", rot=(0, 90, 0), segments=20, bevel=0.1)  # diff
        for sx in (-1, 1):
            for dy in (-0.6, 0.6):
                body.tube((sx * 2.6, y + dy, hz + 0.2), (sx * 1.7, y + dy * 0.5, 2.75), 0.2, "chrome")  # long shocks, tops under the bed floor
                body.tube((sx * 2.55, y + dy, hz + 0.5), (sx * 1.85, y + dy * 0.6, 2.4), 0.3, "yellow")  # springs
    # Bonnet with a chrome blower and twin intakes, the cab, the bed
    z0 = 2.0
    paint.box((6.6, 4.6, 2.2), (0, 5.5, z0 + 1.1), colour, bevel=0.6, segments=3)
    body.box((1.8, 1.8, 0.9), (0, 5.3, z0 + 2.6), "chrome", bevel=0.2)  # blower
    for sx in (-1, 1):
        body.cyl(0.4, 0.8, (sx * 0.45, 5.3, z0 + 3.4), "chrome", segments=16, bevel=0.05)
        body.cyl(0.32, 0.82, (sx * 0.45, 5.3, z0 + 3.42), "black", segments=16, bevel=0)
    body.box((4.2, 0.24, 1.5), (0, 7.82, z0 + 1.0), "chrome", bevel=0.15)
    for i in range(5):
        body.box((3.6, 0.12, 0.14), (0, 7.95, z0 + 0.45 + i * 0.28), "charcoal", bevel=0.03)
    for sx in (-1, 1):
        body.cyl(0.42, 0.2, (sx * 2.5, 7.85, z0 + 1.3), "chrome", rot=(90, 0, 0), segments=20, bevel=0.03)
        body.cyl(0.34, 0.22, (sx * 2.5, 7.88, z0 + 1.3), "headlight", rot=(90, 0, 0), segments=20, bevel=0.03)
    body.box((7.2, 0.7, 0.7), (0, 8.1, z0 - 0.1), "charcoal", bevel=0.25)
    cz0 = 3.1  # cab floor: the seat sits on it, the roof 5.2 above (the Van's headroom, measured in play)
    paint.box((6.6, 4.0, 5.6), (0, 1.3, cz0 + 2.5), colour, bevel=0.6, segments=3)
    body.box((5.2, 0.2, 2.2), (0, 3.32, cz0 + 3.4), "tint", rot=(-12, 0, 0), bevel=0.25)
    body.box((4.4, 0.15, 1.5), (0, -0.72, cz0 + 3.6), "tint", bevel=0.2)
    for sx in (-1, 1):
        body.box((0.15, 2.8, 1.9), (sx * 3.33, 1.4, cz0 + 3.4), "tint", bevel=0.25)
        # flames licking back from the bonnet
        for k, (c, ln, dz) in enumerate((("red", 2.6, 0.0), ("orange", 2.0, 0.42), ("yellow", 1.4, 0.84))):  # on the doors, clear of the fenders
            body.box((0.06, ln, 0.36), (sx * 3.34, 2.7 - ln / 2, cz0 + 0.9 + dz), c, bevel=0.04)
            body.box((0.06, 0.7, 0.3), (sx * 3.34, 2.7 - ln - 0.2, cz0 + 1.05 + dz), c, rot=(-30, 0, 0), bevel=0.04)
        body.tube((sx * 3.6, 4.6, z0 + 1.2), (sx * 3.6, 4.6, cz0 + 6.4), 0.22, "chrome")  # side stacks
        body.cyl(0.26, 0.4, (sx * 3.6, 4.6, cz0 + 6.5), "charcoal", segments=16, bevel=0.04)
    # Roll cage over the cab with four spotlights
    for sx in (-1, 1):
        body.tube((sx * 2.9, 3.1, cz0 + 5.0), (sx * 2.9, -0.8, cz0 + 5.0), 0.12, "chrome")
    for y in (3.1, -0.8):
        body.tube((-2.9, y, cz0 + 5.0), (2.9, y, cz0 + 5.0), 0.12, "chrome")
    for k in range(4):
        x = -1.8 + k * 1.2
        body.cyl(0.32, 0.3, (x, 3.3, cz0 + 5.2), "chrome", rot=(90, 0, 0), segments=18, bevel=0.05)
        body.cyl(0.25, 0.32, (x, 3.33, cz0 + 5.2), "headlight", rot=(90, 0, 0), segments=18, bevel=0.03)
    # Bed: high sides, a tailgate with the badge
    by, bd = -4.9, 7.8
    bz = 3.1  # floor top
    body.box((6.6, bd, 0.4), (0, by, bz - 0.2), "charcoal", bevel=0.1)
    for sx in (-1, 1):
        paint.box((0.3, bd, 1.8), (sx * 3.15, by, bz + 0.7), colour, bevel=0.1)
        body.box((0.06, bd - 0.6, 0.3), (sx * 3.31, by, bz + 0.9), "white", bevel=0)
        _badge(body, (sx * 3.3, by - 1.8, bz + 0.65), "+x" if sx > 0 else "-x", 0.5, disc="red")
    paint.box((6.0, 0.3, 1.8), (0, by - bd / 2 + 0.15, bz + 0.7), colour, bevel=0.1)
    _badge(body, (0, by - bd / 2, bz + 0.7), "-y", 0.5, disc="red")
    for sx in (-1, 1):
        body.box((0.8, 0.15, 0.5), (sx * 2.4, by - bd / 2 - 0.05, bz + 1.4), "taillight", bevel=0.08)
    # Fenders over each tyre
    for y in (fy, ry):
        for sx in (-1, 1):
            body.box((2.4, 3.6, 0.3), (sx * wx, y, hz + r + 0.35), "black", rot=(0, -8 * sx, 0), bevel=0.12)
    wheels, objs = {}, []
    for name, y in (("FrontLeft", fy), ("FrontRight", fy), ("RearLeft", ry), ("RearRight", ry)):
        x = -wx if "Left" in name else wx
        objs.append(_offroad_wheel(name, r, 2.0, y, x, "neonorange"))
        wheels[name] = ((x, y, hz), r)
    objs = [paint.done(), body.done(), *_extra(trim, boxz)] + objs
    az = bz + 1.25
    meta = _meta(
        seat=(0, 1.3, cz0 + 0.2),
        anchor=[(-1.4, by + 1.7, az), (1.4, by + 1.7, az), (-1.4, by - 1.7, az), (1.4, by - 1.7, az)],
        wheels=wheels,
        rays=[(-wx, fy, hz), (wx, fy, hz), (-wx, ry, hz), (wx, ry, hz)],  # from the hubs: the long travel
        capacity=4,
        size_class=4,
        extra={"boxInnerSize": [5.7, 2.5, bd - 0.6]},
    )
    return objs, meta


def _hull_rings(y0, y1, beam, deck, keel, steps=16, bow_from=0.45, bow_w=0.22, sheer=0.9, rise=1.7, waterline=None):
    """Cross-sections for a toy boat hull from the transom (y0) to the bow (y1). Full beam aft, a rounded taper
    over the front `bow_from` share, the deck sheering up and the keel rising to a forefoot at the bow. With
    `waterline`, returns (topsides, bottom) ring sets split there, for a two-colour hull."""
    tops, bottoms = [], []
    for k in range(steps + 1):
        t = k / steps
        y = y0 + (y1 - y0) * t
        b = max(0.0, (t - (1 - bow_from)) / bow_from)  # 0 aft, 1 at the bow
        w = bow_w + (beam / 2 - bow_w) * math.cos(b * math.pi / 2) ** 0.8
        zd = deck + sheer * b * b
        zk = keel + rise * b**1.6
        wl = waterline if waterline is not None else (zd + zk) / 2
        wl = min(wl, zd - 0.1)
        zk = min(zk, wl - 0.1)
        ww = w * 0.97  # a touch of flare above the waterline
        wb = w * 0.6
        tops.append([(-w, y, zd), (-ww, y, wl), (ww, y, wl), (w, y, zd)])
        bottoms.append([(-ww, y, wl), (-wb, y, (wl + zk) / 2 - 0.15), (0, y, zk), (wb, y, (wl + zk) / 2 - 0.15), (ww, y, wl)])
    return tops, bottoms


def cargoboat():
    """Tier 5's Cargo Boat: a chunky toy cargo launch. Deep rounded hull riding low in the water (red below the
    waterline), an open helm console (no roof: any avatar fits), a cargo well aft for a Van's load, twin
    outboards on the transom, tyre fenders and the courier badge on the bows. Floats on the suspension rays,
    which see only water for this vehicle (the waterline sits where other vehicles' ground is)."""
    colour = FACTORY["CargoBoat"]
    paint, body = Mesh("Paint"), Mesh("Body")
    trim, boxz = _zones(body)
    wl = GROUND  # waterline: the rays rest on the water surface here
    y0, y1, beam, deck = -8.0, 9.5, 7.2, -0.2
    tops, bottoms = _hull_rings(y0, y1, beam, deck, wl - 1.2, waterline=wl)
    paint.loft(tops, colour)
    body.loft(bottoms, "red")
    # boot stripe and rubbing strake: thin bands just proud of the hull, so nothing is coplanar
    edge = [(r[0][0] - 0.06, r[0][1], r[0][2] - 0.25) for r in tops]
    body.sweep(edge, 0.16, "white")
    body.sweep([(-x, y, z) for x, y, z in edge], 0.16, "white")
    # deck planking and the gunwale cap
    body.box((beam - 0.6, 9.6, 0.16), (0, -3.2, deck + 0.06), "wood", bevel=0.04)
    for k in range(9):
        body.box((beam - 0.6, 0.05, 0.02), (0, -7.6 + k * 1.1, deck + 0.15), "darkbrown", bevel=0)
    # cargo well aft: low coaming round the deck where four Van parcels sit
    cy, cd, cw = -3.6, 7.6, 6.2
    for sx in (-1, 1):
        body.box((0.25, cd, 0.9), (sx * (cw / 2 + 0.05), cy, deck + 0.5), "cream", bevel=0.1)
    body.box((cw + 0.35, 0.25, 0.9), (0, cy + cd / 2 + 0.05, deck + 0.5), "cream", bevel=0.1)
    body.box((cw + 0.35, 0.25, 0.9), (0, y0 + 0.2, deck + 0.5), "cream", bevel=0.1)
    for sx in (-1, 1):  # mooring cleats and bollards
        body.cyl(0.25, 0.5, (sx * 2.9, y0 + 0.8, deck + 0.3), "charcoal", segments=12, bevel=0.06)
        body.box((0.2, 0.9, 0.18), (sx * 2.9, y0 + 0.8, deck + 0.58), "charcoal", bevel=0.06)
    # helm: console with a wheel, a screen and a little windscreen, the seat behind it
    hy = 1.6
    body.box((2.6, 1.3, 1.6), (0, hy + 1.6, deck + 0.85), "white", bevel=0.3, segments=3)
    body.box((2.2, 0.12, 0.9), (0, hy + 2.35, deck + 2.0), "tint", rot=(-20, 0, 0), bevel=0.12)
    body.box((0.9, 0.08, 0.5), (0.6, hy + 0.95, deck + 1.55), "screen", rot=(-30, 0, 0), bevel=0.03)
    wheel_at = (-0.35, hy + 0.9, deck + 1.55)
    body.lathe([(0.55, -0.05), (0.62, 0), (0.55, 0.05), (0.48, 0)], wheel_at, "wood", rot=(60, 0, 0), segments=24)
    for k in range(6):  # spokes with handles
        a = k * math.tau / 6
        dx, dz = math.cos(a) * 0.55, math.sin(a) * 0.55
        body.tube((wheel_at[0], wheel_at[1], wheel_at[2]), (wheel_at[0] + dx, wheel_at[1] + dz * 0.5, wheel_at[2] + dz * 0.87), 0.04, "wood")
    body.cyl(0.12, 0.2, wheel_at, "chrome", rot=(60, 0, 0), segments=12, bevel=0.03)
    body.box((1.6, 1.4, 0.5), (0, hy - 0.2, deck + 0.5), "charcoal", bevel=0.2)  # seat base
    body.box((1.5, 1.2, 0.35), (0, hy - 0.2, deck + 0.9), "navy", bevel=0.15)  # cushion
    # bow: rubber bumper, an anchor, red and green running lights
    body.cyl(0.4, 1.0, (0, y1 + 0.05, deck + 0.5), "rubber", segments=14, bevel=0.15)
    body.box((0.5, 0.12, 0.8), (0, y1 - 1.2, deck + 0.35), "charcoal", rot=(0, 0, 0), bevel=0.04)
    for sx, c in ((-1, "red"), (1, "neongreen")):
        body.sphere(0.16, (sx * 1.15, hy + 1.6, deck + 1.68), c)  # running lights on the console's top corners
        _badge(body, (sx * 3.56, -1.0, deck - 0.6), "+x" if sx > 0 else "-x", 0.55, disc="red")  # on the flared side
    # tyre fenders hung over the side
    for sx in (-1, 1):
        for fy in (-5.0, 0.5):
            body.tire(0.45, 0.35, (sx * (beam / 2 + 0.2), fy, deck - 0.6), "rubber", "rubber", rot=(0, 90, 0), segments=14)
            body.tube((sx * (beam / 2 + 0.15), fy, deck - 0.15), (sx * (beam / 2 - 0.1), fy, deck + 0.2), 0.04, "tan")
    # twin outboards on the transom
    for sx in (-1, 1):
        x = sx * 1.5
        body.box((0.9, 1.1, 1.3), (x, y0 - 0.55, deck + 0.4), "charcoal", bevel=0.3, segments=3)
        body.box((0.92, 1.12, 0.16), (x, y0 - 0.55, deck + 0.35), "neonorange", bevel=0.04)
        body.box((0.3, 0.5, 2.4), (x, y0 - 0.65, wl - 0.6), "charcoal", bevel=0.08)
        body.cyl(0.18, 0.6, (x, y0 - 0.75, wl - 1.6), "steel", rot=(90, 0, 0), segments=12, bevel=0.04)
        for k in range(3):
            body.box((0.12, 0.08, 0.7), (x, y0 - 1.05, wl - 1.6), "steel", rot=(0, k * 120, 0), bevel=0.02)
    body.box((0.7, 0.14, 0.24), (0, y0 - 0.02, deck - 0.3), "taillight", bevel=0.05)
    objs = [paint.done(), body.done(), *_extra(trim, boxz)]
    az = deck + 0.14 + 1.25
    ray_z = wl + 1.2  # 0.6 x ride height 2.0 above the water: the hull floats at the waterline
    meta = _meta(
        seat=(0, hy - 0.2, deck + 1.07),
        anchor=[(-1.4, cy + 1.7, az), (1.4, cy + 1.7, az), (-1.4, cy - 1.7, az), (1.4, cy - 1.7, az)],
        wheels={},
        rays=[(-2.4, 6.0, ray_z), (2.4, 6.0, ray_z), (-2.6, -6.5, ray_z), (2.6, -6.5, ray_z)],
        capacity=4,
        size_class=4,
        extra={"boxInnerSize": [cw - 0.4, 2.5, cd - 0.4], "medium": "water"},
    )
    return objs, meta


def _rrect(a, b, r, step=0.6, n=10):
    """A rounded rectangle's outline (half sizes a, b, corner radius r), counter-clockwise, sampled about every
    `step` along the straights: [(x, y, outward nx, ny)]."""
    pts = []
    corners = [(a - r, b - r, 0), (-(a - r), b - r, 90), (-(a - r), -(b - r), 180), (a - r, -(b - r), 270)]
    for k, (cx, cy, a0) in enumerate(corners):
        for i in range(n + 1):
            t = math.radians(a0 + 90 * i / n)
            pts.append((cx + math.cos(t) * r, cy + math.sin(t) * r, math.cos(t), math.sin(t)))
        nx_, ny_, _ = corners[(k + 1) % 4]
        x0, y0 = pts[-1][0], pts[-1][1]
        t1 = math.radians(a0 + 90)
        x1, y1 = nx_ + math.cos(t1) * r, ny_ + math.sin(t1) * r
        seg = max(1, round(math.hypot(x1 - x0, y1 - y0) / step))
        for i in range(1, seg):
            f = i / seg
            pts.append((x0 + (x1 - x0) * f, y0 + (y1 - y0) * f, math.cos(t1), math.sin(t1)))
    return pts


def _ring_sweep(m: Mesh, outline, profile, z0, colour, wobble=None):
    """A closed loop (a hovercraft skirt): the (s out, z up) profile swept round an outline from _rrect.
    wobble(k) adds to s on the outermost points for scalloped fingers."""
    rings = []
    for k, (x, y, nx, ny) in enumerate(outline):
        ring = []
        for s, z, outer in profile:
            s2 = s + (wobble(k) if wobble and outer else 0)
            ring.append((x + nx * s2, y + ny * s2, z0 + z))
        rings.append(ring)
    m.loft(rings + [rings[0]], colour, cap=False)


def hovercraft():
    """Tier 5's Hovercraft, land and water: built from photos of the Isle of Wight passenger hovercraft (the
    Solent's Griffon 12000TD), toy-chunky. A fat black bag skirt with scalloped fingers, a long white cabin with a
    rounded bus-like bow and a row of windows, a raised wheelhouse up front with a radar mast, a lift-fan intake,
    and two big white ducted props side by side at the back with rudder vanes. Our own livery (factory paint and
    the courier badge). The courier box rides on the after deck. Each prop is its own part ("FanLeft",
    "FanRight") so the game can spin them. Rays stand on land and water."""
    from style.heroes import _loft

    colour = FACTORY["Hovercraft"]
    paint, body, skirt = Mesh("Paint"), Mesh("Body"), Mesh("Skirt")
    trim, boxz = _zones(body)
    g = GROUND
    L, W = 20.0, 9.0
    A, B, R = W / 2 - 1.0, L / 2 - 1.0, 2.6  # the skirt's core outline (its bag bulges about 1.1 past it)
    outline = _rrect(A, B, R)
    bag = [(0.85, 0.6, 0), (1.0, 0.85, 0), (1.1, 1.2, 0), (1.08, 1.55, 0), (0.95, 1.85, 0), (0.7, 2.05, 0),
           (0.35, 2.12, 0), (0.0, 2.12, 0), (-0.7, 2.05, 0), (-0.7, 0.6, 0)]
    _ring_sweep(skirt, outline, bag, g, "rubber")
    fingers = [(0.72, 0.0, 1), (0.92, 0.05, 1), (0.88, 0.7, 0), (-0.5, 0.7, 0), (-0.5, 0.0, 0)]
    _ring_sweep(skirt, outline, fingers, g, "charcoal", wobble=lambda k: 0.1 if k % 2 else -0.06)
    # deck: a white rounded plate on top of the bag
    rim = _rrect(A + 0.35, B + 0.35, R + 0.35)
    paint.loft([[(x, y, g + 1.85) for x, y, _, _ in rim], [(x, y, g + 2.25) for x, y, _, _ in rim]], "white")
    deck = g + 2.25
    # cabin: one long boxy-rounded shell (superellipse n=4), a bus-like bow; its bottom is buried in the deck.
    # Forward it is closed (the wheelhouse sits on it); aft it is an open-topped hold round the courier box.
    N, HW, top = 4.0, 3.6, deck + 3.1
    cz0 = deck - 1.0
    fwd = [(0.5, HW, cz0, top), (5.6, HW, cz0, top), (6.9, 3.45, cz0, deck + 2.75), (7.9, 3.0, cz0, deck + 2.0),
           (8.6, 2.2, cz0, deck + 1.1), (8.95, 1.1, cz0, deck + 0.35)]
    _loft(paint, fwd, "white", n=N)  # the hull is the body paint (white from the factory)
    _loft(trim, fwd, colour, n=N, out=1.01, ymin=5.6)  # the bow: trim
    hold = [(-7.5, HW, cz0, top), (0.5, HW, cz0, top)]
    for a0, a1 in ((-40, 47), (133, 220)):  # hold walls up to where the box's rim sits on them
        _loft(paint, hold, "white", n=N, a0=a0, a1=a1)
    _loft(paint, [(-7.75, HW, cz0, top), (-7.5, HW, cz0, top)], "white", n=N)  # the hold's back wall
    for a0, a1 in ((-9, -2), (182, 189)):  # a paint stripe low along each side, running into the bow
        _loft(trim, [(-7.75, HW, cz0, top), (5.6, HW, cz0, top)], colour, n=N, a0=a0, a1=a1, out=1.008)
    hh = (top - cz0) / 2
    side_x = lambda z: HW * (1 - abs((z - (cz0 + hh)) / hh) ** N) ** (1 / N)
    wz = deck + 1.55
    for sx in (-1, 1):  # cabin windows, then the courier badge on the bow
        for k in range(5):
            body.box((0.14, 0.62, 0.9), (sx * side_x(wz), 1.3 + k * 0.82, wz), "tint", bevel=0.1)
        _badge(body, (sx * (side_x(deck + 1.2) + 0.02 - 0.15 * (6.6 - 5.6)), 6.6, deck + 1.2), "+x" if sx > 0 else "-x", r=0.6)
    for sx in (-1, 1):  # headlights low in the nose
        body.cyl(0.2, 0.3, (sx * 0.9, 8.8, deck + 0.2), "headlight", rot=(90, 0, 0), segments=14, bevel=0.03)
    # wheelhouse: raised up front, a wrap-round windscreen, side windows, radar mast
    roof = top
    # half-width 2.4: a seated avatar's shoulders and arms span 4.0 (at 1.6 they came out through its walls, seen in play)
    wh = [(3.0, 2.4, roof - 0.4, roof + 1.85), (4.8, 2.45, roof - 0.4, roof + 1.9), (5.8, 2.3, roof - 0.5, roof + 1.55),
          (6.5, 1.8, roof - 0.7, roof + 0.75)]
    _loft(body, wh, "white")
    _loft(body, wh, "tint", a0=-15, a1=195, out=1.012, ymin=4.6)
    for sx in (-1, 1):
        body.box((0.12, 1.0, 0.75), (sx * 2.39, 3.9, roof + 1.15), "tint", bevel=0.1)
    body.tube((0, 3.8, roof + 1.8), (0, 3.8, roof + 3.0), 0.09, "white")
    body.box((1.8, 0.25, 0.2), (0, 3.8, roof + 2.6), "white", bevel=0.06)
    body.box((1.2, 0.35, 0.22), (0, 3.8, roof + 3.1), "charcoal", bevel=0.08)  # radar
    for sx in (-1, 1):
        body.tube((sx * 0.85, 3.8, roof + 2.6), (sx * 0.85, 3.8, roof + 3.7), 0.04, "white")  # aerials
    body.sphere(0.2, (0, 3.3, roof + 1.95), "neonorange", segments=12, rings=8)  # beacon
    # lift-fan intake: a little white duct on the roof behind the wheelhouse
    body.lathe([(0.55, -0.3), (0.75, -0.3), (0.8, 0), (0.75, 0.3), (0.55, 0.3), (0.55, -0.3)], (-2.1, 1.7, roof + 0.55), "white", rot=(90, 0, 0), segments=24)
    body.cyl(0.56, 0.1, (-2.1, 1.65, roof + 0.55), "black", rot=(90, 0, 0), segments=20, bevel=0.02)
    # the courier box in the hold: its rim sits on the hold walls
    rear = Mesh("Rear")
    by, bd, bw, bh = -3.5, 7.6, 6.0, 2.9
    _courier_box(rear, (0, by, deck + bh / 2), (bw, bd, bh), colour="yellow", walls=boxz)
    # twin ducted props at the back: white ducts on feet, guard spokes, rudder vanes behind
    fr, fy = 2.2, -8.6
    fz = deck + 0.3 + fr
    fans = []
    for sx, name in ((-1, "FanLeft"), (1, "FanRight")):
        fx = sx * 2.3
        rear.lathe([(fr, -0.7), (fr + 0.35, -0.7), (fr + 0.45, 0), (fr + 0.35, 0.7), (fr, 0.7), (fr, -0.7)], (fx, fy, fz), "white", rot=(90, 0, 0), segments=40)
        rear.box((0.6, 1.2, 0.6), (fx, fy, deck + 0.25), "white", bevel=0.12)  # foot under the duct
        for k in range(4):  # guard spokes over the duct mouth
            t = k * math.pi / 4
            rear.tube((fx + math.cos(t) * fr, fy + 0.6, fz + math.sin(t) * fr), (fx - math.cos(t) * fr, fy + 0.6, fz - math.sin(t) * fr), 0.04, "steel")
        for dx in (-0.9, 0, 0.9):  # rudder vanes
            rear.box((0.12, 0.8, fr * 1.7), (fx + dx, fy - 1.05, fz), "white", bevel=0.05)
        rear.tube((fx - 1.1, fy - 1.05, fz + fr * 0.88), (fx + 1.1, fy - 1.05, fz + fr * 0.88), 0.06, "charcoal")
        fan = Mesh(name)
        fan.cyl(0.4, 0.5, (0, 0, 0), "charcoal", rot=(90, 0, 0), segments=16, bevel=0.08)
        for k in range(5):  # blades round the fan's axis (Y), each turned and moved out along its spoke
            t = math.radians(k * 72)
            d = (fr - 0.25) / 2 + 0.2
            fan.box((0.55, 0.08, fr - 0.25), (math.sin(t) * d, 0, math.cos(t) * d), "lightgrey", rot=(0, k * 72, 0), bevel=0.03)
        fans.append((fan, (fx, fy, fz)))
    for sx in (-1, 1):
        rear.box((0.7, 0.1, 0.16), (sx * 1.0, -B - 0.36, deck - 0.18), "taillight", bevel=0.04)
    objs = [paint.done(), body.done(), *_extra(trim, boxz), skirt.done(), rear.done()] + [f.done(at) for f, at in fans]
    az = deck + 0.18 + 1.25
    ray_z = g + 1.2  # ride height 2.0: the fingers rest on the ground or the water
    meta = _meta(
        # in the wheelhouse: a big avatar's head (4.55 up) clears its roof; 0.6 lower than first built, where the
        # shoulders skimmed the cabin roof beside the wheelhouse and showed through it (seen in play)
        seat=(0, 4.4, roof + 1.9 - 0.35 - 4.55 - 0.6),
        anchor=[(-1.4, by + 1.7, az), (1.4, by + 1.7, az), (-1.4, by - 1.7, az), (1.4, by - 1.7, az)],
        wheels={},
        rays=[(-3.2, 7.5, ray_z), (3.2, 7.5, ray_z), (-3.2, -7.5, ray_z), (3.2, -7.5, ray_z)],
        capacity=4,
        size_class=4,
        extra={"boxInnerSize": [bw - 0.4, 2.5, bd - 0.4], "medium": "both", "fans": [_rb(at) for _, at in fans]},
    )
    return objs, meta


def _rb(v):
    """Blender (x, y, z) to Roblox vehicle space (x, z, -y), rounded."""
    return [round(v[0], 3), round(v[2], 3), round(-v[1], 3)]


def _ellipse_ring(y, cx, cz, rx, rz, n=16):
    return [(cx + math.cos(a) * rx, y, cz + math.sin(a) * rz) for a in (k * math.tau / n for k in range(n))]


def cargoheli():
    """Tier 6's Cargo Helicopter: the owner-approved Style Bible v3 (style/heroes.py helicopter, built from a real
    AS350 photo), scaled 1.25 and stood on its skids. Main and tail rotors are their own parts ("Rotor",
    "TailRotor") so the game can spin them; the courier crate is its own part ("Sling") so it can hang on a rope and
    swing. At rest the crate sits on the ground behind the skids, under the tail boom."""
    from mathutils import Matrix
    from style.heroes import helicopter

    g = GROUND
    S, DZ = 1.25, 2.175  # the hero's skid bottom (z -3.18) lands on GROUND
    hero = lambda v: (v[0] * S, v[1] * S, v[2] * S + DZ)
    objs = helicopter(game=True)  # Paint, Body, Rotor, TailRotor
    for o in objs:
        o.data.transform(Matrix.Translation((0, 0, DZ)) @ Matrix.Scale(S, 4))
    rotor_at, tail_at = hero((0, -0.8, 4.3)), hero((-0.6, -13.1, 1.65))
    for o, at in ((objs[2], rotor_at), (objs[3], tail_at)):  # origin on the spin axis
        o.data.transform(Matrix.Translation((-at[0], -at[1], -at[2])))
        o.location = at
    hook = hero((0, -0.6, -2.325))  # under the winch box
    # the slung crate (its own part): behind the skids, under the boom, straps up to a lifting ring
    sling = Mesh("Sling")
    cw, cd, ch = 6.0, 7.6, 2.6
    cy = hero((0, -2.8, 0))[1] - 0.6 - cd / 2  # just clear of the skids' back ends
    crate = (0, cy, g + ch / 2)
    _courier_box(sling, crate, (cw, cd, ch), colour="yellow")
    ring = (0, cy, g + ch + 0.95)
    for sx in (-1, 1):
        for sy in (-1, 1):
            sling.tube((sx * (cw / 2 - 0.2), cy + sy * (cd / 2 - 0.2), g + ch), (0, cy, g + ch + 0.9), 0.05, "neonorange")
    sling.cyl(0.22, 0.12, ring, "chrome", segments=12, bevel=0.03)
    objs.append(sling.done())
    az = g + 0.18 + 1.25
    ray_z = g + 1.2  # on its skids: ride height 2.0
    skid_x = 2.1 * S
    meta = _meta(
        seat=hero((0, 2.4, -1.45)),  # the pilot's seat behind the windscreen; head clear of the roof (checked)
        anchor=[(-1.4, cy + 1.7, az), (1.4, cy + 1.7, az), (-1.4, cy - 1.7, az), (1.4, cy - 1.7, az)],
        wheels={},
        rays=[(-skid_x, 3.0, ray_z), (skid_x, 3.0, ray_z), (-skid_x, -2.8, ray_z), (skid_x, -2.8, ray_z)],
        capacity=4,
        size_class=4,
        extra={
            "boxInnerSize": [cw - 0.4, 2.2, cd - 0.4],
            "medium": "air",
            "sling": {"hook": _rb(hook), "crate": _rb(crate), "ring": _rb(ring), "crateSize": [cw, ch, cd], "rope": 7.0},
            "rotor": _rb(rotor_at),
            "tailRotor": _rb(tail_at),
        },
    )
    return objs, meta


def cargoplane():
    """Tier 6's Cargo Plane: a chunky high-wing twin-prop freighter. A fat round fuselage (roomy enough for a big
    avatar at the controls), a cockpit window band, an upswept tail, props on the engine nacelles as their own
    parts ("PropLeft", "PropRight") so the game can spin them, and a nose wheel plus two mains in sponsons."""
    colour = FACTORY["CargoPlane"]
    paint, body = Mesh("Paint"), Mesh("Body")
    trim, boxz = _zones(body)
    g = GROUND
    # fuselage: (y, rx, rz, centre z)
    stations = [
        (9.6, 0.5, 0.5, 4.2),
        (8.9, 1.7, 1.8, 4.3),
        (7.8, 2.6, 2.8, 4.4),
        (6.4, 3.0, 3.2, 4.4),
        (-2.6, 3.0, 3.2, 4.4),
        (-5.0, 2.5, 2.6, 5.0),
        (-7.4, 1.7, 1.8, 5.8),
        (-9.6, 0.9, 1.0, 6.4),
        (-11.2, 0.35, 0.45, 6.8),
    ]
    rings = [_ellipse_ring(y, 0, g + cz, rx, rz, n=24) for y, rx, rz, cz in stations]
    paint.loft(rings, colour)
    # cockpit window band and a stripe down the side, both just proud of the skin
    for sx in (-1, 1):
        body.box((0.12, 2.6, 0.9), (sx * 2.72, 6.4, g + 6.05), "tint", rot=(0, sx * 22, 0), bevel=0.12)
        body.box((0.1, 13.0, 0.35), (sx * 3.02, 0.2, g + 3.9), "white", bevel=0.04)
        body.box((0.1, 13.0, 0.18), (sx * 3.03, 0.2, g + 3.5), "neonorange", bevel=0.02)
        _badge(body, (sx * 3.03, -1.2, g + 5.0), "+x" if sx > 0 else "-x", 0.7, disc="red")
        for k in range(4):  # cabin portholes
            body.cyl(0.32, 0.1, (sx * 3.0, 3.6 - k * 1.6, g + 5.2), "tint", rot=(0, 90, 0), segments=14, bevel=0.03)
    body.box((3.4, 0.14, 1.0), (0, 8.15, g + 6.0), "tint", rot=(-55, 0, 0), bevel=0.15)  # windscreen
    # high wing on top, slightly tapered, with wingtip lights
    wz = g + 7.75
    paint.box((26.0, 3.4, 0.55), (0, 1.6, wz), colour, bevel=0.25, segments=3)
    body.box((26.2, 0.5, 0.2), (0, 0.0, wz + 0.05), "white", bevel=0.05)  # flap line
    body.sphere(0.25, (-13.1, 1.6, wz), "red")
    body.sphere(0.25, (13.1, 1.6, wz), "neongreen")
    # engine nacelles under the wing, props at the front
    props = []
    for sx, name in ((-1, "PropLeft"), (1, "PropRight")):
        x = sx * 6.2
        body.lathe([(0, 2.2), (0.8, 1.8), (1.0, 0.6), (1.0, -1.8), (0.7, -3.0), (0, -3.4)], (x, 2.6, wz - 0.9), "white", rot=(-90, 0, 0), segments=24)
        body.box((0.2, 2.0, 0.15), (x, 2.4, wz - 0.05), "charcoal", bevel=0.03)
        prop = Mesh(name)
        prop.cyl(0.45, 0.6, (0, 0, 0), "red", rot=(90, 0, 0), segments=16, bevel=0.12, r2=0.1)  # spinner
        for k in range(3):
            a = k * math.tau / 3
            prop.box((0.45, 0.1, 2.0), (math.sin(a) * 1.05, -0.2, math.cos(a) * 1.05), "charcoal", rot=(0, math.degrees(a), 0), bevel=0.04)
            prop.box((0.47, 0.12, 0.3), (math.sin(a) * 1.9, -0.2, math.cos(a) * 1.9), "yellow", rot=(0, math.degrees(a), 0), bevel=0.02)
        props.append(prop.done((x, 2.6 + 2.35, wz - 0.9)))
    # tail: fin and tailplane
    paint.box((0.35, 3.4, 4.2), (0, -9.4, g + 9.0), colour, rot=(-20, 0, 0), bevel=0.15)
    body.box((0.37, 2.6, 0.5), (0, -9.2, g + 9.4), "white", rot=(-20, 0, 0), bevel=0.05)
    body.box((0.37, 1.4, 1.4), (0, -9.7, g + 8.6), "red", rot=(-20, 0, 0), bevel=0.05)
    paint.box((9.0, 2.2, 0.3), (0, -9.9, g + 7.0), colour, bevel=0.12)
    # landing gear: sponsons over the mains, a nose leg
    wheels = {}
    for sx, name in ((-1, "RearLeft"), (1, "RearRight")):
        x = sx * 3.3
        paint.box((1.6, 4.2, 1.6), (x, -0.6, g + 2.0), colour, bevel=0.6, segments=3)
        wheels[name] = ((x, -0.6, g + 0.9), 0.9)
    body.tube((0, 7.0, g + 2.2), (0, 7.0, g + 0.7), 0.15, "chrome")
    wheels["FrontWheel"] = ((0, 7.0, g + 0.7), 0.7)
    objs = [paint.done(), body.done(), *_extra(trim, boxz)] + props
    for name, (c, r) in wheels.items():
        objs.append(_wheel(name, r, 0.6 if r < 0.8 else 0.8, c[1], c[0]))
    # cargo hold inside the cabin: floor at g + 1.6
    floor = g + 1.6
    az = floor + 1.25
    hy = -0.6
    ray_z = g + 1.2
    meta = _meta(
        seat=(0, 6.2, floor + 0.9),
        anchor=[(-1.4, hy + 1.7, az), (1.4, hy + 1.7, az), (-1.4, hy - 1.7, az), (1.4, hy - 1.7, az)],
        wheels=wheels,
        rays=[(-0.6, 7.0, ray_z), (0.6, 7.0, ray_z), (-3.3, -0.6, ray_z), (3.3, -0.6, ray_z)],
        capacity=4,
        size_class=4,
        extra={"boxInnerSize": [5.2, 2.5, 7.2], "medium": "air", "props": {"PropLeft": _rb((-6.2, 4.95, wz - 0.9)), "PropRight": _rb((6.2, 4.95, wz - 0.9))}},
    )
    return objs, meta


ASSETS = {
    "Vehicle_Moped": moped,
    "Vehicle_StuntBike": stuntbike,
    "Vehicle_Scooter": scooter,
    "Vehicle_EBike": ebike,
    "Vehicle_CargoBike": cargobike,
    "Vehicle_Van": van,
    "Vehicle_BoxVan": lambda: van(box=True),
    "Vehicle_PickupTruck": pickup,
    "Vehicle_DeliveryTruck": deliverytruck,
    "Vehicle_Semi": semi,
    "Vehicle_Snowmobile": snowmobile,
    "Vehicle_MonsterTruck": monstertruck,
    "Vehicle_RocketScooter": lambda: scooter(rocket=True),
    "Vehicle_CargoBoat": cargoboat,
    "Vehicle_Hovercraft": hovercraft,
    "Vehicle_CargoHeli": cargoheli,
    "Vehicle_CargoPlane": cargoplane,
}
