"""Wobble Works, the tuning garage's private showroom (src/client/Garage.luau builds it off-map on each client).

Blender (x, y, z) is Roblox (x, z, -y): the roller door is at +Y (Roblox -Z), the back wall at -Y. The numbers
match Garage.luau's stand-in room, which stays as the invisible colliders and movers this art is welded to:
  room 74 x 74 x 26 inside, door opening 26 wide x 18 high at y = 35, turntable centre (0, -6), beanbag (-27, -26),
  pegboard on the +X wall, the code's sign (34 x 6) on the back wall at height 19, light strips at x = -20, 0, 20.
Garage.luau places each model by its bounding box, so keep these extents:
  Garage_Room      x -37.5..37.5, y -37.5..35.5, z -1..27 (centre (0, -1, 13))
  Garage_Door      26 x 0.6 x 18, centred on the stand-in door
  Garage_Turntable 27 across, 0.8 tall, centred on the stand-in disc
  Garage_Beanbag   sits on the floor, centred on the stand-in ball's x and y
"""

import math

from lib import Mesh

W, BACK, FRONT, H = 37.5, -37.5, 35.5, 27  # outer extents (walls are 1 thick)
DOOR_W, DOOR_H, DOOR_Y = 26, 18, 35
TABLE = (0, -6)


def _floor(m: Mesh):
    m.box((2 * W, FRONT - BACK, 1), (0, (FRONT + BACK) / 2, -0.5), "grey", bevel=0)
    tx, ty = TABLE
    # the hazard ring the turntable sits in: yellow, with black dashes laid on it
    m.cyl(15, 0.12, (tx, ty, 0.06), "yellow", segments=48, bevel=0)
    for k in range(20):
        a = k * math.tau / 20
        m.box((1.4, 0.9, 0.04), (tx + 14.3 * math.cos(a), ty + 14.3 * math.sin(a), 0.14), "black", rot=(0, 0, math.degrees(a)), bevel=0)
    # lane lines from the door to the table, and hazard blocks across the doorway
    for sx in (-1, 1):
        m.box((0.6, 23.0, 0.04), (sx * 9, 20.6, 0.02), "white", bevel=0)  # stops short of the doorway blocks
    for k in range(13):
        m.box((2, 1.6, 0.04), (-12 + k * 2, 33.2, 0.02), "yellow" if k % 2 == 0 else "black", bevel=0)
    # oil stains and a drain: workshop grime, off the lines
    for x, y, r in ((-4.5, 19, 1.6), (5, 13, 1.1), (21, -24, 2.2), (-17, 6, 1.3)):
        m.cyl(r, 0.03, (x, y, 0.015), "charcoal", segments=14, bevel=0)
    m.box((2.4, 2.4, 0.05), (16, 12, 0.025), "steel", bevel=0)
    for k in range(5):
        m.box((0.18, 2.2, 0.03), (15.2 + k * 0.4, 12, 0.065), "charcoal", bevel=0)


def _walls(m: Mesh):
    t = 1
    m.box((2 * W, t, H), (0, BACK + t / 2, H / 2 - 0.5), "lightgrey", bevel=0)  # back
    for sx in (-1, 1):
        m.box((t, FRONT - BACK - 2 * t, H), (sx * (W - t / 2), (FRONT + BACK) / 2, H / 2 - 0.5), "lightgrey", bevel=0)
        # front wall either side of the door, and the hazard posts
        pw = W - DOOR_W / 2
        m.box((pw, t, H), (sx * (DOOR_W / 2 + pw / 2), FRONT - t / 2, H / 2 - 0.5), "lightgrey", bevel=0)
        for k in range(12):
            m.box((1.4, 1.4, 1.5), (sx * 13.6, DOOR_Y - 0.9, 0.75 + k * 1.5), "yellow" if k % 2 == 0 else "black", bevel=0.04)
        m.box((0.5, 0.8, DOOR_H + 1), (sx * 13.0, DOOR_Y - 0.9, (DOOR_H + 1) / 2), "steel", bevel=0.05)  # door guide
    m.box((DOOR_W, t, H - 0.5 - DOOR_H), (0, FRONT - t / 2, DOOR_H + (H - 0.5 - DOOR_H) / 2), "lightgrey", bevel=0)  # lintel
    m.box((DOOR_W + 2, 1.6, 2.2), (0, DOOR_Y - 1.2, DOOR_H + 1.6), "charcoal", bevel=0.2)  # roller drum housing
    m.box((2 * W, FRONT - BACK, 1), (0, (FRONT + BACK) / 2, H - 0.5), "charcoal", bevel=0)  # ceiling
    # wainscot: navy to 5 studs with an orange stripe above, a hair proud of the wall's inner face
    inner = W - t
    for z0, z1, c in ((0, 5, "navy"), (5, 5.8, "orange")):
        zc, hh = (z0 + z1) / 2, z1 - z0
        m.box((2 * inner, 0.2, hh), (0, BACK + t + 0.1, zc), c, bevel=0)
        for sx in (-1, 1):
            m.box((0.2, FRONT - BACK - 2 * t - 0.4, hh), (sx * (inner - 0.1), (FRONT + BACK) / 2, zc), c, bevel=0)
            m.box((inner - 0.2 - 14.4, 0.2, hh), (sx * (14.4 + (inner - 0.2 - 14.4) / 2), FRONT - t - 0.1, zc), c, bevel=0)  # post to side wainscot
    # roof beams, between the light strips (x = -20, 0, 20)
    for x in (-30, -10, 10, 30):
        m.box((1.2, FRONT - BACK - 2 * t, 1.6), (x, (FRONT + BACK) / 2, H - 1 - 0.8), "steel", bevel=0.1)
    # the spray arm's ceiling rail over the turntable
    m.box((30, 1.2, 0.8), (TABLE[0], TABLE[1], H - 1.4), "charcoal", bevel=0.1)
    # sign board behind the code's sign, with bulbs round it
    m.box((40, 0.2, 10), (0, BACK + t + 0.2, 19), "navy", bevel=0)
    for k in range(21):
        for z in (14.5, 23.5):
            m.sphere(0.35, (-19 + k * 1.9, BACK + t + 0.45, z), "headlight", segments=8, rings=5)
    for k in range(5):
        for sx in (-1, 1):
            m.sphere(0.35, (sx * 19.4, BACK + t + 0.45, 15.8 + k * 1.6), "headlight", segments=8, rings=5)


def _pegboard(m: Mesh):
    x = W - 1  # the +X wall's inner face
    y0, y1, z0, z1 = -21, 9, 5.8, 14.5
    m.box((0.3, y1 - y0, z1 - z0), (x - 0.15, (y0 + y1) / 2, (z0 + z1) / 2), "orange", bevel=0.05)
    for i in range(1, int(y1 - y0) // 2):
        for j in range(1, int((z1 - z0) / 1.6)):
            m.box((0.04, 0.22, 0.22), (x - 0.32, y0 + i * 2, z0 + j * 1.6), "darkbrown", bevel=0)
    f = x - 0.45  # tool faces stand just off the board

    def outline(y, z, w, h):  # the painted silhouette every workshop draws round its tools
        m.box((0.04, w + 0.4, h + 0.4), (x - 0.38, y, z), "white", bevel=0)

    # wrenches, big to small
    for k, s in enumerate((1.0, 0.85, 0.7, 0.55)):
        y, z = -19 + k * 1.6, 10
        outline(y, z, 0.5 * s + 0.6, 5 * s)
        m.box((0.2, 0.5 * s, 4 * s), (f, y, z), "chrome", bevel=0.05)
        for d in (-1, 1):
            m.cyl(0.55 * s, 0.2, (f, y, z + d * 2.2 * s), "chrome", rot=(0, 90, 0), segments=12, bevel=0.03)
    # a hammer and a mallet
    outline(-11.5, 10, 2.2, 5)
    m.box((0.25, 0.4, 4.2), (f, -11.5, 9.6), "wood", bevel=0.08)
    m.box((0.5, 2.2, 0.9), (f, -11.5, 12), "steel", bevel=0.1)
    outline(-8.2, 10, 2.4, 5)
    m.box((0.25, 0.4, 3.8), (f, -8.2, 9.4), "wood", bevel=0.08)
    m.cyl(0.8, 2.4, (f, -8.2, 11.8), "rubber", rot=(90, 0, 0), segments=14, bevel=0.1)
    # screwdrivers
    for k, c in enumerate(("red", "yellow", "blue", "green", "red")):
        y = -4.8 + k * 1.1
        m.cyl(0.28, 1.6, (f, y, 11.6), c, segments=8, bevel=0.06)
        m.cyl(0.08, 2.4, (f, y, 9.6), "steel", segments=6, bevel=0)
    # a saw, a tape measure, a spray gun (it's a paint shop) and a coil of hose
    outline(5, 10.5, 5.5, 2.4)
    m.box((0.2, 4.6, 1.6), (f, 5.6, 10.5), "steel", bevel=0.02)
    m.box((0.35, 1.4, 2.2), (f, 2.9, 10.6), "red", bevel=0.2)
    m.cyl(0.8, 0.6, (f, 7.5, 7.6), "yellow", rot=(0, 90, 0), segments=14, bevel=0.1)
    m.box((0.4, 0.8, 1.8), (f, 1.0, 7.4), "teal", bevel=0.15)  # spray gun body
    m.cyl(0.12, 1.2, (f, 1.0, 8.6), "chrome", segments=6, bevel=0)
    m.cyl(0.5, 0.9, (f, 1.0, 6.4), "white", segments=10, bevel=0.1)  # its paint pot
    m.cyl(1.5, 0.6, (f - 0.1, -2.2, 7.4), "green", rot=(0, 90, 0), segments=16, bevel=0.2)  # a coiled air hose
    m.cyl(0.8, 0.7, (f - 0.1, -2.2, 7.4), "charcoal", rot=(0, 90, 0), segments=12, bevel=0)
    # the bench under it
    m.box((3.4, 26, 0.5), (x - 1.8, -6, 4.0), "wood", bevel=0.08)
    m.box((3.2, 25.4, 0.3), (x - 1.8, -6, 1.2), "steel", bevel=0.05)  # lower shelf
    for y in (-18.5, -6, 6.5):
        for dx in (-1.4, 1.4):
            m.box((0.3, 0.3, 3.75), (x - 1.8 + dx, y, 1.88), "charcoal", bevel=0.03)
    m.box((1.0, 1.4, 1.0), (x - 2.6, -15, 4.75), "blue", bevel=0.12)  # vice
    m.box((0.3, 2.2, 0.3), (x - 3.0, -15, 5.0), "chrome", bevel=0.05)
    for y, c in ((-9, "red"), (-7.6, "yellow"), (-1, "teal")):  # paint tins left out
        m.cyl(0.55, 1.0, (x - 1.6, y, 4.75), c, segments=12, bevel=0.05)
    m.box((1.6, 2.6, 1.0), (x - 1.6, 3, 4.75), "red", bevel=0.1)  # a toolbox
    m.box((0.2, 1.8, 0.2), (x - 1.6, 3, 5.45), "charcoal", bevel=0.05)


def _shelf(m: Mesh):
    """Paint racks on the -X wall: it's a paint shop."""
    x = -(W - 1)
    y0, y1 = 2, 26
    for z in (0.6, 4.0, 7.4, 10.8):
        m.box((2.4, y1 - y0, 0.25), (x + 1.3, (y0 + y1) / 2, z), "steel", bevel=0.03)
    for y in (y0 + 0.2, (y0 + y1) / 2, y1 - 0.2):
        for dx in (0.25, 2.35):
            m.box((0.2, 0.2, 12), (x + dx, y, 6), "charcoal", bevel=0)
    colours = ("red", "orange", "yellow", "lime", "green", "teal", "skyblue", "blue", "purple", "magenta", "pink", "white", "black", "coral")
    k = 0
    for z in (0.73, 4.13, 7.53):
        for y in range(y0 + 1, y1 - 1, 2):
            c = colours[k % len(colours)]
            k += 3
            m.cyl(0.65, 1.5, (x + 1.0, y + 0.3, z + 0.75), c, segments=12, bevel=0.06, bseg=1)
            m.cyl(0.67, 0.12, (x + 1.0, y + 0.3, z + 1.53), "steel", segments=12, bevel=0)  # lid
            if k % 2:
                m.cyl(0.65, 1.5, (x + 2.1, y + 0.9, z + 0.75), colours[(k + 5) % len(colours)], segments=12, bevel=0.06, bseg=1)
    # spray cans on the top shelf
    for y in range(y0 + 1, y1 - 1):
        m.cyl(0.3, 1.5, (x + 1.3, y + 0.5, 11.68), colours[(y * 5) % len(colours)], segments=8, bevel=0.05, bseg=1)
        m.cyl(0.18, 0.3, (x + 1.3, y + 0.5, 12.58), "white", segments=8, bevel=0)


def _dressing(m: Mesh):
    # tyre stack and a leaning one, front-left corner
    for k in range(5):
        m.tire(2.2, 1.4, (-31, 30, 0.72 + k * 1.42), "rubber", hub="charcoal", rot=(0, 0, 0), segments=20)
    m.tire(2.2, 1.4, (-26.6, 31, 2.2), "rubber", hub="charcoal", rot=(70, 0, 20), segments=20)
    # rolling tool chest, front-right
    cx, cy = 31, 27
    m.box((3.6, 6, 5.2), (cx, cy, 3.1), "red", bevel=0.15)
    for k in range(5):
        z = 1.3 + k * 0.95
        m.box((0.04, 5.6, 0.06), (cx - 1.82, cy, z + 0.45), "charcoal", bevel=0)
        m.box((0.2, 2.4, 0.18), (cx - 1.9, cy, z), "chrome", bevel=0.05)
    for dy in (-2.4, 2.4):
        for dx in (-1.2, 1.2):
            m.cyl(0.35, 0.3, (cx + dx, cy + dy, 0.35), "rubber", rot=(0, 90, 0), segments=10, bevel=0.05)
    # fire extinguisher by the door
    m.cyl(0.55, 2.4, (-16, 33.6, 1.6), "red", segments=12, bevel=0.15)
    m.box((0.5, 0.8, 0.5), (-16, 33.6, 3.0), "black", bevel=0.1)
    m.box((1.4, 0.15, 1.0), (-16, 34.4, 6.8), "white", bevel=0.03)  # its sign
    # a two-post lift in the back-right corner (empty: you're the only customer)
    for x in (18, 32):
        m.box((1.4, 1.4, 16), (x, -30, 8), "yellow", bevel=0.1)
        m.box((2.4, 2.4, 0.4), (x, -30, 0.2), "charcoal", bevel=0.1)
        for d in (-1, 1):
            m.box((0.5, 6, 0.4), (x + d * 0.4 * (1 if x < 25 else -1), -30 + 3.4, 3.2 + (d + 1) * 0.6), "steel", bevel=0.05)
    m.box((15.4, 1.0, 1.0), (25, -30, 16.5), "yellow", bevel=0.1)
    # the beanbag corner: rug, crate table, noodles, floor lamp, a poster
    m.box((11, 9, 0.06), (-27, -27, 0.03), "teal", bevel=0)
    m.box((10, 8, 0.02), (-27, -27, 0.07), "navy", bevel=0)
    m.box((2.6, 2.6, 2.2), (-21, -31, 1.1), "cardboard", bevel=0.08)  # a delivery box as a side table
    m.box((2.7, 0.5, 0.06), (-21, -31, 2.23), "tape", bevel=0)
    m.cyl(0.6, 1.0, (-21, -31, 2.76), "white", r2=0.75, segments=12, bevel=0.03)  # noodle cup
    m.cyl(0.66, 0.3, (-21, -31, 2.66), "red", r2=0.72, segments=12, bevel=0)
    m.tube((-21.2, -31.1, 2.9), (-20.6, -30.6, 4.4), 0.05, "wood", segments=5)
    m.tube((-21.0, -31.2, 2.9), (-20.4, -30.9, 4.4), 0.05, "wood", segments=5)
    m.cyl(1.2, 0.2, (-33, -33, 0.1), "charcoal", segments=14, bevel=0.05)  # floor lamp
    m.cyl(0.12, 9, (-33, -33, 4.6), "steel", segments=6, bevel=0)
    m.cyl(1.8, 2.0, (-33, -33, 9.6), "yellow", r2=0.9, segments=14, bevel=0.03)
    m.box((0.15, 6, 8), (-(W - 1) + 0.08, -26, 11), "black", bevel=0.03)  # poster frame
    m.box((0.1, 5.4, 7.4), (-(W - 1) + 0.18, -26, 11), "purple", bevel=0)
    m.cyl(1.8, 0.1, (-(W - 1) + 0.25, -26, 12), "yellow", rot=(0, 90, 0), segments=16, bevel=0)  # a big coin
    m.box((0.1, 4, 1.2), (-(W - 1) + 0.25, -26, 8.4), "white", bevel=0)
    # the extractor hose dropping from the ceiling over the table's edge
    pts = [(10, 8, 25), (10.5, 8.5, 21), (11.5, 8, 17.5), (12, 7, 15.5)]
    for a, b in zip(pts, pts[1:]):
        m.tube(a, b, 0.6, "charcoal", segments=10)
    m.cyl(0.9, 1.0, (12, 7, 15.0), "orange", segments=12, bevel=0.1)


def room():
    floor, walls, peg, shelf, dress = Mesh("Floor"), Mesh("Walls"), Mesh("Pegboard"), Mesh("Shelf"), Mesh("Dressing")
    _floor(floor)
    _walls(walls)
    _pegboard(peg)
    _shelf(shelf)
    _dressing(dress)
    return [floor.done(), walls.done(), peg.done(), shelf.done(), dress.done()], {"kind": "garage"}


def door():
    """The roller door: ridged slats, a bottom bar with a hazard edge and a handle, the logo on both faces."""
    m = Mesh("Door")
    n = 18
    for k in range(n):
        m.box((DOOR_W, 0.6, 1.0), (0, 0, -DOOR_H / 2 + 0.5 + k), "orange", bevel=0.12)  # the bevels make the ridges
    m.box((DOOR_W - 0.2, 0.4, DOOR_H - 0.2), (0, 0, 0), "darkbrown", bevel=0)  # backing: no daylight between slats
    m.box((DOOR_W, 0.9, 0.8), (0, 0, -DOOR_H / 2 + 0.4), "steel", bevel=0.1)  # bottom bar
    for k in range(13):
        m.box((2, 0.94, 0.3), (-12 + k * 2, 0, -DOOR_H / 2 + 0.95), "yellow" if k % 2 == 0 else "black", bevel=0)
    for sy in (-1, 1):
        m.box((3, 0.3, 0.4), (0, sy * 0.55, -DOOR_H / 2 + 1.6), "chrome", bevel=0.1)  # handle
        m.cyl(4.2, 0.1, (0, sy * 0.36, 1.5), "navy", rot=(90, 0, 0), segments=32, bevel=0)  # logo disc
        m.cyl(3.6, 0.1, (0, sy * 0.42, 1.5), "yellow", rot=(90, 0, 0), segments=32, bevel=0)
        # a gear: the workshop's mark
        m.cyl(2.3, 0.1, (0, sy * 0.48, 1.5), "navy", rot=(90, 0, 0), segments=24, bevel=0)
        for k in range(10):
            a = k * 36
            c = (2.6 * math.cos(math.radians(a)), 2.6 * math.sin(math.radians(a)))
            m.box((0.9, 0.1, 0.9), (c[0], sy * 0.48, 1.5 + c[1]), "navy", rot=(0, -a, 0), bevel=0)
        m.cyl(0.9, 0.1, (0, sy * 0.54, 1.5), "yellow", rot=(90, 0, 0), segments=16, bevel=0)
    return [m.done()], {"kind": "garage"}


def turntable():
    """A steel disc with plate seams, a centre hub and a ring of lights round the rim."""
    m = Mesh("Turntable")
    r, h = 13.5, 0.8
    m.cyl(r, h, (0, 0, 0), "charcoal", segments=48, bevel=0.15)  # dark, so the vehicle stands out on it
    for k in range(8):
        a = k * 180 / 8
        m.box((2 * r - 1.6, 0.18, 0.04), (0, 0, h / 2 + 0.02), "steel", rot=(0, 0, a), bevel=0)
    m.cyl(1.8, 0.1, (0, 0, h / 2 + 0.06), "yellow", segments=20, bevel=0)
    m.cyl(1.0, 0.1, (0, 0, h / 2 + 0.12), "charcoal", segments=16, bevel=0)
    for k in range(24):
        a = k * math.tau / 24
        m.sphere(0.32, ((r - 0.7) * math.cos(a), (r - 0.7) * math.sin(a), h / 2), "neonorange", segments=8, rings=5)
    return [m.done()], {"kind": "garage"}


def beanbag():
    """A slumped purple beanbag with a dent where the rider lands."""
    m = Mesh("Beanbag")
    m.lathe([(0, 0), (3.2, 0.05), (4.4, 0.6), (4.7, 1.6), (4.3, 2.8), (3.3, 3.7), (2.0, 3.6), (1.0, 3.0), (0, 2.8)], (0, 0, 0), "purple", segments=24)
    m.box((0.12, 2.0, 1.0), (4.68, 0, 1.6), "yellow", bevel=0)  # a sewn-on label
    return [m.done()], {"kind": "garage"}


ASSETS = {
    "Garage_Room": room,
    "Garage_Door": door,
    "Garage_Turntable": turntable,
    "Garage_Beanbag": beanbag,
}
