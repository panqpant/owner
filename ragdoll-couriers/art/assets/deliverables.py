"""The 182 new deliverables (items/catalogue.py), modelled in batches. Same conventions as parcels.py:
one MeshPart each, centred on the origin, sized in studs, front facing +Y, palette colours (the
finishes and colourways are applied on top by items/render_icons.py and in game)."""

import math

from lib import Mesh


def _one(m: Mesh, tier: str):
    return [m.done()], {"tier": tier}


def _ring(m, r, z, colour, thickness=0.08, segments=28, tilt=(0, 0, 0)):
    """A closed ring (torus-ish) swept round a circle."""
    pts = [(math.cos(a) * r, math.sin(a) * r, z) for a in (k / segments * math.tau for k in range(segments + 1))]
    m.sweep(pts, thickness, colour, segments=8)


# ---------------------------------------------------------------------------- batch 1: legendary


def dragon_egg():
    m = Mesh("Parcel")
    m.lathe([(0, -0.95), (0.55, -0.85), (0.72, -0.4), (0.7, 0.2), (0.52, 0.7), (0.25, 1.0), (0, 1.08)], (0, 0, 0.05), "darkgreen", segments=28)
    for row in range(5):  # overlapping scales
        z = -0.6 + row * 0.33
        r = 0.72 - abs(z) * 0.28
        for k in range(10):
            a = k / 10 * math.tau + row * 0.31
            m.sphere(0.13, (math.cos(a) * (r + 0.01), math.sin(a) * (r + 0.01), z + 0.05), "teal", scale=(1, 0.3, 1.25), rot=(0, 0, math.degrees(a) + 90), segments=8, rings=5)
    m.sweep([(0.3, 0.62, -0.2), (0.15, 0.68, 0.1), (0.28, 0.62, 0.35), (0.1, 0.6, 0.62)], 0.05, "neonorange", segments=6)  # glowing crack
    m.sweep([(-0.45, 0.5, 0.0), (-0.3, 0.6, 0.25), (-0.42, 0.48, 0.5)], 0.05, "neonorange", segments=6)
    for k in range(14):  # twig nest
        a = k / 14 * math.tau
        m.tube((math.cos(a) * 0.95, math.sin(a) * 0.95, -0.85), (math.cos(a + 1.3) * 0.85, math.sin(a + 1.3) * 0.85, -0.7), 0.06, "brown", segments=6)
    return _one(m, "legendary")


def ufo():
    m = Mesh("Parcel")
    m.lathe([(0, -0.35), (0.9, -0.3), (1.55, -0.05), (1.6, 0.05), (1.1, 0.2), (0, 0.25)], (0, 0, 0), "chrome", segments=36)
    m.cyl(1.0, 0.12, (0, 0, -0.33), "steel", segments=32, bevel=0.04)  # underside band
    m.sphere(0.72, (0, 0, 0.3), "glass", scale=(1, 1, 0.75), segments=24, rings=12)
    m.sphere(0.24, (0, 0, 0.42), "lime", scale=(1, 1, 1.15))  # the pilot
    for sx in (-1, 1):
        m.sphere(0.07, (sx * 0.09, 0.2, 0.47), "black", scale=(1, 0.6, 1.4), segments=8, rings=5)
    for k in range(10):
        a = k / 10 * math.tau
        m.sphere(0.11, (math.cos(a) * 1.3, math.sin(a) * 1.3, 0.1), "neongreen", segments=8, rings=5)
    for k in range(3):
        a = k / 3 * math.tau
        m.tube((math.cos(a) * 0.6, math.sin(a) * 0.6, -0.3), (math.cos(a) * 0.85, math.sin(a) * 0.85, -0.7), 0.05, "steel", segments=6)
        m.cyl(0.12, 0.05, (math.cos(a) * 0.85, math.sin(a) * 0.85, -0.72), "steel", segments=12, bevel=0)
    return _one(m, "legendary")


def sarcophagus():
    """A pharaoh's coffin: lapis chest on a gold plinth, gold lid with a mask, striped nemes, bead collar,
    crook and flail, outspread wings and a column of hieroglyphs."""
    m = Mesh("Parcel")
    outline = [(-0.55, -2.2), (0.55, -2.2), (0.75, 1.2), (0.62, 2.2), (-0.62, 2.2), (-0.75, 1.2)]

    def grow(pts, f):
        return [(x * f, y * (1 + (f - 1) * 0.3)) for x, y in pts]

    m.prism(grow(outline, 1.03), -0.42, "gold", thickness=0.13)  # plinth
    m.prism(outline, 0.24, "blue", thickness=0.68)  # lapis chest
    m.prism(grow(outline, 1.03), 0.31, "gold", thickness=0.09)  # trim where the lid meets it
    m.prism(grow(outline, 0.98), 0.6, "gold", thickness=0.33)  # lid
    body = [(-0.42, -2.08), (0.42, -2.08), (0.6, 1.0), (0.48, 1.9), (-0.48, 1.9), (-0.6, 1.0)]
    m.prism(body, 0.76, "gold", thickness=0.2)  # the mummy shape raised on the lid

    # head: striped nemes behind and beside the gold mask
    m.sphere(0.6, (0, 1.7, 0.78), "blue", scale=(1.0, 0.82, 0.32))  # nemes cap, low so the mask stands proud
    for sx in (-1, 1):
        m.box((0.24, 0.62, 0.12), (sx * 0.47, 1.2, 0.84), "blue", rot=(0, 0, -sx * 6), bevel=0.03)  # lappets
        for k in range(4):
            m.box((0.255, 0.05, 0.03), (sx * 0.47 - sx * 0.01 * k, 0.98 + k * 0.14, 0.905), "gold", rot=(0, 0, -sx * 6), bevel=0)
    m.sweep([(math.cos(a) * 0.4, 1.62 + math.sin(a) * 0.32, 0.9 + 0.06 * math.sin(a)) for a in (math.radians(d) for d in range(10, 171, 10))], 0.045, "gold", segments=8)  # headband
    m.sphere(0.38, (0, 1.5, 0.98), "gold", scale=(0.9, 1.0, 0.62))  # the mask
    for sx in (-1, 1):
        m.sphere(0.07, (sx * 0.13, 1.6, 1.19), "white", scale=(1.6, 1, 0.5), segments=10, rings=6)  # eyes
        m.sphere(0.04, (sx * 0.13, 1.6, 1.215), "black", scale=(1, 1, 0.5), segments=8, rings=5)
        m.box((0.24, 0.035, 0.03), (sx * 0.15, 1.69, 1.19), "blue", rot=(0, 0, sx * 6), bevel=0)  # brows
        m.box((0.12, 0.03, 0.03), (sx * 0.24, 1.57, 1.17), "blue", rot=(0, 0, -sx * 10), bevel=0)  # kohl flicks
    m.box((0.06, 0.12, 0.06), (0, 1.47, 1.21), "gold", bevel=0.02)  # nose
    m.box((0.14, 0.03, 0.03), (0, 1.36, 1.19), "red", bevel=0)  # lips
    m.box((0.1, 0.26, 0.1), (0, 1.1, 1.0), "blue", bevel=0.03)  # beard
    m.sphere(0.07, (0, 2.0, 1.02), "gold", segments=10, rings=6)  # cobra on the brow
    m.sphere(0.04, (0, 2.04, 1.08), "red", segments=8, rings=5)

    # bead collar: three bands of an arc under the chin
    for k, (r0, r1, col) in enumerate(((0.36, 0.47, "red"), (0.48, 0.58, "blue"), (0.59, 0.68, "gold"))):
        arc = [math.radians(a) for a in range(200, 341, 10)]
        pts = [(math.cos(a) * r1, 1.42 + math.sin(a) * r1 * 0.75) for a in arc] + [(math.cos(a) * r0, 1.42 + math.sin(a) * r0 * 0.75) for a in reversed(arc)]
        m.prism(pts, 0.85 + k * 0.012, col, thickness=0.12)

    # crook and flail, crossed on the chest, held by two gold hands
    m.tube((-0.3, 0.42, 0.84), (0.2, 0.92, 0.86), 0.06, "blue", segments=10)  # crook
    m.sweep([(0.2, 0.92, 0.86), (0.25, 1.0, 0.87), (0.33, 1.0, 0.87), (0.35, 0.92, 0.87)], 0.06, "blue", segments=10)
    m.tube((0.3, 0.42, 0.84), (-0.2, 0.92, 0.86), 0.06, "gold", segments=10)  # flail
    for k in range(3):
        m.tube((-0.2, 0.92, 0.87), (-0.36 + k * 0.1, 0.72, 0.88), 0.035, "gold", segments=6)
    for sx in (-1, 1):
        m.sphere(0.12, (sx * 0.11, 0.68, 0.9), "gold", scale=(1.2, 0.9, 0.6), segments=12, rings=7)  # hands

    # outspread wings across the legs: red, blue, then gold feather tips
    for k, (col, droop) in enumerate((("red", 0.0), ("blue", 0.16), ("gold", 0.32))):
        for sx in (-1, 1):
            pts = [(0, 0.2 - droop), (sx * 0.6, 0.35 - droop), (sx * 0.6, 0.18 - droop), (0, -0.02 - droop)]
            if sx < 0:
                pts = pts[::-1]
            m.prism(pts, 0.8 + k * 0.006, col, thickness=0.06)

    # a column of hieroglyphs down the legs
    m.prism([(-0.14, -0.4), (0.14, -0.4), (0.14, -1.85), (-0.14, -1.85)], 0.8, "blue", thickness=0.06)
    for k in range(5):
        y = -0.6 - k * 0.27
        if k % 3 == 0:  # ankh
            m.sweep([(0, y + 0.02, 0.82), (-0.05, y + 0.08, 0.82), (0, y + 0.13, 0.82), (0.05, y + 0.08, 0.82), (0, y + 0.02, 0.82)], 0.018, "gold", segments=6)
            m.box((0.12, 0.025, 0.03), (0, y, 0.82), "gold", bevel=0)
            m.box((0.025, 0.1, 0.03), (0, y - 0.06, 0.82), "gold", bevel=0)
        elif k % 3 == 1:  # eye
            m.sphere(0.05, (0, y, 0.82), "gold", scale=(1.6, 0.8, 0.4), segments=8, rings=5)
            m.box((0.03, 0.08, 0.03), (0.03, y - 0.07, 0.82), "gold", rot=(0, 0, 20), bevel=0)
        else:  # bird
            m.sphere(0.05, (0, y, 0.82), "gold", scale=(0.8, 1.3, 0.4), segments=8, rings=5)
            m.sphere(0.03, (0, y + 0.08, 0.82), "gold", scale=(1, 1, 0.5), segments=8, rings=5)
    m.sphere(0.32, (0, -1.98, 0.8), "gold", scale=(1.05, 0.45, 0.4))  # feet

    # gold bands round the chest's sides
    for y in (-1.5, -0.5, 0.5):
        half = 0.55 + (0.75 - 0.55) * (y + 2.2) / 3.4 + 0.015
        m.box((half * 2, 0.08, 0.5), (0, y, -0.05), "gold", bevel=0)
    return _one(m, "legendary")


def meteorite():
    m = Mesh("Parcel")
    m.rock(0.9, (0, 0, 0), "charcoal", scale=(1.1, 0.95, 0.85), seed=77, lumpiness=0.28, subdivisions=3)
    for k, (x, y, z) in enumerate(((0.55, 0.6, 0.2), (-0.3, 0.75, -0.1), (0.2, 0.55, -0.45), (-0.7, 0.3, 0.3), (0.8, -0.2, -0.1))):
        m.sphere(0.12 + 0.03 * (k % 2), (x, y, z), "neonorange", scale=(1.4, 0.4, 0.8), segments=8, rings=5)  # glowing seams
    m.sphere(0.25, (0.1, -0.05, 0.72), "black", scale=(1, 1, 0.35))  # crater
    return _one(m, "legendary")


def crown():
    m = Mesh("Parcel")
    m.cyl(0.75, 0.42, (0, 0, -0.3), "gold", segments=32, bevel=0.06)
    m.sphere(0.62, (0, 0, -0.05), "purple", scale=(1, 1, 0.75))  # velvet cap
    for k in range(8):
        a = k / 8 * math.tau
        x, y = math.cos(a) * 0.72, math.sin(a) * 0.72
        m.cyl(0.13, 0.55, (x, y, 0.15), "gold", segments=4, r2=0.02, bevel=0)
        m.sphere(0.07, (x, y, 0.45), "white", segments=8, rings=5)  # pearl tips
        m.sphere(0.09, (math.cos(a + 0.39) * 0.76, math.sin(a + 0.39) * 0.76, -0.3), "red" if k % 2 else "blue", segments=8, rings=5)
    m.sphere(0.1, (0, 0, 0.55), "gold", segments=10, rings=6)
    m.box((0.08, 0.08, 0.36), (0, 0, 0.75), "gold", bevel=0.02)
    m.box((0.24, 0.08, 0.08), (0, 0, 0.8), "gold", bevel=0.02)
    return _one(m, "legendary")


def treasure_chest():
    m = Mesh("Parcel")
    m.box((2.0, 1.3, 0.9), (0, 0, -0.35), "wood", bevel=0.06)
    m.cyl(0.65, 1.94, (0, 0, 0.1), "wood", rot=(0, 90, 0), segments=20, bevel=0.04)  # domed lid (narrower: no shared face)
    m.box((2.02, 1.32, 0.05), (0, 0, 0.115), "darkbrown", bevel=0)  # seam
    for x in (-0.75, 0, 0.75):
        m.box((0.12, 1.34, 0.92), (x, 0, -0.35), "gold", bevel=0.02)
        m.cyl(0.67, 0.12, (x, 0, 0.1), "gold", rot=(0, 90, 0), segments=20, bevel=0.02)
    m.box((0.3, 0.1, 0.36), (0, 0.68, 0.05), "gold", bevel=0.04)  # lock
    m.cyl(0.05, 0.12, (0, 0.74, 0.0), "black", rot=(90, 0, 0), segments=8, bevel=0)
    for k in range(9):  # coins spilling from under the lid
        a = k * 0.7
        m.cyl(0.14, 0.04, (-0.7 + k * 0.17, 0.62 + (k % 3) * 0.05, -0.05 - (k % 2) * 0.12), "gold", rot=(60 + k * 9, 0, a * 20), segments=12, bevel=0)
    m.sphere(0.1, (0.45, 0.66, 0.02), "red", segments=8, rings=5)
    m.sphere(0.09, (-0.3, 0.7, -0.15), "neongreen", segments=8, rings=5)
    return _one(m, "legendary")


def magic_lamp():
    m = Mesh("Parcel")
    m.lathe([(0, -0.35), (0.3, -0.35), (0.55, -0.15), (0.6, 0.0), (0.45, 0.15), (0.25, 0.22), (0.2, 0.35), (0, 0.38)], (0, 0, 0), "gold", segments=28)
    m.cyl(0.28, 0.08, (0, 0, -0.38), "gold", segments=20, bevel=0.02)
    m.sweep([(0.5, 0, 0.0), (0.8, 0, 0.12), (1.0, 0, 0.28), (1.12, 0, 0.42)], 0.09, "gold", segments=10)  # spout
    m.sweep([(-0.5, 0, 0.08), (-0.82, 0, 0.18), (-0.85, 0, -0.08), (-0.55, 0, -0.18)], 0.05, "gold", segments=8)  # handle
    m.sphere(0.08, (0, 0, 0.44), "red", segments=10, rings=6)
    for k, (x, z, r) in enumerate(((1.15, 0.6, 0.12), (1.1, 0.85, 0.17), (0.95, 1.1, 0.22), (1.05, 1.35, 0.16))):  # smoke
        m.sphere(r, (x, 0, z), "purple", segments=10, rings=6)
    return _one(m, "legendary")


def time_machine():
    m = Mesh("Parcel")
    m.cyl(1.25, 0.2, (0, 0, -1.05), "wood", segments=32, bevel=0.05)  # platform
    m.box((0.9, 0.8, 0.18), (0, 0.1, -0.55), "red", bevel=0.08)  # seat
    m.box((0.9, 0.18, 0.9), (0, -0.35, -0.05), "red", bevel=0.08)  # back
    for sx in (-1, 1):
        m.tube((sx * 0.5, 0.45, -0.95), (sx * 0.5, 0.45, -0.45), 0.05, "gold", segments=8)
        m.tube((sx * 0.5, -0.4, -0.95), (sx * 0.5, -0.4, 0.4), 0.05, "gold", segments=8)
    # the big brass dial behind the seat, standing up
    dial = [(0, -0.75 + math.cos(a) * 0.95, 0.45 + math.sin(a) * 0.95) for a in (k / 32 * math.tau for k in range(33))]
    m.sweep(dial, 0.1, "gold", segments=8)
    m.cyl(0.85, 0.06, (0, -0.75, 0.45), "cream", rot=(90, 0, 0), segments=32, bevel=0)
    for k in range(12):
        a = k / 12 * math.tau
        m.box((0.06, 0.08, 0.16), (math.cos(a) * 0.72, -0.7, 0.45 + math.sin(a) * 0.72), "black", rot=(0, -math.degrees(a) + 90, 0), bevel=0)
    m.box((0.05, 0.1, 0.6), (0.15, -0.68, 0.6), "black", rot=(0, -30, 0), bevel=0)  # hand
    m.tube((0.6, 0.5, -0.5), (0.75, 0.75, 0.1), 0.04, "steel", segments=6)  # levers
    m.sphere(0.09, (0.75, 0.75, 0.12), "red", segments=8, rings=5)
    m.tube((-0.6, 0.5, -0.5), (-0.7, 0.8, 0.0), 0.04, "steel", segments=6)
    m.sphere(0.09, (-0.7, 0.8, 0.02), "neonblue", segments=8, rings=5)
    return _one(m, "legendary")


def trex_skull():
    m = Mesh("Parcel")
    bone = "cream"
    m.box((1.5, 1.4, 1.2), (0, -0.85, 0.25), bone, bevel=0.35)  # cranium
    for sx in (-1, 1):
        m.box((0.35, 0.7, 0.18), (sx * 0.5, -0.55, 0.88), bone, rot=(0, sx * 12, 0), bevel=0.08)  # brow ridges
    m.box((1.1, 2.0, 0.6), (0, 0.6, 0.15), bone, bevel=0.25)  # snout
    m.box((0.95, 2.1, 0.32), (0, 0.45, -0.45), bone, rot=(-6, 0, 0), bevel=0.12)  # jaw
    for sx in (-1, 1):
        m.sphere(0.3, (sx * 0.68, -0.6, 0.5), "black", scale=(0.5, 1, 1.2))  # eye socket
        m.sphere(0.12, (sx * 0.3, 1.5, 0.35), "black", scale=(0.8, 1, 0.8))  # nostril
        for k in range(7):
            y = 1.45 - k * 0.3
            m.cyl(0.07, 0.3, (sx * 0.45, y, -0.18), "white", rot=(180, 0, 0), segments=6, r2=0.01, bevel=0)  # upper teeth
            m.cyl(0.06, 0.25, (sx * 0.4, y - 0.12, -0.25), "white", segments=6, r2=0.01, bevel=0)  # lower teeth
    m.box((1.6, 2.6, 0.2), (0, 0, -0.85), "wood", bevel=0.06)  # display plinth
    return _one(m, "legendary")


def robot_butler():
    m = Mesh("Parcel")
    m.cyl(0.55, 0.3, (0, 0, -1.4), "charcoal", segments=24, bevel=0.06)  # wheel base
    m.box((1.1, 0.8, 1.2), (0, 0, -0.55), "chrome", bevel=0.15)  # body
    m.box((0.5, 0.05, 0.3), (0, 0.42, -0.45), "black", bevel=0.02)  # chest panel
    for k, c in enumerate(("red", "neongreen", "yellow")):
        m.sphere(0.05, (-0.12 + k * 0.12, 0.45, -0.45), c, segments=8, rings=5)
    m.box((0.18, 0.5, 0.05), (0, 0.41, -0.1), "black", bevel=0.01)  # bow tie
    m.box((0.85, 0.7, 0.6), (0, 0, 0.45), "chrome", bevel=0.15)  # head
    for sx in (-1, 1):
        m.sphere(0.11, (sx * 0.2, 0.36, 0.5), "neonblue", scale=(1, 0.5, 1), segments=10, rings=6)
        m.cyl(0.12, 0.12, (sx * 0.47, 0, 0.45), "steel", rot=(0, 90, 0), segments=12, bevel=0.02)  # ears
    m.box((0.36, 0.05, 0.06), (0, 0.36, 0.28), "black", bevel=0.01)
    m.tube((0, 0, 0.75), (0, 0, 1.05), 0.03, "steel", segments=6)
    m.sphere(0.07, (0, 0, 1.08), "red", segments=8, rings=5)
    m.tube((0.55, 0, -0.3), (0.9, 0.5, -0.15), 0.07, "steel", segments=8)  # arm out with the tray
    m.tube((-0.55, 0, -0.3), (-0.7, 0.2, -0.85), 0.07, "steel", segments=8)
    m.cyl(0.45, 0.04, (0.95, 0.6, -0.1), "chrome", segments=24, bevel=0)  # tray
    m.lathe([(0, 0), (0.1, 0), (0.13, 0.18), (0, 0.18)], (0.95, 0.6, -0.08), "white", segments=16)  # teacup
    return _one(m, "legendary")


def golden_goose():
    m = Mesh("Parcel")
    m.sphere(0.6, (0, 0, -0.2), "white", scale=(1, 1.5, 0.85))  # body
    m.sweep([(0, 0.7, 0.0), (0, 0.85, 0.35), (0, 0.8, 0.7), (0, 0.9, 0.9)], 0.15, "white", segments=10)  # neck
    m.sphere(0.2, (0, 0.95, 0.95), "white")
    m.cyl(0.08, 0.3, (0, 1.2, 0.92), "orange", rot=(-90, 0, 0), segments=8, r2=0.02, bevel=0)  # beak
    for sx in (-1, 1):
        m.sphere(0.04, (sx * 0.12, 1.08, 1.0), "black", segments=6, rings=4)
        m.sphere(0.35, (sx * 0.5, -0.05, -0.05), "lightgrey", scale=(0.35, 1.2, 0.6), rot=(0, sx * 20, 0))  # wings
        m.box((0.25, 0.3, 0.05), (sx * 0.25, 0.2, -0.85), "orange", bevel=0.02)  # feet
        m.tube((sx * 0.25, 0.1, -0.55), (sx * 0.25, 0.15, -0.83), 0.04, "orange", segments=6)
    m.lathe([(0, -0.3), (0.16, -0.27), (0.25, -0.12), (0.26, 0.04), (0.2, 0.22), (0.1, 0.33), (0, 0.36)], (0.8, -0.6, -0.55), "gold", segments=24)  # the golden egg
    return _one(m, "legendary")


def jetpack():
    m = Mesh("Parcel")
    for sx in (-1, 1):
        m.cyl(0.32, 1.3, (sx * 0.38, 0, 0.1), "red", segments=20, bevel=0.06)
        m.sphere(0.32, (sx * 0.38, 0, 0.75), "chrome", scale=(1, 1, 0.6))
        m.cyl(0.24, 0.3, (sx * 0.38, 0, -0.68), "steel", segments=16, r2=0.14, bevel=0)  # nozzles
        m.cyl(0.18, 0.6, (sx * 0.38, 0, -1.1), "neonorange", rot=(180, 0, 0), segments=12, r2=0.02, bevel=0)  # flames
        m.box((0.12, 0.12, 1.2), (sx * 0.35, 0.35, 0.1), "black", bevel=0.03)  # straps
    m.box((0.5, 0.35, 0.7), (0, 0.05, 0.2), "steel", bevel=0.06)  # middle housing
    m.box((0.3, 0.06, 0.2), (0, 0.24, 0.35), "black", bevel=0.02)
    m.sphere(0.05, (-0.07, 0.28, 0.35), "neongreen", segments=8, rings=5)
    m.sphere(0.05, (0.07, 0.28, 0.35), "red", segments=8, rings=5)
    return _one(m, "legendary")


def crystal_ball():
    m = Mesh("Parcel")
    m.lathe([(0, -0.9), (0.6, -0.9), (0.62, -0.8), (0.35, -0.65), (0.42, -0.45), (0.5, -0.35), (0, -0.35)], (0, 0, 0), "gold", segments=28)
    for k in range(4):  # claw feet holding the ball
        a = k / 4 * math.tau + 0.4
        m.sweep([(math.cos(a) * 0.45, math.sin(a) * 0.45, -0.4), (math.cos(a) * 0.62, math.sin(a) * 0.62, -0.15), (math.cos(a) * 0.55, math.sin(a) * 0.55, 0.05)], 0.06, "gold", segments=6)
    m.sphere(0.72, (0, 0, 0.32), "glass", segments=28, rings=16)
    m.sphere(0.35, (0.08, 0.05, 0.3), "purple", segments=14, rings=8)  # the swirl inside
    m.sphere(0.18, (-0.15, -0.05, 0.5), "neonblue", segments=10, rings=6)
    for k in range(5):
        a = k / 5 * math.tau
        m.sphere(0.04, (math.cos(a) * 0.3, math.sin(a) * 0.3, 0.25 + (k % 2) * 0.2), "white", segments=6, rings=4)
    return _one(m, "legendary")


def throne():
    m = Mesh("Parcel")
    m.box((1.8, 1.6, 0.6), (0, 0.1, -1.15), "gold", bevel=0.1)  # base
    m.box((1.4, 1.2, 0.3), (0, 0.15, -0.72), "red", bevel=0.12)  # cushion
    m.box((1.5, 0.25, 2.2), (0, -0.6, 0.35), "gold", bevel=0.08)  # back frame
    m.box((1.2, 0.08, 1.8), (0, -0.46, 0.35), "red", bevel=0.05)  # back velvet
    for x in (-0.45, 0, 0.45):  # crown crest
        m.cyl(0.14, 0.5, (x, -0.6, 1.7), "gold", segments=4, r2=0.02, bevel=0)
        m.sphere(0.07, (x, -0.55, 1.45), "blue" if x else "red", segments=8, rings=5)
    for sx in (-1, 1):
        m.box((0.22, 1.3, 0.2), (sx * 0.85, 0.1, -0.35), "gold", bevel=0.06)  # arm rests
        m.box((0.2, 0.2, 0.75), (sx * 0.85, 0.6, -0.72), "gold", bevel=0.05)
        m.sphere(0.15, (sx * 0.85, 0.75, -0.2), "gold", segments=12, rings=8)  # finials
        m.sphere(0.13, (sx * 0.72, -0.6, 1.5), "gold", segments=12, rings=8)
    return _one(m, "legendary")


# ---------------------------------------------------------------------------- batch 2: exotic


def shark_tank():
    m = Mesh("Parcel")
    m.box((3.6, 1.8, 0.2), (0, 0, -0.9), "charcoal", bevel=0.05)
    m.box((3.5, 1.7, 1.6), (0, 0, 0.0), "glass", bevel=0.04)
    m.box((3.4, 1.6, 0.12), (0, 0, -0.72), "tan", bevel=0.02)  # sand (no water block: it hid the shark)
    m.box((3.6, 1.8, 0.12), (0, 0, 0.86), "charcoal", bevel=0.03)
    m.sphere(0.32, (0.1, 0, -0.1), "grey", scale=(3.0, 0.9, 0.9))  # shark
    m.sphere(0.2, (0.1, 0, -0.25), "white", scale=(2.6, 0.75, 0.5))  # belly
    m.cyl(0.2, 0.45, (0.0, 0, 0.3), "grey", segments=4, r2=0.01, bevel=0)  # dorsal fin
    m.cyl(0.16, 0.4, (-0.95, 0, -0.1), "grey", rot=(0, 90, 0), segments=4, r2=0.01, bevel=0)  # tail
    m.sphere(0.04, (0.85, 0.22, 0.0), "black", segments=6, rings=4)
    m.box((0.3, 0.02, 0.06), (0.9, 0.24, -0.15), "white", bevel=0)  # teeth
    return _one(m, "exotic")


def penguin():
    m = Mesh("Parcel")
    m.sphere(0.6, (0, 0, -0.1), "black", scale=(0.9, 0.85, 1.25))
    m.sphere(0.5, (0, 0.26, -0.12), "white", scale=(0.85, 0.62, 1.12))
    m.sphere(0.38, (0, 0.05, 0.75), "black")
    m.sphere(0.25, (0, 0.2, 0.7), "white", scale=(1, 0.6, 0.9))
    m.cyl(0.08, 0.25, (0, 0.42, 0.72), "orange", rot=(-90, 0, 0), segments=8, r2=0.01, bevel=0)
    for sx in (-1, 1):
        m.sphere(0.05, (sx * 0.12, 0.36, 0.84), "black", segments=6, rings=4)
        m.sphere(0.2, (sx * 0.55, 0, -0.1), "black", scale=(0.3, 0.6, 1.4), rot=(0, sx * 18, 0))  # flippers
        m.box((0.25, 0.35, 0.08), (sx * 0.2, 0.2, -0.85), "orange", bevel=0.03)
    m.box((0.9, 0.25, 0.12), (0, 0.12, 0.45), "red", bevel=0.05)  # scarf
    return _one(m, "exotic")


def ice_sculpture():
    m = Mesh("Parcel")
    m.box((1.4, 1.4, 0.35), (0, 0, -1.0), "glass", bevel=0.08)
    m.sphere(0.45, (0, 0, -0.3), "skyblue", scale=(1.1, 0.8, 1.3))  # swan body
    m.sweep([(0, 0.3, -0.2), (0, 0.45, 0.25), (0, 0.3, 0.65), (0, 0.5, 0.85)], 0.11, "skyblue", segments=10)
    m.sphere(0.14, (0, 0.55, 0.88), "skyblue")
    for sx in (-1, 1):
        m.sphere(0.35, (sx * 0.38, -0.1, -0.1), "glass", scale=(0.3, 1.1, 0.8), rot=(sx * 15, 0, 0))  # wings
    return _one(m, "exotic")


def snowman():
    m = Mesh("Parcel")
    m.sphere(0.62, (0, 0, -0.55), "white")
    m.sphere(0.45, (0, 0, 0.3), "white")
    m.sphere(0.32, (0, 0, 0.95), "white")
    m.cyl(0.06, 0.35, (0, 0.38, 0.95), "orange", rot=(-90, 0, 0), segments=8, r2=0.01, bevel=0)
    for sx in (-1, 1):
        m.sphere(0.04, (sx * 0.11, 0.28, 1.05), "black", segments=6, rings=4)
        m.tube((sx * 0.4, 0, 0.35), (sx * 0.85, 0, 0.6), 0.03, "brown", segments=5)  # stick arms
    for z in (0.2, 0.4, -0.3):
        m.sphere(0.05, (0, 0.45 if z > 0 else 0.62, z), "black", segments=6, rings=4)
    m.cyl(0.24, 0.32, (0, 0, 1.38), "black", segments=16, bevel=0.03)
    m.cyl(0.34, 0.04, (0, 0, 1.22), "black", segments=16, bevel=0)
    m.box((0.75, 0.32, 0.12), (0, 0.05, 0.66), "red", bevel=0.05)  # scarf
    return _one(m, "exotic")


def knight_armour():
    m = Mesh("Parcel")
    m.box((1.2, 1.0, 0.18), (0, 0, -1.5), "stone", bevel=0.05)  # stand
    m.sphere(0.5, (0, 0, 0.0), "chrome", scale=(1, 0.7, 1.2))  # breastplate
    m.sphere(0.32, (0, 0, 0.9), "chrome", scale=(1, 1, 1.2))  # helmet
    m.box((0.36, 0.05, 0.06), (0, 0.32, 0.92), "black", bevel=0)  # visor slit
    m.cyl(0.04, 0.35, (0, -0.05, 1.3), "red", segments=6, bevel=0)  # plume
    m.sphere(0.12, (0, -0.1, 1.5), "red", scale=(1, 2, 1))
    for sx in (-1, 1):
        m.sphere(0.2, (sx * 0.55, 0, 0.45), "chrome")  # pauldrons
        m.cyl(0.13, 0.7, (sx * 0.6, 0, -0.1), "chrome", segments=12, bevel=0.03)
        m.cyl(0.15, 0.85, (sx * 0.2, 0, -0.95), "chrome", segments=12, bevel=0.03)
    m.box((0.08, 0.08, 1.6), (0.7, 0.3, -0.4), "steel", bevel=0.01)  # sword
    m.box((0.35, 0.08, 0.06), (0.7, 0.3, 0.3), "gold", bevel=0.01)
    return _one(m, "exotic")


def disco_ball():
    m = Mesh("Parcel")
    m.sphere(0.85, (0, 0, -0.1), "chrome", segments=16, rings=10)  # faceted on purpose
    for row in range(-3, 4):  # mirror tiles all over, not one belt
        lat = row * 0.38
        n = max(4, int(16 * math.cos(lat)))
        for k in range(n):
            a = k / n * math.tau + row * 0.2
            r = 0.86 * math.cos(lat)
            m.box((0.16, 0.02, 0.16), (math.cos(a) * r, math.sin(a) * r, -0.1 + 0.86 * math.sin(lat)), "white" if (k + row) % 3 else "skyblue", rot=(-math.degrees(lat), 0, math.degrees(a) + 90), bevel=0)  # tilted flat to the ball
    m.cyl(0.04, 0.4, (0, 0, 0.95), "steel", segments=6, bevel=0)
    m.cyl(0.14, 0.08, (0, 0, 1.18), "steel", segments=12, bevel=0.02)
    return _one(m, "exotic")


def jukebox():
    m = Mesh("Parcel")
    m.box((1.8, 1.2, 2.4), (0, 0, -0.35), "wood", bevel=0.1)
    m.cyl(0.9, 1.2, (0, 0, 0.85), "wood", rot=(90, 0, 0), segments=24, bevel=0.06)  # arched top
    m.cyl(0.72, 0.1, (0, 0.6, 0.85), "neonorange", rot=(90, 0, 0), segments=24, bevel=0)  # glowing arch
    m.cyl(0.58, 0.12, (0, 0.62, 0.85), "glass", rot=(90, 0, 0), segments=24, bevel=0)
    m.box((1.2, 0.08, 0.6), (0, 0.6, 0.1), "glass", bevel=0.02)  # record window
    m.cyl(0.25, 0.04, (0, 0.6, 0.1), "black", rot=(90, 0, 0), segments=16, bevel=0)
    for k in range(6):
        m.box((0.1, 0.08, 0.6), (-0.65 + k * 0.26, 0.6, -0.8), "neonblue" if k % 2 else "red", bevel=0.01)
    m.box((1.0, 0.08, 0.25), (0, 0.6, -1.3), "chrome", bevel=0.04)
    return _one(m, "exotic")


def arcade_machine():
    m = Mesh("Parcel")
    m.box((1.4, 1.5, 2.8), (0, -0.1, 0), "purple", bevel=0.08)
    m.box((1.2, 0.1, 0.9), (0, 0.62, 0.5), "screen", rot=(-12, 0, 0), bevel=0.02)
    m.box((0.7, 0.05, 0.4), (-0.15, 0.67, 0.55), "neongreen", rot=(-12, 0, 0), bevel=0)  # game on screen
    m.box((1.4, 0.7, 0.35), (0, 0.85, -0.25), "black", bevel=0.06)  # control deck
    m.cyl(0.05, 0.2, (-0.3, 0.95, -0.02), "steel", segments=8, bevel=0)
    m.sphere(0.08, (-0.3, 0.95, 0.1), "red", segments=10, rings=6)
    for k, c in enumerate(("yellow", "blue", "lime")):
        m.cyl(0.07, 0.05, (0.15 + k * 0.18, 0.95, -0.06), c, segments=12, bevel=0)
    m.box((1.4, 0.4, 0.4), (0, 0.4, 1.25), "neonblue", bevel=0.05)  # marquee
    return _one(m, "exotic")


def telescope():
    m = Mesh("Parcel")
    for k in range(3):
        a = k / 3 * math.tau
        m.tube((0, 0, -0.1), (math.cos(a) * 0.7, math.sin(a) * 0.7, -1.2), 0.05, "wood", segments=6)
    m.cyl(0.18, 2.0, (0, 0.2, 0.25), "navy", rot=(-60, 0, 0), segments=16, bevel=0.03)
    m.cyl(0.24, 0.3, (0, 0.95, 0.68), "gold", rot=(-60, 0, 0), segments=16, bevel=0.03)  # lens end
    m.cyl(0.21, 0.02, (0, 1.08, 0.75), "glass", rot=(-60, 0, 0), segments=16, bevel=0)
    m.cyl(0.08, 0.3, (0, -0.65, -0.25), "gold", rot=(-60, 0, 0), segments=10, bevel=0.02)  # eyepiece
    return _one(m, "exotic")


def harp():
    m = Mesh("Parcel")
    m.box((1.0, 0.6, 0.25), (0, 0, -1.6), "gold", bevel=0.06)
    m.cyl(0.12, 3.0, (-0.4, 0, -0.1), "gold", segments=12, bevel=0.03)  # pillar
    m.sweep([(-0.4, 0, 1.4), (0.1, 0, 1.6), (0.6, 0, 1.2), (0.7, 0, 0.6)], 0.1, "gold", segments=8)  # neck
    m.sweep([(0.7, 0, 0.6), (0.4, 0, -0.5), (-0.3, 0, -1.45)], 0.18, "wood", segments=10)  # soundboard
    for k in range(9):
        t = (k + 1) / 10
        top = (-0.4 + t * 1.05, 0, 1.45 - t * 0.6 + math.sin(t * math.pi) * 0.25)
        bot = (-0.35 + t * 1.0, 0, -1.4 + t * 1.85)
        m.tube(bot, top, 0.015, "cream", segments=4)
    return _one(m, "exotic")


def grandfather_clock():
    m = Mesh("Parcel")
    m.box((1.0, 0.7, 3.4), (0, 0, -0.1), "darkbrown", bevel=0.06)
    m.box((1.2, 0.8, 0.35), (0, 0, 1.7), "darkbrown", bevel=0.08)
    m.cyl(0.38, 0.06, (0, 0.36, 1.0), "cream", rot=(90, 0, 0), segments=24, bevel=0)
    _ring_v = [(math.cos(a) * 0.4, 0.38, 1.0 + math.sin(a) * 0.4) for a in (k / 24 * math.tau for k in range(25))]
    m.sweep(_ring_v, 0.04, "gold", segments=6)
    m.box((0.04, 0.03, 0.3), (0.05, 0.4, 1.08), "black", rot=(0, -20, 0), bevel=0)
    m.box((0.04, 0.03, 0.22), (-0.06, 0.4, 0.95), "black", rot=(0, 70, 0), bevel=0)
    m.box((0.6, 0.05, 1.6), (0, 0.36, -0.4), "glass", bevel=0.02)  # pendulum window
    m.tube((0, 0.33, 0.3), (0, 0.33, -0.8), 0.02, "gold", segments=6)
    m.cyl(0.16, 0.04, (0, 0.33, -0.85), "gold", rot=(90, 0, 0), segments=16, bevel=0)
    return _one(m, "exotic")


def gumball_machine():
    m = Mesh("Parcel")
    m.cyl(0.4, 0.9, (0, 0, -0.85), "red", segments=20, r2=0.32, bevel=0.06)
    m.sphere(0.62, (0, 0, 0.25), "glass", segments=22, rings=14)
    for k in range(24):
        a, b = k * 2.4, (k % 5) / 5
        m.sphere(0.12, (math.cos(a) * 0.38 * (0.5 + b), math.sin(a) * 0.38 * (0.5 + b), -0.05 + (k // 5) * 0.12), ("red", "yellow", "blue", "lime", "pink")[k % 5], segments=8, rings=5)
    m.cyl(0.22, 0.15, (0, 0, 0.92), "red", segments=16, bevel=0.04)
    m.box((0.25, 0.1, 0.25), (0, 0.4, -0.7), "chrome", bevel=0.04)  # coin slot
    return _one(m, "exotic")


def totem():
    m = Mesh("Parcel")
    for k, (c, face) in enumerate((("red", "yellow"), ("teal", "white"), ("orange", "black"))):
        z = -1.2 + k * 1.0
        m.cyl(0.5, 0.95, (0, 0, z), c, segments=16, bevel=0.06)
        for sx in (-1, 1):
            m.sphere(0.12, (sx * 0.2, 0.45, z + 0.15), face, scale=(1.4, 0.5, 1), segments=8, rings=5)
        m.box((0.4, 0.1, 0.1), (0, 0.48, z - 0.18), "black", bevel=0.02)
    m.box((2.2, 0.3, 0.3), (0, 0, 1.6), "orange", bevel=0.08)  # wings
    m.sphere(0.4, (0, 0.1, 1.8), "teal", scale=(1, 1, 0.8))
    m.cyl(0.12, 0.4, (0, 0.5, 1.75), "yellow", rot=(-90, 0, 0), segments=8, r2=0.02, bevel=0)
    return _one(m, "exotic")


def firework():
    m = Mesh("Parcel")
    m.cyl(0.3, 1.6, (0, 0, 0.0), "red", segments=18, bevel=0.04)
    for k in range(4):
        m.cyl(0.31, 0.12, (0, 0, -0.6 + k * 0.4), "yellow" if k % 2 else "white", segments=18, bevel=0)
    m.cyl(0.33, 0.6, (0, 0, 1.1), "blue", segments=18, r2=0.02, bevel=0)
    for k in range(3):
        a = k / 3 * math.tau
        m.box((0.05, 0.4, 0.5), (math.cos(a) * 0.35, math.sin(a) * 0.35, -0.6), "blue", rot=(0, 0, math.degrees(a) + 90), bevel=0)
    m.sweep([(0, 0, -0.8), (0.1, 0.05, -1.0), (0.05, 0.15, -1.2)], 0.03, "charcoal", segments=5)  # fuse
    return _one(m, "exotic")


def space_helmet():
    m = Mesh("Parcel")
    m.sphere(0.8, (0, 0, 0.1), "white", segments=24, rings=14)
    m.cyl(0.5, 0.14, (0, 0.72, 0.15), "gold", rot=(90, 0, 0), segments=28, r2=0.42, bevel=0.04)  # visor plate on the front
    m.cyl(0.65, 0.3, (0, 0, -0.75), "lightgrey", segments=24, bevel=0.05)
    m.cyl(0.72, 0.1, (0, 0, -0.6), "red", segments=24, bevel=0.02)
    m.box((0.3, 0.1, 0.18), (0.5, 0.45, -0.25), "blue", bevel=0.03)  # badge
    m.cyl(0.04, 0.3, (-0.45, -0.3, 0.75), "steel", segments=6, bevel=0)  # antenna
    m.sphere(0.06, (-0.45, -0.3, 0.92), "red", segments=8, rings=5)
    return _one(m, "exotic")


def chandelier():
    m = Mesh("Parcel")
    m.cyl(0.04, 0.6, (0, 0, 0.9), "gold", segments=6, bevel=0)
    m.sphere(0.2, (0, 0, 0.5), "gold")
    for k in range(6):
        a = k / 6 * math.tau
        x, y = math.cos(a) * 0.95, math.sin(a) * 0.95
        m.sweep([(0, 0, 0.45), (x * 0.6, y * 0.6, 0.1), (x, y, 0.2)], 0.04, "gold", segments=6)
        m.cyl(0.1, 0.12, (x, y, 0.22), "gold", segments=10, bevel=0)
        m.cyl(0.05, 0.3, (x, y, 0.43), "cream", segments=8, bevel=0)  # candles
        m.sphere(0.05, (x, y, 0.62), "neonorange", scale=(1, 1, 1.6), segments=6, rings=4)
        m.sphere(0.08, (x * 0.7, y * 0.7, -0.15), "glass", scale=(0.7, 0.7, 1.4), segments=8, rings=5)  # crystals
    m.sphere(0.18, (0, 0, -0.35), "glass", scale=(0.7, 0.7, 1.5), segments=10, rings=6)
    return _one(m, "exotic")


def globe():
    m = Mesh("Parcel")
    m.cyl(0.45, 0.12, (0, 0, -0.95), "wood", segments=20, bevel=0.04)
    m.tube((0, 0, -0.9), (0, 0, -0.65), 0.06, "gold", segments=8)
    m.sphere(0.62, (0, 0, 0.0), "blue", segments=24, rings=14)
    for (x, y, z, sx, sz) in ((0.3, 0.45, 0.2, 0.3, 0.35), (-0.4, 0.35, -0.1, 0.25, 0.3), (0.1, 0.55, -0.3, 0.2, 0.15), (-0.2, -0.5, 0.25, 0.3, 0.25)):
        m.sphere(0.25, (x, y, z), "green", scale=(sx * 4, 0.4, sz * 4), segments=8, rings=5)  # continents
    arc = [(math.sin(a) * 0.72, 0, math.cos(a) * 0.72) for a in (k / 20 * math.pi * 1.2 - 0.6 for k in range(21))]
    m.sweep(arc, 0.04, "gold", segments=6)
    return _one(m, "exotic")


def mannequin():
    m = Mesh("Parcel")
    m.cyl(0.4, 0.08, (0, 0, -1.7), "charcoal", segments=20, bevel=0.02)
    m.tube((0, 0, -1.65), (0, 0, -0.6), 0.05, "steel", segments=8)
    m.sphere(0.45, (0, 0, -0.35), "cream", scale=(1, 0.7, 0.6))  # hips
    m.sphere(0.48, (0, 0, 0.35), "cream", scale=(1.05, 0.65, 1.1))  # torso
    m.cyl(0.1, 0.25, (0, 0, 0.95), "cream", segments=10, bevel=0)
    m.sphere(0.27, (0, 0, 1.25), "cream", scale=(0.9, 0.95, 1.15))
    m.box((1.1, 0.75, 0.9), (0, 0, 0.3), "red", bevel=0.25)  # dress top
    m.cyl(0.62, 0.8, (0, 0, -0.55), "red", segments=20, r2=0.45, rot=(180, 0, 0), bevel=0.04)
    return _one(m, "exotic")


def saxophone():
    m = Mesh("Parcel")
    path = [(0, 0, 1.0), (0, 0, 0.3), (0.02, 0, -0.4), (0.2, 0, -0.75), (0.5, 0, -0.65), (0.6, 0, -0.3)]
    m.sweep(path, 0.12, "gold", segments=10)
    m.lathe([(0.12, 0), (0.18, 0.15), (0.32, 0.35), (0.3, 0.38)], (0.6, 0, -0.32), "gold", segments=20)  # bell
    m.sweep([(0, 0, 1.0), (-0.15, 0, 1.25), (-0.35, 0, 1.3)], 0.05, "gold", segments=6)  # neck
    m.cyl(0.04, 0.15, (-0.42, 0, 1.3), "black", rot=(0, 90, 0), segments=8, bevel=0)
    for k in range(6):
        m.cyl(0.06, 0.05, (0.09, 0.09, 0.7 - k * 0.22), "chrome", rot=(90, 0, 0), segments=10, bevel=0)  # keys
    return _one(m, "exotic")


def drum_kit():
    m = Mesh("Parcel")
    m.cyl(0.7, 0.6, (0, 0, -0.4), "red", rot=(90, 0, 0), segments=24, bevel=0.04)  # bass drum
    m.cyl(0.62, 0.62, (0, 0, -0.4), "white", rot=(90, 0, 0), segments=24, bevel=0)
    for sx, z in ((-1, 0.35), (1, 0.35)):
        m.cyl(0.32, 0.3, (sx * 0.5, 0.2, z), "red", segments=20, bevel=0.03)  # toms
        m.cyl(0.29, 0.31, (sx * 0.5, 0.2, z), "white", segments=20, bevel=0)
    m.tube((1.0, -0.2, -0.9), (1.0, -0.2, 0.6), 0.03, "steel", segments=6)
    m.cyl(0.45, 0.03, (1.0, -0.2, 0.62), "gold", segments=20, bevel=0)  # cymbal
    m.tube((-1.0, -0.2, -0.9), (-1.0, -0.2, 0.3), 0.03, "steel", segments=6)
    m.cyl(0.35, 0.03, (-1.0, -0.2, 0.32), "gold", segments=20, bevel=0)
    return _one(m, "exotic")


def cannon():
    m = Mesh("Parcel")
    m.box((1.4, 1.0, 0.5), (0, -0.1, -0.6), "wood", bevel=0.06)
    for sx in (-1, 1):
        m.tire(0.55, 0.15, (sx * 0.65, 0, -0.55), "wood", "black", segments=16)
    m.cyl(0.32, 2.0, (0, 0.3, -0.05), "charcoal", rot=(-80, 0, 0), segments=18, r2=0.26, bevel=0.04)
    m.cyl(0.36, 0.15, (0, 1.25, 0.12), "charcoal", rot=(-80, 0, 0), segments=18, bevel=0.04)
    m.sphere(0.28, (0, -0.65, -0.2), "charcoal")
    for k in range(3):
        m.sphere(0.16, (-0.35 + k * 0.17, -0.5, -0.75 + (k == 1) * 0.12), "black", segments=10, rings=6)  # cannonballs
    return _one(m, "exotic")


def anchor():
    m = Mesh("Parcel")
    m.box((0.18, 0.18, 2.2), (0, 0, 0.1), "charcoal", bevel=0.04)
    arc = [(math.cos(a) * 0.85, 0, -0.6 + math.sin(a) * 0.85) for a in (math.pi + k / 16 * math.pi for k in range(17))]
    m.sweep(arc, 0.12, "charcoal", segments=8)
    for sx in (-1, 1):
        m.cyl(0.18, 0.35, (sx * 0.85, 0, -0.45), "charcoal", segments=3, r2=0.01, bevel=0)  # flukes
    m.box((1.0, 0.16, 0.16), (0, 0, 0.9), "charcoal", bevel=0.04)  # stock
    ring = [(0, 0, 1.4)] + [(math.sin(a) * 0.22, 0, 1.4 + 0.22 - math.cos(a) * 0.22) for a in (k / 16 * math.tau for k in range(17))]
    m.sweep(ring[1:], 0.05, "charcoal", segments=6)
    return _one(m, "exotic")


def ship_in_bottle():
    m = Mesh("Parcel")
    m.lathe([(0, -1.3), (0.6, -1.3), (0.65, -1.1), (0.65, 0.5), (0.3, 0.9), (0.22, 1.25), (0, 1.25)], (0, 0, 0), "glass", rot=(0, 90, 0), segments=28)
    m.cyl(0.24, 0.3, (1.38, 0, 0), "wood", rot=(0, 90, 0), segments=12, bevel=0.04)  # cork
    m.box((1.1, 0.35, 0.2), (-0.1, 0, -0.35), "brown", bevel=0.08)  # hull
    m.tube((-0.1, 0, -0.25), (-0.1, 0, 0.4), 0.025, "darkbrown", segments=5)
    m.box((0.5, 0.02, 0.45), (-0.1, 0.02, 0.1), "white", bevel=0)  # sail
    m.box((1.6, 0.9, 0.1), (0, 0, -0.62), "water", bevel=0.03)
    return _one(m, "exotic")


def gargoyle():
    m = Mesh("Parcel")
    m.box((1.2, 1.0, 0.35), (0, 0, -1.0), "stone", bevel=0.06)
    m.sphere(0.5, (0, 0, -0.4), "stone", scale=(1, 0.9, 1.1))
    m.sphere(0.35, (0, 0.2, 0.25), "stone")
    for sx in (-1, 1):
        m.cyl(0.08, 0.3, (sx * 0.22, 0.15, 0.6), "stone", segments=6, r2=0.01, bevel=0)  # horns
        m.sphere(0.06, (sx * 0.12, 0.5, 0.32), "neonorange", segments=6, rings=4)  # eyes
        m.sphere(0.4, (sx * 0.55, -0.3, -0.1), "stone", scale=(0.25, 1.0, 1.4), rot=(0, sx * -25, sx * 20))  # wings
        m.sphere(0.12, (sx * 0.25, 0.4, -0.85), "stone", scale=(1, 1.4, 0.7))  # claws
    m.box((0.3, 0.05, 0.08), (0, 0.53, 0.12), "black", bevel=0.01)
    return _one(m, "exotic")


def parrot():
    m = Mesh("Parcel")
    m.tube((-0.6, 0, -0.6), (0.6, 0, -0.6), 0.06, "wood", segments=8)  # perch
    m.tube((0, 0, -0.6), (0, 0, -1.2), 0.06, "wood", segments=8)
    m.cyl(0.4, 0.06, (0, 0, -1.22), "wood", segments=16, bevel=0)
    m.sphere(0.38, (0, 0, -0.05), "red", scale=(0.85, 0.85, 1.3))
    m.sphere(0.25, (0, 0.05, 0.5), "red")
    m.sphere(0.14, (0, 0.28, 0.45), "yellow", scale=(1, 1, 1.2))  # beak
    for sx in (-1, 1):
        m.sphere(0.07, (sx * 0.12, 0.2, 0.58), "white", segments=8, rings=5)
        m.sphere(0.03, (sx * 0.12, 0.26, 0.58), "black", segments=6, rings=4)
        m.sphere(0.3, (sx * 0.3, -0.05, -0.05), "blue", scale=(0.35, 0.8, 1.2), rot=(0, sx * 15, 0))
    m.box((0.2, 0.08, 0.8), (0, -0.25, -0.65), "blue", rot=(-20, 0, 0), bevel=0.04)  # tail
    m.sphere(0.1, (0, -0.1, -0.35), "yellow", scale=(1.3, 1, 0.6))
    return _one(m, "exotic")


def tortoise():
    m = Mesh("Parcel")
    m.sphere(0.75, (0, 0, -0.1), "brown", scale=(1, 1.15, 0.6))
    for k in range(7):
        a = k / 7 * math.tau
        r = 0.45 if k else 0
        m.sphere(0.2, (math.cos(a) * r, math.sin(a) * r * 1.1, 0.27 - r * 0.15), "darkgreen", scale=(1, 1, 0.35), segments=6, rings=4)
    m.cyl(0.78, 0.12, (0, 0, -0.3), "tan", segments=24, bevel=0.03)
    m.sphere(0.22, (0, 0.95, -0.15), "green")
    for sx in (-1, 1):
        m.sphere(0.04, (sx * 0.1, 1.12, -0.08), "black", segments=6, rings=4)
        for sy in (-1, 1):
            m.sphere(0.15, (sx * 0.55, sy * 0.55, -0.42), "green", scale=(1, 1, 0.8))
    return _one(m, "exotic")


def octopus():
    m = Mesh("Parcel")
    m.box((1.8, 1.8, 0.12), (0, 0, -0.95), "charcoal", bevel=0.03)
    m.box((1.75, 1.75, 1.7), (0, 0, -0.05), "glass", bevel=0.04)
    m.box((1.68, 1.68, 0.1), (0, 0, -0.84), "tan", bevel=0.02)  # sand
    m.sphere(0.4, (0, 0, 0.0), "pink", scale=(1, 1, 1.2))
    for sx in (-1, 1):
        m.sphere(0.08, (sx * 0.15, 0.35, 0.05), "white", segments=8, rings=5)
        m.sphere(0.04, (sx * 0.15, 0.41, 0.05), "black", segments=6, rings=4)
    for k in range(8):
        a = k / 8 * math.tau
        m.sweep([(math.cos(a) * 0.25, math.sin(a) * 0.25, -0.3), (math.cos(a) * 0.55, math.sin(a) * 0.55, -0.6), (math.cos(a + 0.4) * 0.7, math.sin(a + 0.4) * 0.7, -0.75)], 0.07, "pink", segments=6)
    return _one(m, "exotic")


def pinball_machine():
    m = Mesh("Parcel")
    m.box((1.3, 2.6, 0.5), (0, 0, -0.2), "blue", rot=(6, 0, 0), bevel=0.06)
    m.box((1.15, 2.4, 0.04), (0, 0, 0.07), "glass", rot=(6, 0, 0), bevel=0)
    for k in range(4):
        m.cyl(0.12, 0.1, (-0.3 + (k % 2) * 0.6, 0.6 - k * 0.3, 0.05), ("red", "yellow", "lime", "pink")[k], segments=12, bevel=0)  # bumpers
    m.sphere(0.06, (0.2, -0.3, 0.06), "chrome", segments=10, rings=6)
    m.box((1.3, 0.25, 1.1), (0, 1.25, 0.6), "blue", bevel=0.05)  # backbox
    m.box((1.1, 0.04, 0.8), (0, 1.12, 0.6), "neonorange", bevel=0)
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.box((0.1, 0.1, 0.9), (sx * 0.55, sy * 1.15, -0.85), "chrome", bevel=0.02)  # legs
    return _one(m, "exotic")


def robot_dog():
    m = Mesh("Parcel")
    m.box((0.7, 1.4, 0.55), (0, 0, 0), "chrome", bevel=0.18)
    m.box((0.55, 0.6, 0.5), (0, 0.9, 0.35), "chrome", bevel=0.15)
    for sx in (-1, 1):
        m.sphere(0.08, (sx * 0.15, 1.2, 0.42), "neonblue", segments=8, rings=5)
        m.box((0.12, 0.15, 0.3), (sx * 0.2, 0.85, 0.7), "charcoal", rot=(0, sx * 15, 0), bevel=0.03)  # ears
        for sy in (-0.5, 0.5):
            m.cyl(0.08, 0.6, (sx * 0.28, sy, -0.5), "charcoal", segments=10, bevel=0.02)
            m.sphere(0.1, (sx * 0.28, sy, -0.82), "steel", segments=8, rings=5)
    m.box((0.45, 0.05, 0.15), (0, 1.2, 0.2), "black", bevel=0.02)
    m.tube((0, -0.7, 0.15), (0, -1.0, 0.5), 0.04, "charcoal", segments=6)  # tail antenna
    m.sphere(0.06, (0, -1.0, 0.52), "red", segments=6, rings=4)
    return _one(m, "exotic")


def grand_trophy():
    m = Mesh("Parcel")
    m.box((1.0, 1.0, 0.35), (0, 0, -1.3), "darkbrown", bevel=0.05)
    m.box((0.6, 0.06, 0.2), (0, 0.51, -1.3), "gold", bevel=0.01)
    m.lathe([(0, -1.1), (0.35, -1.1), (0.12, -0.9), (0.1, -0.4), (0.2, -0.3), (0.65, 0.4), (0.7, 0.8), (0, 0.8)], (0, 0, 0), "gold", segments=28)
    for sx in (-1, 1):
        m.sweep([(sx * 0.6, 0, 0.6), (sx * 0.95, 0, 0.45), (sx * 0.9, 0, 0.05), (sx * 0.4, 0, -0.1)], 0.06, "gold", segments=6)
    m.sphere(0.12, (0, 0.6, 0.35), "red", segments=10, rings=6)
    return _one(m, "exotic")


def satellite_dish():
    m = Mesh("Parcel")
    m.box((1.0, 1.0, 0.2), (0, 0, -1.0), "steel", bevel=0.04)
    m.tube((0, 0, -0.9), (0, 0, -0.2), 0.08, "steel", segments=8)
    m.lathe([(0, 0), (0.4, 0.04), (0.8, 0.18), (1.2, 0.42), (1.16, 0.44), (0, 0.04)], (0, 0.1, 0.0), "white", rot=(-55, 0, 0), segments=28)
    for k in range(3):
        a = k / 3 * math.tau
        m.tube((math.cos(a) * 0.9, 0.1 + math.sin(a) * 0.5, 0.3 + math.sin(a) * 0.5), (0, 0.75, 0.75), 0.025, "steel", segments=5)
    m.sphere(0.1, (0, 0.78, 0.78), "red", segments=8, rings=5)
    return _one(m, "exotic")


def hoverboard():
    m = Mesh("Parcel")
    m.box((0.8, 2.6, 0.14), (0, 0, 0.0), "pink", bevel=0.06)
    m.box((0.82, 0.6, 0.15), (0, 1.0, 0.0), "yellow", bevel=0.05)
    m.box((0.82, 0.6, 0.15), (0, -1.0, 0.0), "lime", bevel=0.05)
    for sy in (-0.8, 0.8):
        m.cyl(0.25, 0.1, (0, sy, -0.15), "neonblue", segments=16, bevel=0.02)  # hover pads
        m.cyl(0.32, 0.02, (0, sy, -0.25), "neonblue", segments=16, bevel=0)
    m.box((0.5, 0.4, 0.02), (0, 0.4, 0.08), "black", bevel=0)  # grip
    return _one(m, "exotic")


def mammoth_tusk():
    m = Mesh("Parcel")
    path = [(-1.6, 0, -0.5), (-0.8, 0, -0.2), (0, 0, 0.15), (0.8, 0, 0.55), (1.3, 0, 1.1), (1.35, 0, 1.5)]
    for k in range(len(path) - 1):  # each stretch thinner than the last: a tusk, not a pipe
        m.sweep([path[k], path[k + 1]], 0.3 - k * 0.055, "cream", segments=14)
        m.sphere(0.3 - k * 0.055, path[k + 1], "cream", segments=14, rings=8)
    m.box((1.4, 0.8, 0.15), (-0.8, 0, -0.85), "wood", bevel=0.04)
    for x in (-1.3, -0.3):
        m.box((0.12, 0.12, 0.5), (x, 0, -0.6), "wood", bevel=0.02)
    m.cyl(0.3, 0.4, (-1.6, 0, -0.5), "tan", rot=(0, 90, 0), segments=14, bevel=0.04)
    return _one(m, "exotic")


def bagpipes():
    m = Mesh("Parcel")
    m.sphere(0.55, (0, 0, -0.1), "red", scale=(1.1, 0.7, 0.9))  # bag
    for k in range(3):
        m.sphere(0.56, (0, 0, -0.42 + k * 0.32), "green", scale=(1.11, 0.71, 0.08))  # tartan stripes hugging the bag
    for k, (x, length) in enumerate(((-0.35, 1.6), (0, 1.9), (0.35, 1.4))):  # drones
        m.cyl(0.05, length, (x, -0.2, 0.3 + length / 2), "darkbrown", segments=8, bevel=0)
        m.cyl(0.09, 0.15, (x, -0.2, 0.3 + length), "cream", segments=10, bevel=0.02)
    m.tube((0.45, 0.2, 0.0), (0.7, 0.4, -0.9), 0.05, "darkbrown", segments=8)  # chanter
    m.tube((-0.4, 0.2, 0.3), (-0.6, 0.6, 0.7), 0.04, "darkbrown", segments=8)  # blowpipe
    return _one(m, "exotic")


# ---------------------------------------------------------------------------- batch 3: special (A)


def guitar():
    m = Mesh("Parcel")
    m.sphere(0.55, (0, 0, -0.55), "orange", scale=(1, 0.25, 1))
    m.sphere(0.42, (0, 0, 0.05), "orange", scale=(1, 0.25, 1))
    m.cyl(0.16, 0.05, (0, 0.13, -0.3), "black", rot=(90, 0, 0), segments=16, bevel=0)  # sound hole
    m.box((0.18, 0.08, 1.4), (0, 0.04, 0.9), "darkbrown", bevel=0.02)  # neck
    m.box((0.26, 0.1, 0.35), (0, 0.04, 1.72), "darkbrown", bevel=0.04)  # head
    m.box((0.4, 0.05, 0.08), (0, 0.15, -0.7), "black", bevel=0.01)  # bridge
    for k in range(6):
        m.tube((-0.06 + k * 0.025, 0.12, -0.7), (-0.06 + k * 0.025, 0.1, 1.6), 0.006, "chrome", segments=3)
    return _one(m, "special")


def skateboard():
    m = Mesh("Parcel")
    m.box((0.75, 2.6, 0.08), (0, 0, 0.1), "purple", bevel=0.03)
    for sy in (-1.32, 1.32):
        m.cyl(0.37, 0.08, (0, sy, 0.18), "purple", segments=16, bevel=0.02)  # rounded, kicked ends
    m.box((0.7, 2.4, 0.01), (0, 0, 0.145), "black", bevel=0)  # grip tape
    for sy in (-0.9, 0.9):
        m.box((0.55, 0.15, 0.12), (0, sy, -0.02), "chrome", bevel=0.03)  # trucks
        for sx in (-1, 1):
            m.cyl(0.12, 0.1, (sx * 0.32, sy, -0.12), "yellow", rot=(0, 90, 0), segments=14, bevel=0.03)
    return _one(m, "special")


def surfboard():
    m = Mesh("Parcel")
    outline = [(math.sin(t) * 0.55 * (1 - abs(math.cos(t)) ** 3 * 0.0), -math.cos(t) * 2.6) for t in (k / 20 * math.pi for k in range(21))]
    outline += [(-x, y) for x, y in reversed(outline[1:-1])]
    m.prism(outline, 0.06, "skyblue", thickness=0.12)
    m.prism([(x * 0.25, y * 0.96) for x, y in outline], 0.065, "white", thickness=0.01)  # stripe
    m.box((0.04, 0.3, 0.25), (0, -2.1, -0.15), "navy", bevel=0.02)  # fin
    return _one(m, "special")


def gaming_pc():
    m = Mesh("Parcel")
    m.box((0.9, 1.8, 1.9), (0, 0, 0), "black", bevel=0.06)
    m.box((0.05, 1.6, 1.7), (0.46, 0, 0), "glass", bevel=0.02)  # side window
    for k, c in enumerate(("neonblue", "magenta", "neongreen")):
        m.cyl(0.25, 0.05, (0.51, -0.45 + k * 0.45, 0.4), c, rot=(0, 90, 0), segments=16, bevel=0)  # RGB fans, on the window side
    m.box((0.05, 1.0, 0.35), (0.51, 0.2, -0.45), "neonorange", bevel=0.01)  # graphics card glow
    m.box((0.6, 0.05, 0.1), (0, 0.92, 0.75), "neonblue", bevel=0.01)
    return _one(m, "special")


def goldfish():
    m = Mesh("Parcel")
    m.lathe([(0.25, -0.6), (0.55, -0.45), (0.65, 0.0), (0.55, 0.4), (0.42, 0.55), (0, 0.55)], (0, 0, 0), "glass", segments=28)
    m.sphere(0.15, (0.05, 0.1, -0.05), "orange", scale=(1.5, 0.7, 1))  # the fish
    m.cyl(0.12, 0.2, (-0.22, 0.1, -0.05), "orange", rot=(0, 90, 0), segments=3, r2=0.01, bevel=0)
    m.sphere(0.03, (0.22, 0.2, 0.0), "black", segments=6, rings=4)
    m.cyl(0.3, 0.05, (0, 0, -0.56), "tan", segments=16, bevel=0)  # gravel
    return _one(m, "special")


def wedding_cake():
    m = Mesh("Parcel")
    for k, r in enumerate((0.95, 0.72, 0.5)):
        z = -0.75 + k * 0.62
        m.cyl(r, 0.55, (0, 0, z), "white", segments=28, bevel=0.06)
        for j in range(int(r * 18)):
            a = j / int(r * 18) * math.tau
            m.sphere(0.06, (math.cos(a) * r, math.sin(a) * r, z - 0.24), "cream", segments=6, rings=4)  # piping
        m.cyl(r + 0.01, 0.05, (0, 0, z + 0.1), "pink", segments=28, bevel=0)  # ribbon
    m.cyl(1.15, 0.08, (0, 0, -1.07), "chrome", segments=28, bevel=0.02)
    for sx in (-1, 1):  # the couple
        m.cyl(0.08, 0.35, (sx * 0.12, 0, 0.8), "black" if sx < 0 else "white", segments=10, bevel=0.02)
        m.sphere(0.07, (sx * 0.12, 0, 1.05), "skin", segments=8, rings=5)
    return _one(m, "special")


def beehive():
    m = Mesh("Parcel")
    for k in range(5):
        r = 0.7 - abs(k - 1.5) * 0.12
        m.cyl(r, 0.3, (0, 0, -0.6 + k * 0.28), "yellow", segments=20, bevel=0.1)  # skep coils
    m.sphere(0.35, (0, 0, 0.75), "yellow", scale=(1, 1, 0.6))
    m.cyl(0.14, 0.08, (0, 0.62, -0.5), "black", rot=(90, 0, 0), segments=12, bevel=0)  # entrance
    for k in range(5):
        a = k * 1.3
        x, y, z = math.cos(a) * 0.9, math.sin(a) * 0.9, -0.2 + k * 0.2
        m.sphere(0.07, (x, y, z), "yellow", scale=(1.4, 1, 1), segments=8, rings=5)  # bees
        m.box((0.03, 0.12, 0.03), (x, y, z), "black", bevel=0)
        m.sphere(0.05, (x, y, z + 0.07), "white", scale=(1, 0.3, 1.3), segments=6, rings=4)
    m.box((1.6, 1.6, 0.12), (0, 0, -0.82), "wood", bevel=0.03)
    return _one(m, "special")


def bonsai():
    m = Mesh("Parcel")
    m.box((1.3, 0.85, 0.35), (0, 0, -0.65), "teal", bevel=0.06)
    m.box((1.2, 0.75, 0.05), (0, 0, -0.47), "darkbrown", bevel=0)
    m.sweep([(0, 0, -0.45), (0.15, 0, -0.1), (-0.15, 0, 0.2), (0.1, 0, 0.45)], 0.09, "brown", segments=8)
    m.sweep([(-0.1, 0, 0.15), (-0.5, 0, 0.3)], 0.05, "brown", segments=6)
    m.sweep([(0.05, 0, 0.35), (0.45, 0, 0.45)], 0.05, "brown", segments=6)
    for x, z, r in ((0.1, 0.6, 0.35), (-0.55, 0.38, 0.28), (0.5, 0.52, 0.25)):
        m.sphere(r, (x, 0, z), "darkgreen", scale=(1.3, 1, 0.55))
    return _one(m, "special")


def lava_lamp():
    m = Mesh("Parcel")
    m.cyl(0.35, 0.5, (0, 0, -0.75), "chrome", segments=20, r2=0.2, bevel=0.03)
    m.lathe([(0.2, -0.5), (0.32, 0.2), (0.15, 0.85), (0, 0.85)], (0, 0, 0), "glass", segments=24)
    m.cyl(0.16, 0.2, (0, 0, 0.92), "chrome", segments=16, bevel=0.03)
    for (z, r) in ((-0.3, 0.14), (0.1, 0.1), (0.45, 0.08), (-0.05, 0.07)):
        m.sphere(r, (0.02, 0, z), "neonorange", scale=(1, 1, 1.4), segments=10, rings=6)
    return _one(m, "special")


def neon_sign():
    m = Mesh("Parcel")
    m.box((2.2, 0.1, 1.2), (0, -0.08, 0), "charcoal", bevel=0.04)
    heart = [(math.sin(t) ** 3 * 0.45, 0.06, (13 * math.cos(t) - 5 * math.cos(2 * t) - 2 * math.cos(3 * t) - math.cos(4 * t)) / 16 * 0.45) for t in (k / 24 * math.tau for k in range(25))]
    # seen from the front (+Y), +X is on the viewer's left: so the heart goes at +X and the letters read from +X to -X
    m.sweep([(x + 0.55, y, z) for x, y, z in heart], 0.04, "magenta", segments=6)
    m.sweep([(-0.1, 0.06, -0.3), (-0.1, 0.06, 0.3), (-0.35, 0.06, -0.3), (-0.35, 0.06, 0.3)], 0.04, "neonblue", segments=6)  # N
    m.sweep([(-0.85, 0.06, 0.3), (-0.55, 0.06, 0.3), (-0.55, 0.06, -0.3), (-0.85, 0.06, -0.3)], 0.04, "neonblue", segments=6)  # C
    m.tube((0, -0.12, 0.6), (0, -0.12, 0.9), 0.02, "steel", segments=4)
    return _one(m, "special")


def trophy():
    m = Mesh("Parcel")
    m.box((0.7, 0.7, 0.25), (0, 0, -0.8), "darkbrown", bevel=0.04)
    m.lathe([(0, -0.67), (0.25, -0.67), (0.08, -0.5), (0.07, -0.15), (0.38, 0.25), (0.42, 0.55), (0, 0.55)], (0, 0, 0), "gold", segments=24)
    for sx in (-1, 1):
        m.sweep([(sx * 0.38, 0, 0.45), (sx * 0.6, 0, 0.35), (sx * 0.55, 0, 0.05), (sx * 0.25, 0, 0.0)], 0.04, "gold", segments=6)
    m.cyl(0.1, 0.03, (0, 0.38, 0.3), "red", rot=(90, 0, 0), segments=12, bevel=0)
    return _one(m, "special")


def microwave():
    m = Mesh("Parcel")
    m.box((1.8, 1.2, 1.05), (0, 0, 0), "white", bevel=0.08)
    m.box((1.15, 0.06, 0.8), (-0.25, 0.6, 0.0), "screen", bevel=0.03)
    m.box((0.35, 0.06, 0.25), (0.65, 0.6, 0.25), "neongreen", bevel=0.02)  # clock
    for k in range(4):
        m.cyl(0.06, 0.05, (0.65, 0.62, 0.0 - k * 0.12), "charcoal", rot=(90, 0, 0), segments=10, bevel=0)
    m.box((0.06, 0.08, 0.6), (0.38, 0.65, 0.0), "chrome", bevel=0.02)  # handle
    return _one(m, "special")


def typewriter():
    m = Mesh("Parcel")
    m.box((1.6, 1.2, 0.5), (0, 0, -0.35), "darkgreen", bevel=0.1)
    m.wedge((1.5, 0.6, 0.3), (0, 0.35, -0.05), "darkgreen")
    for row in range(3):
        for k in range(8 - row):
            m.cyl(0.06, 0.06, (-0.5 + k * 0.14 + row * 0.07, 0.55 - row * 0.17, -0.08 + row * 0.07), "cream", segments=10, bevel=0.01)
    m.cyl(0.14, 1.9, (0, -0.35, 0.15), "black", rot=(0, 90, 0), segments=16, bevel=0.02)  # platen
    m.box((1.0, 0.04, 0.6), (0, -0.4, 0.45), "white", rot=(15, 0, 0), bevel=0)  # paper
    m.cyl(0.08, 0.15, (-1.0, -0.35, 0.15), "chrome", rot=(0, 90, 0), segments=10, bevel=0.02)
    return _one(m, "special")


def gramophone():
    m = Mesh("Parcel")
    m.box((1.1, 1.1, 0.45), (0, 0, -0.75), "wood", bevel=0.05)
    m.cyl(0.48, 0.04, (0, 0, -0.5), "black", segments=24, bevel=0)  # record
    m.cyl(0.12, 0.05, (0, 0, -0.48), "red", segments=12, bevel=0)
    m.sweep([(0.4, -0.35, -0.45), (0.4, -0.35, -0.1), (0.3, -0.1, 0.15)], 0.05, "gold", segments=6)
    m.lathe([(0.05, 0), (0.12, 0.3), (0.3, 0.6), (0.62, 0.85), (0.6, 0.88), (0, 0.15)], (0.3, -0.1, 0.15), "gold", rot=(-50, 0, 20), segments=24)  # horn
    m.box((0.12, 0.08, 0.2), (0.55, 0.0, -0.6), "chrome", rot=(0, 90, 0), bevel=0.02)  # crank
    return _one(m, "special")


def camera():
    m = Mesh("Parcel")
    m.box((1.4, 0.7, 0.9), (0, 0, 0), "black", bevel=0.12)
    m.box((1.4, 0.72, 0.25), (0, 0, 0.3), "chrome", bevel=0.06)
    m.cyl(0.35, 0.45, (0, 0.5, -0.05), "charcoal", rot=(90, 0, 0), segments=24, bevel=0.04)
    m.cyl(0.26, 0.04, (0, 0.74, -0.05), "glass", rot=(90, 0, 0), segments=20, bevel=0)
    m.box((0.3, 0.3, 0.2), (0.4, 0, 0.55), "chrome", bevel=0.04)  # flash
    m.cyl(0.08, 0.08, (-0.45, 0, 0.5), "red", segments=12, bevel=0.02)  # shutter
    return _one(m, "special")


def drone():
    m = Mesh("Parcel")
    m.box((0.7, 0.7, 0.25), (0, 0, 0), "white", bevel=0.1)
    m.sphere(0.12, (0, 0.38, -0.1), "black", segments=10, rings=6)  # camera
    for k in range(4):
        a = k / 4 * math.tau + math.pi / 4
        x, y = math.cos(a) * 0.75, math.sin(a) * 0.75
        m.tube((x * 0.3, y * 0.3, 0), (x, y, 0.05), 0.05, "charcoal", segments=6)
        m.cyl(0.08, 0.12, (x, y, 0.1), "charcoal", segments=10, bevel=0)
        m.box((0.6, 0.06, 0.02), (x, y, 0.18), "black", rot=(0, 0, math.degrees(a) * 1.7), bevel=0)  # props
    m.sphere(0.04, (0.2, 0.36, 0.05), "neongreen", segments=6, rings=4)
    return _one(m, "special")


def keyboard():
    m = Mesh("Parcel")
    m.box((3.0, 0.9, 0.25), (0, 0, 0), "black", bevel=0.06)
    m.box((2.6, 0.45, 0.06), (0, 0.15, 0.13), "white", bevel=0.01)
    for k in range(18):
        if k % 7 not in (2, 6):
            m.box((0.08, 0.25, 0.05), (-1.22 + k * 0.144 + 0.07, 0.25, 0.18), "black", bevel=0)
    for k in range(3):
        m.cyl(0.05, 0.04, (-1.2 + k * 0.15, -0.28, 0.14), "chrome", segments=10, bevel=0)
    m.box((0.5, 0.05, 0.12), (0.9, -0.25, 0.14), "neonblue", bevel=0.01)
    return _one(m, "special")


def violin():
    m = Mesh("Parcel")
    m.sphere(0.38, (0, 0, -0.45), "orange", scale=(1, 0.3, 1.0))
    m.sphere(0.3, (0, 0, 0.15), "orange", scale=(1, 0.3, 1.0))
    m.box((0.32, 0.12, 0.35), (0, 0, -0.15), "orange", bevel=0.06)  # waist
    m.box((0.1, 0.06, 0.8), (0, 0.06, 0.7), "black", bevel=0.02)
    m.sphere(0.08, (0, 0.04, 1.15), "darkbrown", scale=(1, 1, 1.3), segments=10, rings=6)  # scroll
    for sx in (-1, 1):
        m.box((0.03, 0.02, 0.2), (sx * 0.12, 0.12, -0.15), "black", rot=(0, sx * 15, 0), bevel=0)  # f-holes
    m.tube((0.9, 0.15, -0.9), (-0.6, 0.15, 0.9), 0.015, "darkbrown", segments=4)  # bow
    return _one(m, "special")


def trumpet():
    m = Mesh("Parcel")
    m.tube((-0.9, 0, 0), (0.5, 0, 0), 0.06, "gold", segments=10)
    m.tube((-0.6, 0, -0.25), (0.3, 0, -0.25), 0.06, "gold", segments=10)
    m.sweep([(0.3, 0, -0.25), (0.45, 0, -0.18), (0.5, 0, 0)], 0.06, "gold", segments=8)
    m.lathe([(0.06, 0), (0.1, 0.25), (0.2, 0.45), (0.38, 0.55), (0.36, 0.57), (0, 0.1)], (0.5, 0, 0), "gold", rot=(0, 90, 0), segments=24)
    for k in range(3):
        m.cyl(0.06, 0.45, (-0.2 + k * 0.14, 0, -0.05), "gold", segments=10, bevel=0.02)  # valves
        m.cyl(0.07, 0.05, (-0.2 + k * 0.14, 0, 0.2), "chrome", segments=10, bevel=0)
    m.cyl(0.07, 0.12, (-0.95, 0, 0), "chrome", rot=(0, 90, 0), segments=10, r2=0.04, bevel=0)
    return _one(m, "special")


def accordion():
    m = Mesh("Parcel")
    for sx in (-1, 1):
        m.box((0.3, 0.8, 1.2), (sx * 0.7, 0, 0), "red", bevel=0.06)
    for k in range(9):
        m.box((0.1, 0.78, 1.18), (-0.45 + k * 0.11, 0, 0), "white" if k % 2 else "charcoal", bevel=0.02)  # bellows
    for k in range(8):
        m.cyl(0.05, 0.04, (0.86, -0.25 + (k % 4) * 0.17, 0.35 - (k // 4) * 0.3), "cream", rot=(0, 90, 0), segments=8, bevel=0)
    m.box((0.12, 0.6, 1.0), (-0.88, 0, 0), "white", bevel=0.03)  # keys
    return _one(m, "special")


def bean_bag():
    m = Mesh("Parcel")
    m.sphere(0.85, (0, 0, -0.25), "orange", scale=(1.1, 1.1, 0.7))
    m.sphere(0.55, (0, -0.3, 0.3), "orange", scale=(1.1, 0.8, 0.8))
    m.sphere(0.4, (0, 0.2, 0.0), "orange", scale=(1.3, 1, 0.4))  # the dent you sit in
    return _one(m, "special")


def armchair():
    m = Mesh("Parcel")
    m.box((1.8, 1.6, 0.55), (0, 0, -0.55), "teal", bevel=0.18)
    m.box((1.4, 1.2, 0.3), (0, 0.15, -0.15), "teal", bevel=0.14)  # cushion
    m.box((1.8, 0.4, 1.4), (0, -0.62, 0.1), "teal", bevel=0.18)  # back
    for sx in (-1, 1):
        m.box((0.32, 1.5, 0.8), (sx * 0.78, 0.05, -0.15), "teal", bevel=0.14)
        for sy in (-1, 1):
            m.cyl(0.07, 0.25, (sx * 0.75, sy * 0.65, -0.95), "darkbrown", segments=8, bevel=0)
    return _one(m, "special")


def bookshelf():
    m = Mesh("Parcel")
    # an open-fronted case from panels (a solid box would hide the books)
    m.box((1.8, 0.1, 3.0), (0, -0.35, 0), "darkbrown", bevel=0.02)  # back
    for sx in (-1, 1):
        m.box((0.1, 0.8, 3.0), (sx * 0.85, 0, 0), "wood", bevel=0.03)
    for z in (-1.45, 1.45):
        m.box((1.8, 0.8, 0.1), (0, 0, z), "wood", bevel=0.03)
    for k in range(4):
        z = -1.0 + k * 0.7
        m.box((1.62, 0.7, 0.08), (0, 0.06, z), "wood", bevel=0)
        x = -0.75
        for j in range(9 if k < 3 else 0):  # the top shelf is too close to the lid for books
            w = 0.1 + (j * 7 % 3) * 0.04
            h = 0.4 + (j * 5 % 4) * 0.05
            m.box((w, 0.5, h), (x + w / 2, 0.1, z + 0.04 + h / 2), ("red", "blue", "green", "yellow", "purple", "orange")[(j + k) % 6], bevel=0.01)
            x += w + 0.02
    return _one(m, "special")


def washing_machine():
    m = Mesh("Parcel")
    m.box((1.8, 1.7, 2.0), (0, 0, 0), "white", bevel=0.1)
    m.cyl(0.6, 0.1, (0, 0.85, -0.15), "chrome", rot=(90, 0, 0), segments=28, bevel=0.03)
    m.cyl(0.48, 0.12, (0, 0.87, -0.15), "glass", rot=(90, 0, 0), segments=28, bevel=0)
    m.sphere(0.35, (0.05, 0.6, -0.2), "skyblue", scale=(1, 0.4, 0.8))  # washing inside
    m.box((1.7, 0.06, 0.35), (0, 0.84, 0.75), "lightgrey", bevel=0.03)
    m.cyl(0.12, 0.06, (0.6, 0.88, 0.75), "charcoal", rot=(90, 0, 0), segments=14, bevel=0)
    m.box((0.4, 0.04, 0.15), (-0.4, 0.88, 0.75), "neonblue", bevel=0)
    return _one(m, "special")


def rocking_horse():
    m = Mesh("Parcel")
    arc = [(0, math.sin(a) * 1.3, -0.85 + (1 - math.cos(a)) * 0.6) for a in (-0.9 + k * 0.1 for k in range(19))]
    for sx in (-1, 1):
        m.sweep([(sx * 0.35, y, z) for _, y, z in arc], 0.06, "red", segments=6)  # rockers
        for sy in (-0.5, 0.5):
            m.tube((sx * 0.3, sy, -0.75), (sx * 0.15, sy, -0.1), 0.06, "white", segments=6)
    m.sphere(0.45, (0, 0, 0.1), "white", scale=(0.65, 1.4, 0.65))
    m.sweep([(0, 0.5, 0.2), (0, 0.75, 0.6)], 0.15, "white", segments=8)
    m.box((0.28, 0.65, 0.3), (0, 0.95, 0.65), "white", rot=(-25, 0, 0), bevel=0.1)
    for k in range(5):
        m.sphere(0.08, (0, 0.6 - k * 0.12, 0.62 - k * 0.08), "darkbrown", segments=6, rings=4)  # mane
    m.box((0.5, 0.45, 0.06), (0, -0.05, 0.38), "red", bevel=0.02)  # saddle
    return _one(m, "special")


def dollhouse():
    m = Mesh("Parcel")
    m.box((1.8, 1.1, 1.5), (0, 0, -0.4), "pink", bevel=0.04)
    for sy in (-1, 1):  # two roof slopes meeting at the ridge
        m.box((1.95, 0.82, 0.1), (0, sy * 0.3, 0.62), "red", rot=(-sy * 38, 0, 0), bevel=0.03)  # sloping down outward
    for sx in (-1, 1):  # triangular gable ends under the roof
        m.wedge((0.12, 0.5, 0.42), (sx * 0.9, 0.25, 0.56), "pink")  # slopes down toward the front...
        m.wedge((0.12, 0.5, 0.42), (sx * 0.9, -0.25, 0.56), "pink", rot=(0, 0, 180))  # ...and toward the back
    for x in (-0.5, 0.5):
        for z in (-0.6, 0.0):
            m.box((0.35, 0.06, 0.35), (x, 0.56, z), "skyblue", bevel=0.02)
            m.box((0.41, 0.05, 0.41), (x, 0.55, z), "white", bevel=0.01)
    m.box((0.3, 0.06, 0.5), (0, 0.56, -0.9), "darkbrown", bevel=0.02)
    return _one(m, "special")


def ice_cream_tub():
    m = Mesh("Parcel")
    m.cyl(0.75, 1.1, (0, 0, -0.2), "white", segments=24, r2=0.65, bevel=0.05)
    m.cyl(0.77, 0.25, (0, 0, -0.2), "pink", segments=24, bevel=0)  # label band
    for k, c in enumerate(("pink", "cream", "darkbrown")):
        a = k / 3 * math.tau
        m.sphere(0.35, (math.cos(a) * 0.28, math.sin(a) * 0.28, 0.45), c)  # scoops
    m.sphere(0.12, (0, 0, 0.85), "red", segments=10, rings=6)  # cherry
    m.cyl(0.04, 0.6, (0.4, 0.2, 0.7), "cream", rot=(20, 15, 0), segments=6, bevel=0)  # wafer
    return _one(m, "special")


def frozen_turkey():
    m = Mesh("Parcel")
    m.sphere(0.65, (0, 0, -0.1), "tan", scale=(1.2, 1, 0.75))
    for sx in (-1, 1):
        m.sphere(0.25, (sx * 0.5, 0.5, 0.05), "tan", scale=(0.8, 1.5, 0.8), rot=(25, 0, sx * 25))  # drumsticks
        m.sphere(0.09, (sx * 0.62, 0.9, 0.15), "white", segments=8, rings=5)
    for k in range(9):  # frost
        a = k * 0.7
        m.sphere(0.07, (math.cos(a) * 0.6, math.sin(a) * 0.5, 0.25 + (k % 3) * 0.05), "white", scale=(1, 1, 0.4), segments=6, rings=4)
    m.box((0.5, 0.05, 0.3), (0, 0.72, -0.25), "skyblue", bevel=0.02)  # label
    return _one(m, "special")


# ---------------------------------------------------------------------------- batch 4: special (B)


def lobster():
    m = Mesh("Parcel")
    m.box((1.3, 1.0, 0.5), (0, 0, -0.65), "white", bevel=0.08)  # ice box
    for k in range(8):
        m.box((0.2, 0.2, 0.15), (-0.45 + (k % 4) * 0.3, -0.2 + (k // 4) * 0.4, -0.35), "glass", rot=(0, 0, k * 20), bevel=0.04)  # ice
    m.sphere(0.25, (0, 0, -0.1), "red", scale=(1, 2.0, 0.7))
    for k in range(3):
        m.sphere(0.2, (0, -0.4 - k * 0.15, -0.12), "red", scale=(1 - k * 0.2, 0.6, 0.55))
    for sx in (-1, 1):
        m.sweep([(sx * 0.15, 0.35, -0.1), (sx * 0.4, 0.55, 0.0), (sx * 0.38, 0.75, 0.05)], 0.06, "red", segments=6)
        m.sphere(0.15, (sx * 0.4, 0.85, 0.05), "red", scale=(0.8, 1.3, 0.6))  # claws
        m.sphere(0.04, (sx * 0.08, 0.5, 0.0), "black", segments=6, rings=4)
        m.tube((sx * 0.05, 0.5, 0.0), (sx * 0.25, 1.1, 0.25), 0.015, "red", segments=4)  # antennae
    return _one(m, "special")


def cheese_wheel():
    m = Mesh("Parcel")
    m.cyl(0.9, 0.6, (0, 0, 0), "yellow", segments=28, bevel=0.06)
    m.cyl(0.92, 0.5, (0, 0, 0), "orange", segments=28, bevel=0)  # rind
    for k in range(6):
        a = k * 1.1
        m.sphere(0.08, (math.cos(a) * 0.5, math.sin(a) * 0.5, 0.29), "tan", scale=(1, 1, 0.3), segments=8, rings=4)  # holes
    m.box((0.5, 0.05, 0.3), (0, 0.9, 0), "red", bevel=0.02)  # label
    return _one(m, "special")


def balloons():
    m = Mesh("Parcel")
    for k, (x, y, z, c) in enumerate(((0, 0, 0.9, "red"), (-0.45, 0.1, 0.55, "blue"), (0.45, -0.05, 0.6, "yellow"), (0.1, 0.4, 0.4, "lime"), (-0.15, -0.4, 0.45, "pink"))):
        m.sphere(0.35, (x, y, z), c, scale=(1, 1, 1.2), segments=16, rings=10)
        m.tube((x * 0.9, y * 0.9, z - 0.45), (0, 0, -1.1), 0.01, "white", segments=3)
    m.box((0.35, 0.35, 0.25), (0, 0, -1.15), "gold", bevel=0.05)  # weight
    return _one(m, "special")


def pinata():
    m = Mesh("Parcel")
    m.sphere(0.45, (0, 0, 0), "pink", scale=(1.6, 0.8, 0.9))  # donkey body
    for k in range(5):  # paper fringe: thin coloured layers hugging the body
        m.sphere(0.46, (0, 0, -0.3 + k * 0.15), ("yellow", "teal", "orange", "purple", "lime")[k], scale=(1.62, 0.82, 0.1))
    for sx in (-1, 1):
        for sy in (-1, 1):
            m.cyl(0.1, 0.5, (sx * 0.45, sy * 0.2, -0.6), "yellow", segments=8, bevel=0.02)
    m.sweep([(0.65, 0, 0.2), (0.85, 0, 0.6)], 0.15, "pink", segments=8)
    m.box((0.3, 0.3, 0.45), (0.95, 0, 0.75), "pink", rot=(0, -30, 0), bevel=0.08)
    for sy in (-1, 1):
        m.cyl(0.06, 0.3, (0.9, sy * 0.1, 1.05), "purple", segments=6, r2=0.02, bevel=0)
    return _one(m, "special")


def kite():
    m = Mesh("Parcel")
    m.prism([(0, 1.2), (0.7, 0.2), (0, -1.2), (-0.7, 0.2)], 0.03, "red", thickness=0.04)
    m.prism([(0, 1.2), (0.7, 0.2), (0, 0.2)], 0.035, "yellow", thickness=0.01)
    m.prism([(0, -1.2), (-0.7, 0.2), (0, 0.2)], 0.035, "yellow", thickness=0.01)
    m.tube((0, -1.2, 0.04), (0, 1.2, 0.04), 0.02, "wood", segments=4)
    m.tube((-0.7, 0.2, 0.04), (0.7, 0.2, 0.04), 0.02, "wood", segments=4)
    tail = [(math.sin(k * 0.8) * 0.15, -1.2 - k * 0.2, 0) for k in range(8)]
    m.sweep(tail, 0.01, "white", segments=3)
    for k in (2, 4, 6):
        m.box((0.18, 0.06, 0.02), tail[k], "blue", rot=(0, 0, 45), bevel=0)
    return _one(m, "special")


def snow_globe():
    m = Mesh("Parcel")
    m.cyl(0.55, 0.45, (0, 0, -0.55), "darkbrown", segments=24, r2=0.45, bevel=0.05)
    m.sphere(0.62, (0, 0, 0.25), "glass", segments=24, rings=14)
    m.cyl(0.5, 0.06, (0, 0, -0.3), "white", segments=24, bevel=0)  # snow floor
    m.cyl(0.14, 0.45, (0, 0, 0.0), "darkgreen", segments=12, r2=0.01, bevel=0)  # little tree
    m.box((0.2, 0.2, 0.18), (0.25, 0.1, -0.18), "red", bevel=0.03)  # little house
    for k in range(10):
        a = k * 2.1
        m.sphere(0.03, (math.cos(a) * 0.35, math.sin(a) * 0.3, 0.1 + (k % 4) * 0.12), "white", segments=6, rings=4)
    return _one(m, "special")


def model_ship():
    m = Mesh("Parcel")
    m.box((0.8, 2.4, 0.45), (0, 0, -0.6), "brown", bevel=0.15)
    m.box((0.82, 0.6, 0.35), (0, -0.9, -0.25), "brown", bevel=0.06)  # stern deck
    for y, h in ((-0.5, 1.6), (0.4, 1.9)):
        m.tube((0, y, -0.4), (0, y, -0.4 + h), 0.035, "darkbrown", segments=6)
        for k in range(2):
            m.box((0.9 - k * 0.2, 0.03, 0.45), (0, y + 0.03, 0.1 + k * 0.55 + (0.3 if h > 1.7 else 0)), "cream", bevel=0.02)  # sails
    m.box((0.9, 0.2, 0.15), (0, 0, -0.95), "wood", bevel=0.03)  # stand
    m.tube((0, 1.2, -0.4), (0, 1.6, -0.2), 0.03, "darkbrown", segments=5)  # bowsprit
    return _one(m, "special")


def robot_toy():
    m = Mesh("Parcel")
    m.box((0.7, 0.5, 0.75), (0, 0, -0.1), "red", bevel=0.08)
    m.box((0.5, 0.45, 0.45), (0, 0, 0.55), "lightgrey", bevel=0.08)
    for sx in (-1, 1):
        m.sphere(0.07, (sx * 0.12, 0.23, 0.6), "yellow", segments=8, rings=5)
        m.box((0.15, 0.2, 0.55), (sx * 0.47, 0, -0.05), "lightgrey", bevel=0.05)
        m.box((0.2, 0.25, 0.45), (sx * 0.18, 0, -0.75), "blue", bevel=0.05)
    m.box((0.3, 0.05, 0.08), (0, 0.23, 0.42), "black", bevel=0.01)
    m.box((0.3, 0.05, 0.2), (0, 0.26, -0.05), "yellow", bevel=0.02)  # chest panel
    m.cyl(0.04, 0.2, (0, 0, 0.88), "chrome", segments=6, bevel=0)
    m.sphere(0.06, (0, 0, 1.0), "red", segments=8, rings=5)
    m.cyl(0.05, 0.12, (-0.4, -0.25, -0.05), "chrome", rot=(90, 0, 0), segments=8, bevel=0)  # wind-up key
    return _one(m, "special")


def dino_plush():
    m = Mesh("Parcel")
    m.sphere(0.5, (0, 0, -0.3), "green", scale=(0.9, 1.2, 0.9))
    m.sphere(0.35, (0, 0.45, 0.3), "green", scale=(0.9, 1.2, 0.85))
    m.sphere(0.3, (0, 0.25, -0.35), "lime", scale=(0.8, 0.6, 0.8))  # belly
    for sx in (-1, 1):
        m.sphere(0.06, (sx * 0.15, 0.8, 0.42), "black", segments=6, rings=4)
        m.sphere(0.13, (sx * 0.4, 0.15, -0.75), "green", scale=(1, 1.3, 0.6))  # feet
        m.sphere(0.1, (sx * 0.4, 0.4, -0.15), "green", scale=(0.8, 1, 1.4))  # tiny arms
    for k in range(5):
        m.cyl(0.1, 0.18, (0, -0.2 + k * 0.17, 0.25 - abs(k - 2) * 0.07 + 0.1), "yellow", segments=4, r2=0.01, bevel=0)  # spikes
    m.sweep([(0, -0.5, -0.4), (0, -0.85, -0.55), (0, -1.05, -0.7)], 0.13, "green", segments=8)  # tail
    return _one(m, "special")


def hamster_cage():
    m = Mesh("Parcel")
    m.box((1.4, 1.0, 0.25), (0, 0, -0.55), "blue", bevel=0.05)
    m.box((1.38, 0.98, 0.1), (0, 0, -0.4), "cream", bevel=0)  # bedding
    for k in range(9):
        for side in (-1, 1):
            m.tube((-0.65 + k * 0.16, side * 0.48, -0.4), (-0.65 + k * 0.16, side * 0.48, 0.45), 0.012, "chrome", segments=4)
    for k in range(6):
        for side in (-1, 1):
            m.tube((side * 0.68, -0.45 + k * 0.18, -0.4), (side * 0.68, -0.45 + k * 0.18, 0.45), 0.012, "chrome", segments=4)
    m.box((1.4, 1.0, 0.06), (0, 0, 0.47), "chrome", bevel=0.02)
    m.tire(0.3, 0.1, (0.35, 0, -0.05), "yellow", "yellow", segments=16)  # wheel
    m.sphere(0.16, (-0.3, 0.1, -0.25), "orange", scale=(1.3, 1, 0.9))  # hamster
    m.sphere(0.03, (-0.12, 0.15, -0.2), "black", segments=6, rings=4)
    return _one(m, "special")


def puppy_basket():
    m = Mesh("Parcel")
    m.cyl(0.8, 0.5, (0, 0, -0.5), "wood", segments=24, bevel=0.06)
    m.cyl(0.7, 0.45, (0, 0, -0.42), "red", segments=24, bevel=0.1)  # blanket
    arc = [(math.cos(a) * 0.75, 0, -0.25 + math.sin(a) * 0.65) for a in (k / 16 * math.pi for k in range(17))]
    m.sweep(arc, 0.05, "wood", segments=6)  # handle
    m.sphere(0.35, (0, 0.1, -0.05), "tan", scale=(1, 1.2, 0.8))  # puppy
    m.sphere(0.25, (0, 0.35, 0.25), "tan")
    m.sphere(0.1, (0, 0.55, 0.2), "cream", scale=(1, 1, 0.8))
    m.sphere(0.04, (0, 0.63, 0.24), "black", segments=6, rings=4)
    for sx in (-1, 1):
        m.sphere(0.04, (sx * 0.09, 0.53, 0.33), "black", segments=6, rings=4)
        m.sphere(0.12, (sx * 0.22, 0.3, 0.32), "brown", scale=(0.5, 0.8, 1.3), rot=(0, sx * 30, 0))  # floppy ears
    return _one(m, "special")


def kitten_box():
    m = Mesh("Parcel")
    m.box((1.2, 1.0, 0.8), (0, 0, -0.4), "cardboard", bevel=0.04)
    for sx in (-1, 1):
        m.box((0.6, 1.0, 0.04), (sx * 0.85, 0, 0.0), "cardboard", rot=(0, sx * 30, 0), bevel=0.01)  # open flaps
    for k, (x, c) in enumerate(((-0.25, "orange"), (0.25, "charcoal"))):
        m.sphere(0.22, (x, 0.1, 0.1), c)
        for sx in (-1, 1):
            m.cyl(0.07, 0.14, (x + sx * 0.12, 0.1, 0.32), c, segments=4, r2=0.01, bevel=0)  # ears
            m.sphere(0.035, (x + sx * 0.07, 0.3, 0.15), "neongreen" if k else "lime", segments=6, rings=4)
    m.box((0.45, 0.04, 0.2), (0, 0.51, -0.45), "white", bevel=0.01)  # "kittens" label
    m.cyl(0.05, 0.04, (-0.45, 0.51, -0.2), "black", rot=(90, 0, 0), segments=8, bevel=0)  # air holes
    m.cyl(0.05, 0.04, (0.45, 0.51, -0.2), "black", rot=(90, 0, 0), segments=8, bevel=0)
    return _one(m, "special")


def birdcage():
    m = Mesh("Parcel")
    m.cyl(0.55, 0.1, (0, 0, -0.9), "gold", segments=24, bevel=0.02)
    for k in range(16):
        a = k / 16 * math.tau
        pts = [(math.cos(a) * 0.5 * math.sin(t), math.sin(a) * 0.5 * math.sin(t), 0.6 * math.cos(t) - 0.2) for t in (j / 10 * math.pi * 0.62 + math.pi * 0.38 for j in range(11))]
        m.sweep([(math.cos(a) * 0.5, math.sin(a) * 0.5, -0.85)] + pts[::-1][:1] + [(math.cos(a) * 0.5, math.sin(a) * 0.5, 0.05)] + [(math.cos(a) * 0.2, math.sin(a) * 0.2, 0.55), (0, 0, 0.62)], 0.012, "gold", segments=4)
    m.sphere(0.07, (0, 0, 0.7), "gold", segments=8, rings=5)
    m.tube((-0.3, 0, -0.35), (0.3, 0, -0.35), 0.02, "wood", segments=5)  # perch
    m.sphere(0.13, (0, 0, -0.2), "yellow", scale=(0.9, 1, 1.2))  # canary
    m.sphere(0.03, (0, 0.12, -0.12), "orange", segments=6, rings=4)
    return _one(m, "special")


def cactus():
    m = Mesh("Parcel")
    m.cyl(0.45, 0.5, (0, 0, -0.8), "orange", segments=20, r2=0.35, bevel=0.05)  # pot
    m.cyl(0.4, 0.05, (0, 0, -0.55), "darkbrown", segments=20, bevel=0)
    m.sphere(0.25, (0, 0, 0.1), "green", scale=(1, 1, 3.0), segments=12, rings=10)
    for sx, z in ((-1, 0.1), (1, 0.35)):
        m.sweep([(sx * 0.2, 0, z), (sx * 0.45, 0, z), (sx * 0.45, 0, z + 0.35)], 0.11, "green", segments=8)
        m.sphere(0.11, (sx * 0.45, 0, z + 0.36), "green", segments=8, rings=6)
    m.sphere(0.1, (0, 0, 0.85), "pink", scale=(1.2, 1.2, 0.6), segments=10, rings=6)  # flower
    return _one(m, "special")


def coffee_machine():
    m = Mesh("Parcel")
    m.box((1.1, 0.9, 1.6), (0, -0.1, 0), "chrome", bevel=0.08)
    m.box((0.8, 0.5, 0.25), (0, 0.35, -0.7), "black", bevel=0.03)  # drip tray
    m.box((0.6, 0.35, 0.2), (0, 0.3, 0.25), "black", bevel=0.04)  # group head
    m.lathe([(0, 0), (0.15, 0), (0.17, 0.22), (0, 0.22)], (0, 0.38, -0.57), "white", segments=16)  # cup
    for k, c in enumerate(("red", "neongreen")):
        m.cyl(0.06, 0.05, (-0.25 + k * 0.5, 0.36, 0.6), c, rot=(90, 0, 0), segments=10, bevel=0)
    m.cyl(0.15, 0.06, (0, 0.36, 0.6), "white", rot=(90, 0, 0), segments=16, bevel=0)  # gauge
    m.tube((0.5, 0.25, 0.2), (0.6, 0.35, -0.3), 0.025, "chrome", segments=6)  # steam wand
    return _one(m, "special")


def amp():
    m = Mesh("Parcel")
    m.box((1.5, 0.8, 1.2), (0, 0, 0), "black", bevel=0.06)
    m.box((1.35, 0.05, 0.8), (0, 0.4, -0.12), "charcoal", bevel=0.02)  # grille
    m.cyl(0.33, 0.04, (0, 0.43, -0.12), "black", rot=(90, 0, 0), segments=20, bevel=0)
    m.box((1.35, 0.05, 0.22), (0, 0.4, 0.45), "gold", bevel=0.02)  # control panel
    for k in range(6):
        m.cyl(0.05, 0.08, (-0.5 + k * 0.2, 0.45, 0.45), "black", rot=(90, 0, 0), segments=10, bevel=0)
    m.box((0.6, 0.1, 0.06), (0, 0, 0.64), "black", bevel=0.02)  # handle
    return _one(m, "special")


def tennis_racket():
    m = Mesh("Parcel")
    ring = [(math.cos(a) * 0.48, 0, 0.45 + math.sin(a) * 0.62) for a in (k / 24 * math.tau for k in range(25))]
    m.sweep(ring, 0.05, "red", segments=6)
    for k in range(-3, 4):
        m.tube((k * 0.12, 0, 0.45 - 0.58 * math.sqrt(1 - (k * 0.12 / 0.48) ** 2)), (k * 0.12, 0, 0.45 + 0.58 * math.sqrt(1 - (k * 0.12 / 0.48) ** 2)), 0.008, "white", segments=3)
        z = 0.45 + k * 0.15
        hw = 0.45 * math.sqrt(max(0, 1 - ((z - 0.45) / 0.6) ** 2))
        m.tube((-hw, 0, z), (hw, 0, z), 0.008, "white", segments=3)
    m.cyl(0.06, 0.9, (0, 0, -0.55), "black", segments=8, bevel=0.02)  # handle
    m.sphere(0.16, (0.55, 0.1, -0.8), "lime", segments=12, rings=8)  # a ball
    return _one(m, "special")


def golf_bag():
    m = Mesh("Parcel")
    m.cyl(0.38, 2.0, (0, 0, -0.1), "navy", segments=18, bevel=0.05)
    m.cyl(0.4, 0.15, (0, 0, 0.85), "white", segments=18, bevel=0.03)
    m.box((0.3, 0.2, 0.8), (0, 0.38, -0.3), "white", bevel=0.06)  # pocket
    for k, c in enumerate(("chrome", "chrome", "wood", "chrome")):
        a = k * 1.6
        x, y = math.cos(a) * 0.18, math.sin(a) * 0.18
        m.tube((x, y, 0.8), (x * 1.3, y * 1.3, 1.45), 0.02, "steel", segments=4)
        m.box((0.22, 0.08, 0.1), (x * 1.3 + 0.08, y * 1.3, 1.48), c, bevel=0.02)
    m.box((0.08, 0.06, 1.0), (0, -0.4, 0.2), "black", rot=(0, 15, 0), bevel=0.02)  # strap
    return _one(m, "special")


def snowboard():
    m = Mesh("Parcel")
    m.box((0.8, 4.0, 0.08), (0, 0, 0), "lime", bevel=0.03)
    for sy in (-2.0, 2.0):
        m.cyl(0.4, 0.08, (0, sy, 0.03), "lime", segments=16, bevel=0.02)
    m.box((0.82, 1.2, 0.01), (0, 0, 0.045), "black", bevel=0)  # graphic
    for sy in (-0.6, 0.6):
        m.box((0.55, 0.4, 0.25), (0, sy, 0.17), "black", bevel=0.05)  # bindings
        m.box((0.6, 0.08, 0.15), (0, sy, 0.35), "red", bevel=0.03)
    return _one(m, "special")


def rollerskates():
    m = Mesh("Parcel")
    for sx in (-0.4, 0.4):
        m.box((0.45, 0.9, 0.35), (sx, 0, -0.2), "pink", bevel=0.12)
        m.box((0.42, 0.45, 0.55), (sx, -0.2, 0.2), "pink", bevel=0.12)
        m.box((0.47, 0.92, 0.08), (sx, 0, -0.4), "white", bevel=0.02)
        for sy in (-0.3, 0.3):
            for wx in (-0.17, 0.17):
                m.cyl(0.11, 0.08, (sx + wx, sy, -0.52), "yellow", rot=(0, 90, 0), segments=12, bevel=0.02)
        m.sphere(0.08, (sx, 0.48, -0.45), "red", segments=8, rings=5)  # toe stop
        for k in range(3):
            m.box((0.44, 0.03, 0.03), (sx, -0.05, 0.05 + k * 0.12), "white", bevel=0)  # laces
    return _one(m, "special")


def mirror():
    m = Mesh("Parcel")
    m.box((1.4, 0.15, 2.4), (0, 0, 0), "gold", bevel=0.08)
    m.box((1.15, 0.05, 2.15), (0, 0.07, 0), "chrome", bevel=0.02)
    for (x, z) in ((-0.7, 1.2), (0.7, 1.2), (-0.7, -1.2), (0.7, -1.2)):
        m.sphere(0.12, (x, 0.05, z), "gold", segments=10, rings=6)
    m.box((0.5, 0.04, 0.5), (0.3, 0.1, 0.5), "white", rot=(0, 30, 0), bevel=0)  # glint
    return _one(m, "special")


def painting():
    m = Mesh("Parcel")
    m.box((2.4, 0.15, 1.8), (0, 0, 0), "gold", bevel=0.08)
    m.box((2.1, 0.05, 1.5), (0, 0.06, 0), "skyblue", bevel=0)
    m.box((2.1, 0.05, 0.5), (0, 0.07, -0.5), "green", bevel=0)  # hills
    m.sphere(0.4, (-0.5, 0.06, -0.35), "darkgreen", scale=(1.4, 0.1, 0.8))
    m.sphere(0.2, (0.6, 0.08, 0.45), "yellow", scale=(1, 0.1, 1))  # sun
    m.box((0.5, 0.03, 0.1), (0, 0.09, -0.85), "black", bevel=0)  # plaque
    return _one(m, "special")


def bust():
    m = Mesh("Parcel")
    m.box((0.8, 0.8, 0.3), (0, 0, -1.0), "stone", bevel=0.05)
    m.sphere(0.55, (0, 0, -0.45), "white", scale=(1.2, 0.7, 0.6))  # shoulders
    m.cyl(0.18, 0.35, (0, 0, -0.05), "white", segments=12, bevel=0)
    m.sphere(0.32, (0, 0.03, 0.35), "white", scale=(0.85, 0.95, 1.2))
    m.sphere(0.09, (0, 0.34, 0.33), "white", scale=(0.6, 1, 1.2), segments=8, rings=5)  # nose
    for k in range(8):  # laurel curls
        a = k / 8 * math.tau
        m.sphere(0.08, (math.cos(a) * 0.27, math.sin(a) * 0.29, 0.62), "white", segments=6, rings=4)
    return _one(m, "special")


def chess_set():
    m = Mesh("Parcel")
    m.box((1.8, 1.8, 0.15), (0, 0, -0.4), "darkbrown", bevel=0.04)
    for i in range(8):
        for j in range(8):
            if (i + j) % 2:
                m.box((0.2, 0.2, 0.02), (-0.7 + i * 0.2, -0.7 + j * 0.2, -0.32), "cream", bevel=0)
    for k in range(5):
        for side, c, y in ((1, "white", -0.7), (-1, "black", 0.7)):
            x = -0.7 + k * 0.35
            m.cyl(0.07, 0.15, (x, y, -0.22), c, segments=10, bevel=0.02)
            m.sphere(0.06, (x, y, -0.1 + (0.08 if k == 2 else 0)), c, segments=8, rings=5)
    m.cyl(0.08, 0.35, (0.0, 0.0, -0.13), "white", segments=10, bevel=0.02)  # the king, mid-game
    m.box((0.16, 0.04, 0.04), (0, 0, 0.12), "white", bevel=0)
    return _one(m, "special")


def easel():
    m = Mesh("Parcel")
    for sx in (-1, 1):
        m.tube((sx * 0.6, 0.3, -1.3), (sx * 0.15, 0, 1.2), 0.05, "wood", segments=6)
    m.tube((0, -0.5, -1.3), (0, 0, 1.1), 0.05, "wood", segments=6)
    m.box((1.1, 0.1, 0.06), (0, 0.18, -0.25), "wood", bevel=0.02)  # ledge
    m.box((1.0, 0.06, 1.1), (0, 0.18, 0.35), "white", rot=(-8, 0, 0), bevel=0.02)  # canvas
    for k, c in enumerate(("red", "blue", "yellow")):
        m.sphere(0.1, (-0.25 + k * 0.25, 0.23, 0.4 + (k % 2) * 0.15), c, scale=(1.5, 0.2, 1), segments=8, rings=5)  # paint
    return _one(m, "special")


def robovac():
    m = Mesh("Parcel")
    m.cyl(0.8, 0.25, (0, 0, 0), "charcoal", segments=28, bevel=0.08)
    m.cyl(0.6, 0.05, (0, 0, 0.13), "black", segments=28, bevel=0)
    m.cyl(0.18, 0.1, (0, 0.3, 0.15), "chrome", segments=16, bevel=0.03)  # laser tower
    m.sphere(0.04, (0.2, 0.55, 0.15), "neongreen", segments=6, rings=4)
    m.box((0.9, 0.06, 0.12), (0, 0.78, -0.02), "steel", bevel=0.02)  # bumper
    for sx in (-1, 1):
        m.box((0.3, 0.06, 0.02), (sx * 0.55, 0.55, -0.12), "white", rot=(0, 0, sx * 30), bevel=0)  # brushes
    return _one(m, "special")


def ukulele():
    m = Mesh("Parcel")
    m.sphere(0.36, (0, 0, -0.35), "tan", scale=(1, 0.25, 1))
    m.sphere(0.28, (0, 0, 0.08), "tan", scale=(1, 0.25, 1))
    m.cyl(0.1, 0.04, (0, 0.09, -0.15), "black", rot=(90, 0, 0), segments=12, bevel=0)
    m.box((0.13, 0.06, 0.8), (0, 0.03, 0.65), "darkbrown", bevel=0.02)
    m.box((0.2, 0.08, 0.22), (0, 0.03, 1.13), "darkbrown", bevel=0.03)
    for k in range(4):
        m.tube((-0.04 + k * 0.027, 0.09, -0.45), (-0.04 + k * 0.027, 0.07, 1.05), 0.005, "white", segments=3)
    m.box((0.28, 0.04, 0.06), (0, 0.1, -0.45), "black", bevel=0.01)
    for k in range(4):
        m.sphere(0.06, (0.15 * (1 if k < 2 else -1), 0.0, 1.06 + (k % 2) * 0.1), "pink", segments=8, rings=5)  # flower decal
    return _one(m, "special")


# ---------------------------------------------------------------------------- batch 5: everyday (A)


def mug():
    m = Mesh("Parcel")
    m.cyl(0.45, 0.95, (0, 0, 0), "red", segments=24, bevel=0.05)
    m.cyl(0.38, 0.03, (0, 0, 0.485), "darkbrown", segments=24, bevel=0)  # coffee (just above the rim: coplanar faces render black)
    handle = [(0.45 + math.sin(a) * 0.28, 0, math.cos(a) * 0.28) for a in (k / 12 * math.pi for k in range(13))]
    m.sweep(handle, 0.06, "red", segments=6)
    m.cyl(0.47, 0.18, (0, 0, -0.05), "white", segments=24, bevel=0)  # stripe
    return _one(m, "everyday")


def books():
    m = Mesh("Parcel")
    for k, (c, w, rot) in enumerate((("blue", 1.5, 0), ("red", 1.4, 6), ("green", 1.55, -4), ("yellow", 1.35, 9))):
        m.box((w, 1.05, 0.25), (0, 0, -0.4 + k * 0.27), c, rot=(0, 0, rot), bevel=0.04)
        m.box((w - 0.06, 1.0, 0.2), (0.04, 0, -0.4 + k * 0.27), "cream", rot=(0, 0, rot), bevel=0.01)  # pages
    return _one(m, "everyday")


def plant_pot():
    m = Mesh("Parcel")
    m.cyl(0.5, 0.65, (0, 0, -0.5), "orange", segments=20, r2=0.38, rot=(180, 0, 0), bevel=0.05)
    m.cyl(0.52, 0.12, (0, 0, -0.16), "orange", segments=20, bevel=0.03)
    m.cyl(0.46, 0.04, (0, 0, -0.1), "darkbrown", segments=20, bevel=0)
    for k in range(6):
        a = k / 6 * math.tau
        m.sphere(0.2, (math.cos(a) * 0.2, math.sin(a) * 0.2, 0.25 + (k % 2) * 0.15), "green", scale=(0.5, 1.2, 1.6), rot=(0, 0, math.degrees(a)), segments=10, rings=6)
    return _one(m, "everyday")


def desk_lamp():
    m = Mesh("Parcel")
    m.cyl(0.45, 0.1, (0, 0, -0.8), "charcoal", segments=20, bevel=0.03)
    m.tube((0, 0, -0.75), (0.2, 0, 0.1), 0.04, "charcoal", segments=6)
    m.tube((0.2, 0, 0.1), (-0.25, 0, 0.6), 0.04, "charcoal", segments=6)
    m.sphere(0.06, (0.2, 0, 0.1), "chrome", segments=8, rings=5)
    m.cyl(0.32, 0.4, (-0.4, 0, 0.45), "yellow", rot=(0, -60, 0), segments=18, r2=0.12, bevel=0.03)
    m.sphere(0.1, (-0.55, 0, 0.35), "headlight", segments=10, rings=6)
    return _one(m, "everyday")


def shoe_box():
    m = Mesh("Parcel")
    m.box((1.6, 0.95, 0.55), (0, 0, -0.08), "orange", bevel=0.03)
    m.box((1.66, 1.0, 0.2), (0, 0, 0.25), "orange", bevel=0.03)  # lid
    m.box((0.5, 0.02, 0.15), (0, 0.51, 0.25), "white", bevel=0)  # logo swoosh-ish
    return _one(m, "everyday")


def football():
    m = Mesh("Parcel")
    m.sphere(0.55, (0, 0, 0), "white", segments=14, rings=10)  # faceted, like panels
    for k in range(6):
        a = k / 6 * math.tau
        m.sphere(0.14, (math.cos(a) * 0.43, math.sin(a) * 0.43, 0.27 - (k % 2) * 0.5), "black", scale=(1, 1, 0.4), segments=5, rings=3)
    m.sphere(0.14, (0, 0, 0.53), "black", scale=(1, 1, 0.3), segments=5, rings=3)
    return _one(m, "everyday")


def basketball():
    m = Mesh("Parcel")
    m.sphere(0.6, (0, 0, 0), "orange", segments=22, rings=14)
    for rot in ((0, 0, 0), (90, 0, 0), (0, 90, 0)):
        ring = [(math.cos(a) * 0.605, math.sin(a) * 0.605, 0) for a in (k / 28 * math.tau for k in range(29))]
        if rot[0]:
            ring = [(x, 0, y) for x, y, _ in ring]
        if rot[1]:
            ring = [(0, x, y) for x, y, _ in ring]
        m.sweep(ring, 0.018, "black", segments=4)
    return _one(m, "everyday")


def toaster():
    m = Mesh("Parcel")
    m.box((1.2, 0.75, 0.8), (0, 0, -0.1), "chrome", bevel=0.18)
    for sx in (-1, 1):
        m.box((0.4, 0.12, 0.05), (sx * 0.25, 0, 0.31), "black", bevel=0.01)
        m.box((0.36, 0.08, 0.3), (sx * 0.25, 0, 0.4), "tan", bevel=0.04)  # toast popping up
    m.box((0.12, 0.08, 0.06), (0.62, 0.1, 0.0), "black", bevel=0.02)  # lever
    m.cyl(0.06, 0.04, (0.4, 0.39, -0.25), "red", rot=(90, 0, 0), segments=10, bevel=0)
    return _one(m, "everyday")


def kettle():
    m = Mesh("Parcel")
    m.lathe([(0, -0.5), (0.5, -0.5), (0.55, -0.2), (0.48, 0.25), (0.3, 0.45), (0, 0.45)], (0, 0, 0), "white", segments=24)
    m.sweep([(0.4, 0, -0.1), (0.7, 0, 0.05), (0.85, 0, 0.3)], 0.07, "white", segments=6)  # spout
    m.sweep([(-0.3, 0, 0.4), (-0.15, 0, 0.75), (0.2, 0, 0.75), (0.32, 0, 0.42)], 0.06, "charcoal", segments=6)
    m.cyl(0.55, 0.08, (0, 0, -0.52), "charcoal", segments=24, bevel=0.02)
    m.sphere(0.05, (0.1, 0.5, -0.35), "neonblue", segments=6, rings=4)
    return _one(m, "everyday")


def teapot():
    m = Mesh("Parcel")
    m.sphere(0.55, (0, 0, -0.1), "white", scale=(1, 1, 0.8))
    m.cyl(0.25, 0.1, (0, 0, 0.32), "white", segments=16, bevel=0.03)
    m.sphere(0.07, (0, 0, 0.42), "blue", segments=8, rings=5)
    m.sweep([(0.45, 0, -0.15), (0.7, 0, 0.0), (0.85, 0, 0.2)], 0.07, "white", segments=6)
    m.sweep([(-0.45, 0, 0.1), (-0.75, 0, 0.0), (-0.72, 0, -0.3), (-0.45, 0, -0.3)], 0.05, "white", segments=6)
    for k in range(5):
        a = k / 5 * math.tau
        m.sphere(0.08, (math.cos(a) * 0.5, math.sin(a) * 0.5, -0.05), "blue", scale=(1, 1, 0.5), segments=6, rings=4)  # flower pattern
    return _one(m, "everyday")


def clock():
    m = Mesh("Parcel")
    m.cyl(0.7, 0.18, (0, 0, 0), "red", rot=(90, 0, 0), segments=28, bevel=0.06)
    m.cyl(0.6, 0.05, (0, 0.1, 0), "cream", rot=(90, 0, 0), segments=28, bevel=0)
    for k in range(12):
        a = k / 12 * math.tau
        m.box((0.04, 0.03, 0.1 if k % 3 else 0.16), (math.cos(a) * 0.5, 0.13, math.sin(a) * 0.5), "black", rot=(0, -math.degrees(a) + 90, 0), bevel=0)
    m.box((0.05, 0.03, 0.38), (0.08, 0.15, 0.15), "black", rot=(0, -30, 0), bevel=0)
    m.box((0.04, 0.03, 0.28), (-0.1, 0.15, -0.05), "black", rot=(0, 120, 0), bevel=0)
    return _one(m, "everyday")


def radio():
    m = Mesh("Parcel")
    m.box((1.6, 0.6, 0.95), (0, 0, 0), "teal", bevel=0.12)
    m.cyl(0.3, 0.05, (-0.45, 0.31, -0.05), "charcoal", rot=(90, 0, 0), segments=20, bevel=0)  # speaker
    m.box((0.6, 0.05, 0.22), (0.35, 0.31, 0.15), "cream", bevel=0.02)  # dial
    m.box((0.03, 0.06, 0.18), (0.4, 0.34, 0.15), "red", bevel=0)
    for k in range(2):
        m.cyl(0.08, 0.08, (0.2 + k * 0.3, 0.33, -0.2), "chrome", rot=(90, 0, 0), segments=12, bevel=0.02)
    m.tube((0.6, -0.15, 0.45), (0.9, -0.15, 1.1), 0.02, "chrome", segments=4)  # aerial
    m.box((0.9, 0.12, 0.08), (0, 0, 0.55), "charcoal", bevel=0.03)  # handle
    return _one(m, "everyday")


def phone():
    m = Mesh("Parcel")
    m.box((0.75, 0.1, 1.5), (0, 0, 0), "black", bevel=0.1)
    m.box((0.66, 0.02, 1.35), (0, 0.05, 0), "screen", bevel=0.02)
    for k in range(6):
        m.box((0.12, 0.01, 0.12), (-0.2 + (k % 3) * 0.2, 0.065, 0.35 - (k // 3) * 0.22), ("red", "lime", "blue", "yellow", "pink", "orange")[k], bevel=0.02)  # app icons
    m.box((0.2, 0.01, 0.04), (0, 0.065, 0.62), "black", bevel=0)
    return _one(m, "everyday")


def headphones():
    m = Mesh("Parcel")
    band = [(math.cos(a) * 0.62, 0, math.sin(a) * 0.7) for a in (k / 16 * math.pi for k in range(17))]
    m.sweep(band, 0.07, "charcoal", segments=8)
    for sx in (-1, 1):
        m.cyl(0.3, 0.25, (sx * 0.62, 0, -0.1), "charcoal", rot=(0, 90, 0), segments=20, bevel=0.06)
        m.cyl(0.24, 0.06, (sx * 0.47, 0, -0.1), "pink", rot=(0, 90, 0), segments=20, bevel=0.02)  # cushions
        m.cyl(0.12, 0.03, (sx * 0.76, 0, -0.1), "neonblue", rot=(0, 90, 0), segments=14, bevel=0)
    return _one(m, "everyday")


def backpack():
    m = Mesh("Parcel")
    m.box((1.1, 0.6, 1.4), (0, 0, 0), "blue", bevel=0.25)
    m.box((0.8, 0.25, 0.6), (0, 0.38, -0.25), "blue", bevel=0.12)  # front pocket
    m.box((0.6, 0.05, 0.04), (0, 0.5, 0.0), "yellow", bevel=0)  # zip
    for sx in (-1, 1):
        m.box((0.14, 0.08, 1.1), (sx * 0.32, -0.35, 0.0), "charcoal", bevel=0.03)
    arc = [(math.cos(a) * 0.15, 0, 0.7 + math.sin(a) * 0.15) for a in (k / 8 * math.pi for k in range(9))]
    m.sweep(arc, 0.04, "charcoal", segments=5)
    return _one(m, "everyday")


def suitcase():
    m = Mesh("Parcel")
    m.box((1.4, 0.7, 1.8), (0, 0, 0), "purple", bevel=0.12)
    for k in range(4):
        m.box((0.05, 0.72, 1.7), (-0.45 + k * 0.3, 0, 0), "purple", bevel=0.01)  # ridges
    m.tube((-0.25, 0, 0.9), (-0.25, 0, 1.3), 0.03, "chrome", segments=6)
    m.tube((0.25, 0, 0.9), (0.25, 0, 1.3), 0.03, "chrome", segments=6)
    m.box((0.6, 0.1, 0.08), (0, 0, 1.32), "black", bevel=0.03)
    for sx in (-1, 1):
        m.cyl(0.08, 0.08, (sx * 0.55, 0.25, -0.95), "black", rot=(0, 90, 0), segments=10, bevel=0.02)
    m.box((0.4, 0.04, 0.3), (0.3, 0.36, 0.4), "yellow", bevel=0.02)  # sticker
    return _one(m, "everyday")


def umbrella():
    m = Mesh("Parcel")
    m.lathe([(0, 0.4), (0.4, 0.3), (0.8, 0.05), (0.95, -0.15), (0.9, -0.15), (0, 0.32)], (0, 0, 0.4), "red", segments=8)  # canopy, panels
    m.tube((0, 0, -1.0), (0, 0, 0.95), 0.03, "black", segments=6)
    m.sweep([(0, 0, -1.0), (0, 0, -1.15), (0.12, 0, -1.25), (0.22, 0, -1.15)], 0.04, "brown", segments=6)  # hook
    return _one(m, "everyday")


def bucket():
    m = Mesh("Parcel")
    m.lathe([(0, -0.5), (0.42, -0.5), (0.55, 0.45), (0.5, 0.45), (0.38, -0.45), (0, -0.45)], (0, 0, 0), "blue", segments=24)
    m.cyl(0.5, 0.05, (0, 0, 0.3), "water", segments=24, bevel=0)
    arc = [(math.cos(a) * 0.55, 0, 0.45 + math.sin(a) * 0.4) for a in (k / 12 * math.pi for k in range(13))]
    m.sweep(arc, 0.025, "steel", segments=5)
    return _one(m, "everyday")


def watering_can():
    m = Mesh("Parcel")
    m.cyl(0.45, 0.8, (0, 0, -0.2), "green", segments=20, bevel=0.06)
    m.sweep([(0.35, 0, -0.4), (0.7, 0, -0.05), (0.95, 0, 0.3)], 0.06, "green", segments=6)  # spout
    m.cyl(0.12, 0.1, (1.0, 0, 0.35), "green", rot=(0, 50, 0), segments=12, r2=0.06, bevel=0)  # rose
    arc = [(-0.1 + math.cos(a) * 0.35, 0, 0.2 + math.sin(a) * 0.3) for a in (k / 12 * math.pi for k in range(13))]
    m.sweep(arc, 0.05, "green", segments=6)
    return _one(m, "everyday")


def toolbox():
    m = Mesh("Parcel")
    m.box((1.6, 0.8, 0.7), (0, 0, -0.2), "red", bevel=0.06)
    m.box((1.62, 0.82, 0.08), (0, 0, 0.12), "charcoal", bevel=0.02)
    m.box((0.6, 0.12, 0.1), (0, 0, 0.45), "charcoal", bevel=0.03)
    for sx in (-1, 1):
        m.box((0.08, 0.12, 0.3), (sx * 0.3, 0, 0.3), "charcoal", bevel=0.02)
    m.box((0.18, 0.05, 0.12), (0, 0.42, 0.0), "chrome", bevel=0.02)  # latch
    m.tube((0.3, 0.1, 0.2), (0.7, 0.3, 0.45), 0.04, "wood", segments=6)  # hammer sticking out
    m.box((0.3, 0.12, 0.1), (0.72, 0.31, 0.47), "steel", rot=(0, 0, 25), bevel=0.02)
    return _one(m, "everyday")


def paint_tin():
    m = Mesh("Parcel")
    m.cyl(0.5, 0.8, (0, 0, 0), "chrome", segments=24, bevel=0.04)
    m.cyl(0.51, 0.5, (0, 0, -0.05), "white", segments=24, bevel=0)  # label
    m.sphere(0.2, (0, 0.45, 0.0), "blue", scale=(1, 0.3, 1), segments=10, rings=6)  # paint splat on the label
    m.sphere(0.12, (0, 0, 0.42), "blue", scale=(2.5, 2.5, 0.4), segments=12, rings=6)  # drip on the lid
    arc = [(math.cos(a) * 0.5, 0, 0.4 + math.sin(a) * 0.35) for a in (k / 12 * math.pi for k in range(13))]
    m.sweep(arc, 0.02, "steel", segments=4)
    return _one(m, "everyday")


def lunchbox():
    m = Mesh("Parcel")
    m.box((1.2, 0.55, 0.85), (0, 0, -0.1), "yellow", bevel=0.1)
    m.box((1.22, 0.57, 0.2), (0, 0, 0.38), "yellow", bevel=0.08)
    m.box((0.6, 0.02, 0.35), (0, 0.29, -0.1), "skyblue", bevel=0.02)  # picture
    m.sphere(0.1, (0.1, 0.3, -0.05), "orange", scale=(1, 0.2, 1), segments=8, rings=5)
    m.box((0.5, 0.1, 0.06), (0, 0, 0.56), "red", bevel=0.03)
    return _one(m, "everyday")


def flask():
    m = Mesh("Parcel")
    m.cyl(0.3, 1.3, (0, 0, 0), "chrome", segments=20, bevel=0.06)
    m.cyl(0.31, 0.6, (0, 0, -0.1), "teal", segments=20, bevel=0)
    m.cyl(0.26, 0.3, (0, 0, 0.78), "black", segments=20, bevel=0.05)  # cup lid
    return _one(m, "everyday")


def bread():
    m = Mesh("Parcel")
    m.box((1.3, 0.8, 0.55), (0, 0, -0.15), "tan", bevel=0.25)
    m.sphere(0.45, (0, 0, 0.1), "brown", scale=(1.45, 0.92, 0.55))  # crust top
    for k in range(3):
        m.box((0.05, 0.6, 0.05), (-0.35 + k * 0.35, 0, 0.33), "tan", rot=(0, 0, 20), bevel=0.02)  # scoring
    return _one(m, "everyday")


def baguette():
    m = Mesh("Parcel")
    m.sphere(0.2, (0, 0, 0), "tan", scale=(1, 6.5, 1))
    for k in range(5):
        m.box((0.05, 0.3, 0.04), (0, -0.9 + k * 0.45, 0.18), "brown", rot=(0, 0, 40), bevel=0.01)
    m.box((0.48, 0.5, 0.9), (0.05, -0.6, -0.15), "cream", rot=(0, 0, 10), bevel=0.02)  # paper bag
    return _one(m, "everyday")


def donuts():
    m = Mesh("Parcel")
    m.box((1.4, 1.4, 0.3), (0, 0, -0.2), "pink", bevel=0.04)
    m.box((1.42, 0.06, 0.6), (0, -0.72, 0.1), "pink", rot=(-30, 0, 0), bevel=0.02)  # open lid
    for k in range(4):
        x, y = -0.32 + (k % 2) * 0.64, -0.3 + (k // 2) * 0.62
        ring = [(x + math.cos(a) * 0.2, y + math.sin(a) * 0.2, -0.02) for a in (j / 14 * math.tau for j in range(15))]
        m.sweep(ring, 0.1, "tan", segments=8)
        m.sweep([(px, py, 0.02) for px, py, _ in ring], 0.08, ("pink", "darkbrown", "white", "yellow")[k], segments=8)  # icing
    return _one(m, "everyday")


def burger():
    m = Mesh("Parcel")
    m.sphere(0.6, (0, 0, 0.25), "tan", scale=(1, 1, 0.55))  # top bun
    m.cyl(0.62, 0.12, (0, 0, -0.05), "green", segments=24, bevel=0.04)  # lettuce
    m.cyl(0.6, 0.18, (0, 0, -0.18), "darkbrown", segments=24, bevel=0.06)  # patty
    m.box((0.95, 0.95, 0.05), (0, 0, -0.08), "yellow", rot=(0, 0, 45), bevel=0)  # cheese
    m.cyl(0.58, 0.18, (0, 0, -0.38), "tan", segments=24, bevel=0.07)  # bottom bun
    for k in range(6):
        a = k * 1.05
        m.sphere(0.03, (math.cos(a) * 0.3, math.sin(a) * 0.3, 0.55), "cream", scale=(1, 0.6, 0.4), segments=6, rings=4)  # sesame
    return _one(m, "everyday")


def sushi():
    m = Mesh("Parcel")
    m.box((1.8, 1.0, 0.12), (0, 0, -0.3), "black", bevel=0.04)
    for k in range(4):
        x = -0.6 + k * 0.4
        m.cyl(0.16, 0.25, (x, -0.2, -0.1), "black", segments=14, bevel=0.02)  # maki
        m.cyl(0.13, 0.26, (x, -0.2, -0.1), "white", segments=14, bevel=0)
        m.cyl(0.05, 0.27, (x, -0.2, -0.1), "orange", segments=8, bevel=0)
        m.box((0.32, 0.18, 0.12), (x, 0.22, -0.16), "white", bevel=0.05)  # nigiri
        m.box((0.36, 0.2, 0.06), (x, 0.22, -0.07), "coral" if k % 2 else "orange", bevel=0.03)
    return _one(m, "everyday")


def taco():
    m = Mesh("Parcel")
    shell = [(math.cos(a) * 0.55, 0, 0.05 + math.sin(a) * 0.55) for a in (math.pi + k / 14 * math.pi for k in range(15))]
    for k in range(15):  # close-packed strands make one solid folded shell
        y = -0.35 + k * 0.05
        m.sweep([(x, y, z) for x, _, z in shell], 0.045, "yellow", segments=5)
    m.sphere(0.4, (0, 0, -0.05), "darkbrown", scale=(1.1, 1.0, 0.45))  # filling
    m.sphere(0.35, (0, 0, 0.12), "green", scale=(1.2, 0.95, 0.3))  # lettuce
    for k in range(4):
        m.sphere(0.07, (-0.2 + k * 0.13, 0.05 * (k % 2), 0.22), "red", segments=6, rings=4)
    return _one(m, "everyday")


def hot_dog():
    m = Mesh("Parcel")
    m.sphere(0.25, (0, 0, -0.05), "tan", scale=(1, 3.6, 0.7))
    m.sphere(0.15, (0, 0, 0.1), "red", scale=(1, 6.6, 0.9))  # sausage
    zig = [(math.sin(k * 1.4) * 0.08, -0.8 + k * 0.1, 0.24) for k in range(17)]
    m.sweep(zig, 0.03, "yellow", segments=4)  # mustard
    return _one(m, "everyday")


def fruit_basket():
    m = Mesh("Parcel")
    m.lathe([(0, -0.45), (0.55, -0.45), (0.8, 0.05), (0.75, 0.05), (0.5, -0.38), (0, -0.38)], (0, 0, 0), "wood", segments=20)
    for k, (x, y, z, c, r) in enumerate(((0, 0, 0.2, "red", 0.25), (0.35, 0.15, 0.12, "orange", 0.22), (-0.35, 0.1, 0.12, "lime", 0.22), (0.1, -0.35, 0.12, "purple", 0.18), (-0.15, 0.35, 0.15, "yellow", 0.2))):
        m.sphere(r, (x, y, z), c, segments=12, rings=8)
    m.sphere(0.12, (0.2, 0.1, 0.4), "yellow", scale=(3, 1, 1), rot=(0, -20, 30), segments=10, rings=6)  # banana
    arc = [(math.cos(a) * 0.75, 0, 0.05 + math.sin(a) * 0.7) for a in (k / 12 * math.pi for k in range(13))]
    m.sweep(arc, 0.04, "wood", segments=5)
    return _one(m, "everyday")


def milk_crate():
    m = Mesh("Parcel")
    m.box((1.34, 0.94, 0.1), (0, 0, -0.55), "blue", bevel=0.02)  # floor inside the walls: no flush faces
    for sx in (-1, 1):
        m.box((0.08, 1.0, 0.6), (sx * 0.66, 0, -0.25), "blue", bevel=0.02)
        m.box((1.24, 0.08, 0.6), (0, sx * 0.46, -0.25), "blue", bevel=0.02)  # fits between the end walls: no shared faces
    for k in range(6):
        x, y = -0.42 + (k % 3) * 0.42, -0.22 + (k // 3) * 0.44
        m.cyl(0.17, 0.75, (x, y, -0.1), "white", segments=14, bevel=0.03)
        m.cyl(0.08, 0.2, (x, y, 0.35), "white", segments=10, bevel=0.02)
        m.cyl(0.09, 0.08, (x, y, 0.47), "red" if k % 2 else "blue", segments=10, bevel=0.02)
    return _one(m, "everyday")


def eggs():
    m = Mesh("Parcel")
    m.box((1.4, 0.75, 0.25), (0, 0, -0.2), "cream", bevel=0.06)
    m.box((1.42, 0.06, 0.45), (0, -0.4, 0.1), "cream", rot=(-40, 0, 0), bevel=0.02)  # open lid
    for k in range(6):
        x, y = -0.42 + (k % 3) * 0.42, -0.16 + (k // 3) * 0.32
        m.lathe([(0, -0.15), (0.12, -0.12), (0.14, 0.0), (0.1, 0.13), (0, 0.18)], (x, y, 0.05), "tan" if k % 2 else "white", segments=14)
    return _one(m, "everyday")


def flowers():
    m = Mesh("Parcel")
    m.cyl(0.25, 0.9, (0, 0, -0.55), "pink", segments=16, r2=0.45, bevel=0.02)  # paper wrap
    for k in range(7):
        a = k / 7 * math.tau
        x, y = math.cos(a) * 0.25 * (k > 0), math.sin(a) * 0.25 * (k > 0)
        m.tube((0, 0, -0.5), (x, y, 0.4), 0.02, "green", segments=4)
        m.sphere(0.16, (x, y, 0.45), ("red", "yellow", "purple", "white", "orange", "pink", "red")[k], scale=(1, 1, 0.6), segments=10, rings=6)
        m.sphere(0.06, (x, y, 0.5), "yellow", segments=6, rings=4)
    m.box((0.4, 0.05, 0.12), (0, 0.33, -0.55), "white", bevel=0.01)  # ribbon
    return _one(m, "everyday")


def candle():
    m = Mesh("Parcel")
    m.cyl(0.35, 1.0, (0, 0, -0.2), "cream", segments=20, bevel=0.04)
    for k in range(3):
        a = k * 2.1
        m.sphere(0.06, (math.cos(a) * 0.34, math.sin(a) * 0.34, 0.15), "cream", scale=(1, 1, 2.2), segments=6, rings=4)  # drips
    m.tube((0, 0, 0.3), (0, 0, 0.42), 0.015, "black", segments=4)
    m.sphere(0.08, (0, 0, 0.52), "neonorange", scale=(1, 1, 1.8), segments=8, rings=5)
    m.cyl(0.5, 0.06, (0, 0, -0.72), "chrome", segments=20, bevel=0.02)
    return _one(m, "everyday")


def fan():
    m = Mesh("Parcel")
    m.cyl(0.45, 0.12, (0, 0, -0.9), "white", segments=20, bevel=0.04)
    m.tube((0, 0, -0.85), (0, 0, 0.0), 0.05, "white", segments=6)
    m.cyl(0.15, 0.3, (0, -0.1, 0.15), "white", rot=(90, 0, 0), segments=14, bevel=0.04)
    for k in range(3):
        a = k / 3 * math.tau
        m.sphere(0.25, (math.cos(a) * 0.3, 0.1, 0.15 + math.sin(a) * 0.3), "skyblue", scale=(1, 0.15, 0.55), rot=(0, -math.degrees(a), 0), segments=10, rings=6)
    ring = [(math.cos(a) * 0.65, 0.15, 0.15 + math.sin(a) * 0.65) for a in (k / 28 * math.tau for k in range(29))]
    m.sweep(ring, 0.02, "chrome", segments=4)
    for k in range(8):
        a = k / 8 * math.tau
        m.tube((0, 0.15, 0.15), (math.cos(a) * 0.65, 0.15, 0.15 + math.sin(a) * 0.65), 0.008, "chrome", segments=3)  # guard
    return _one(m, "everyday")


def rubber_duck():
    m = Mesh("Parcel")
    m.sphere(0.5, (0, 0, -0.2), "yellow", scale=(1.25, 1, 0.85))
    m.sphere(0.32, (0.3, 0, 0.35), "yellow")
    m.sphere(0.14, (0.62, 0, 0.3), "orange", scale=(1.3, 1, 0.5), segments=10, rings=6)
    for sy in (-1, 1):
        m.sphere(0.05, (0.48, sy * 0.15, 0.45), "black", segments=6, rings=4)
    m.sphere(0.2, (-0.6, 0, 0.05), "yellow", scale=(0.8, 0.8, 1.2), rot=(0, 30, 0))  # tail
    return _one(m, "everyday")


def plunger():
    m = Mesh("Parcel")
    m.lathe([(0, -0.2), (0.5, -0.4), (0.55, -0.45), (0.45, -0.45), (0.12, -0.05), (0, -0.05)], (0, 0, -0.5), "red", segments=20)
    m.cyl(0.05, 1.4, (0, 0, 0.25), "wood", segments=8, bevel=0.01)
    return _one(m, "everyday")


def traffic_cone():
    m = Mesh("Parcel")
    m.box((1.0, 1.0, 0.1), (0, 0, -0.85), "orange", bevel=0.04)
    m.cyl(0.42, 1.6, (0, 0, 0.0), "orange", segments=20, r2=0.06, bevel=0)
    for z, r in ((-0.15, 0.27), (0.3, 0.15)):
        m.cyl(r + 0.01, 0.18, (0, 0, z), "white", segments=20, r2=r - 0.03, bevel=0)
    return _one(m, "everyday")


def extinguisher():
    m = Mesh("Parcel")
    m.cyl(0.3, 1.4, (0, 0, -0.15), "red", segments=20, bevel=0.1)
    m.sphere(0.3, (0, 0, 0.55), "red", scale=(1, 1, 0.5))
    m.box((0.3, 0.2, 0.2), (0, 0, 0.75), "black", bevel=0.04)
    m.box((0.4, 0.08, 0.06), (0.1, 0, 0.9), "chrome", rot=(0, -10, 0), bevel=0.02)  # handle
    m.sweep([(0.15, 0, 0.75), (0.4, 0, 0.6), (0.45, 0, 0.1), (0.4, 0, -0.3)], 0.04, "black", segments=6)  # hose
    m.box((0.35, 0.05, 0.45), (0, 0.3, -0.2), "white", bevel=0.02)  # label
    return _one(m, "everyday")


# ---------------------------------------------------------------------------- batch 6: everyday (B)


def laundry_basket():
    m = Mesh("Parcel")
    m.lathe([(0, -0.5), (0.6, -0.5), (0.72, 0.4), (0.66, 0.4), (0.55, -0.44), (0, -0.44)], (0, 0, 0), "skyblue", segments=8)
    for k in range(5):
        m.sphere(0.25, (math.cos(k * 1.3) * 0.25, math.sin(k * 1.3) * 0.25, 0.2 + k * 0.05), ("white", "pink", "yellow", "lime", "blue")[k], scale=(1.2, 1, 0.5), segments=10, rings=6)  # clothes
    return _one(m, "everyday")


def dog_bed():
    m = Mesh("Parcel")
    ring = [(math.cos(a) * 0.75, math.sin(a) * 0.55, -0.15) for a in (k / 24 * math.tau for k in range(25))]
    m.sweep(ring, 0.22, "brown", segments=10)
    m.sphere(0.7, (0, 0, -0.35), "cream", scale=(1, 0.75, 0.2))  # cushion
    m.sphere(0.12, (0.25, 0.1, -0.15), "red", segments=10, rings=6)  # ball
    m.lathe([(0, 0), (0.2, 0), (0.2, 0.08), (0, 0.08)], (-0.3, -0.05, -0.28), "steel", segments=16)  # food bowl
    return _one(m, "everyday")


def board_game():
    m = Mesh("Parcel")
    m.box((1.6, 1.6, 0.25), (0, 0, -0.1), "red", bevel=0.03)
    m.box((1.58, 1.58, 0.06), (0, 0, 0.06), "cream", bevel=0.01)
    for k in range(4):
        m.box((0.55, 0.55, 0.02), ((k % 2) * 0.62 - 0.31, (k // 2) * 0.62 - 0.31, 0.1), ("blue", "yellow", "green", "red")[k], bevel=0)
    for k in range(3):
        m.cyl(0.06, 0.18, (-0.2 + k * 0.2, 0.0, 0.2), ("blue", "yellow", "green")[k], segments=10, r2=0.03, bevel=0.01)  # pawns
    m.box((0.15, 0.15, 0.15), (0.45, 0.45, 0.2), "white", rot=(0, 0, 30), bevel=0.04)  # die
    return _one(m, "everyday")


def jigsaw():
    m = Mesh("Parcel")
    m.box((1.6, 1.1, 0.3), (0, 0, -0.1), "blue", bevel=0.03)
    m.box((1.4, 0.9, 0.02), (0, 0, 0.06), "skyblue", bevel=0)  # the picture
    m.sphere(0.2, (-0.3, 0, 0.07), "green", scale=(2, 1, 0.1), segments=10, rings=5)
    for k in range(3):  # loose pieces
        m.box((0.25, 0.25, 0.05), (0.4 + k * 0.15, 0.6 - k * 0.1, 0.12 + k * 0.03), ("yellow", "red", "green")[k], rot=(0, 0, k * 25), bevel=0.02)
        m.cyl(0.06, 0.05, (0.4 + k * 0.15 + 0.12, 0.6 - k * 0.1, 0.12 + k * 0.03), ("yellow", "red", "green")[k], segments=10, bevel=0)
    return _one(m, "everyday")


def puzzle_cube():
    m = Mesh("Parcel")
    m.box((0.95, 0.95, 0.95), (0, 0, 0), "black", bevel=0.08)
    # a 3 x 3 grid of stickers on each face; each face named by the axis it faces along
    for axis, sign, colour in ((0, 1, "blue"), (0, -1, "green"), (1, 1, "red"), (1, -1, "orange"), (2, 1, "white"), (2, -1, "yellow")):
        for i in (-1, 0, 1):
            for j in (-1, 0, 1):
                pos, size = [0.0, 0.0, 0.0], [0.26, 0.26, 0.26]
                pos[axis], size[axis] = sign * 0.48, 0.03
                u, v = [a for a in (0, 1, 2) if a != axis]
                pos[u], pos[v] = i * 0.3, j * 0.3
                m.box(tuple(size), tuple(pos), colour, bevel=0.01)
    return _one(m, "everyday")


def alarm_clock():
    m = Mesh("Parcel")
    m.cyl(0.5, 0.3, (0, 0, 0), "blue", rot=(90, 0, 0), segments=24, bevel=0.05)
    m.cyl(0.42, 0.04, (0, 0.16, 0), "white", rot=(90, 0, 0), segments=24, bevel=0)
    m.box((0.04, 0.03, 0.3), (0, 0.19, 0.1), "black", bevel=0)
    m.box((0.04, 0.03, 0.22), (0.08, 0.19, 0), "black", rot=(0, -90, 0), bevel=0)
    for sx in (-1, 1):
        m.sphere(0.18, (sx * 0.3, 0, 0.48), "chrome", scale=(1, 1, 0.6), segments=12, rings=6)  # bells
        m.tube((sx * 0.3, 0, -0.4), (sx * 0.4, 0, -0.6), 0.04, "chrome", segments=5)  # feet
    m.tube((0, 0, 0.5), (0, 0, 0.62), 0.03, "chrome", segments=5)
    return _one(m, "everyday")


def piggy_bank():
    m = Mesh("Parcel")
    m.sphere(0.6, (0, 0, 0), "pink", scale=(1, 1.3, 0.9))
    m.cyl(0.2, 0.15, (0, 0.78, 0.05), "pink", rot=(90, 0, 0), segments=16, bevel=0.04)  # snout
    for sx in (-1, 1):
        m.sphere(0.04, (sx * 0.07, 0.86, 0.05), "magenta", segments=6, rings=4)
        m.sphere(0.05, (sx * 0.2, 0.62, 0.3), "black", segments=6, rings=4)
        m.cyl(0.12, 0.2, (sx * 0.22, 0.4, 0.55), "pink", segments=4, r2=0.02, bevel=0)  # ears
        for sy in (-1, 1):
            m.cyl(0.12, 0.25, (sx * 0.3, sy * 0.45, -0.6), "pink", segments=10, bevel=0.03)
    m.box((0.3, 0.05, 0.04), (0, 0, 0.55), "black", bevel=0)  # coin slot
    m.cyl(0.13, 0.03, (0, 0.05, 0.62), "gold", rot=(90, 0, 0), segments=14, bevel=0)  # a coin going in
    return _one(m, "everyday")


def gnome():
    m = Mesh("Parcel")
    m.cyl(0.4, 0.6, (0, 0, -0.55), "blue", segments=16, r2=0.32, bevel=0.05)
    m.sphere(0.25, (0, 0.05, 0.0), "skin")
    m.sphere(0.07, (0, 0.28, 0.0), "pink", segments=8, rings=5)  # nose
    m.cyl(0.3, 0.3, (0, 0.05, -0.2), "white", segments=16, r2=0.05, rot=(180, 0, 0), bevel=0.04)  # beard
    m.cyl(0.3, 0.75, (0, 0, 0.5), "red", segments=16, r2=0.02, bevel=0.03)  # hat
    for sx in (-1, 1):
        m.sphere(0.03, (sx * 0.09, 0.22, 0.08), "black", segments=6, rings=4)
        m.box((0.18, 0.28, 0.12), (sx * 0.15, 0.1, -0.88), "black", bevel=0.04)
    m.tube((0.35, 0.1, -0.3), (0.55, 0.25, 0.25), 0.03, "wood", segments=5)  # fishing rod
    return _one(m, "everyday")


def birdhouse():
    m = Mesh("Parcel")
    m.box((0.8, 0.8, 0.9), (0, 0, -0.2), "yellow", bevel=0.04)
    for sy in (-1, 1):
        m.box((1.0, 0.65, 0.08), (0, sy * 0.28, 0.42), "red", rot=(-sy * 40, 0, 0), bevel=0.02)
    m.cyl(0.14, 0.06, (0, 0.41, -0.05), "black", rot=(90, 0, 0), segments=14, bevel=0)
    m.tube((0, 0.42, -0.3), (0, 0.6, -0.3), 0.03, "wood", segments=5)  # perch
    m.box((0.12, 0.12, 0.8), (0, 0, -1.05), "wood", bevel=0.02)  # post
    return _one(m, "everyday")


def hat_box():
    m = Mesh("Parcel")
    m.cyl(0.7, 0.8, (0, 0, -0.15), "pink", segments=24, bevel=0.04)
    m.cyl(0.73, 0.2, (0, 0, 0.33), "white", segments=24, bevel=0.04)  # lid
    for k in range(10):
        a = k / 10 * math.tau
        m.sphere(0.06, (math.cos(a) * 0.71, math.sin(a) * 0.71, -0.15), "white", scale=(1, 1, 1), segments=8, rings=5)  # polka dots
    m.box((0.5, 0.08, 0.15), (0, 0, 0.5), "red", bevel=0.04)  # bow
    m.sphere(0.07, (0, 0, 0.52), "red", segments=8, rings=5)
    return _one(m, "everyday")


def sneakers():
    m = Mesh("Parcel")
    for sx in (-0.38, 0.38):
        m.box((0.42, 1.05, 0.18), (sx, 0, -0.3), "white", bevel=0.08)  # sole
        m.sphere(0.32, (sx, 0.05, -0.08), "red", scale=(0.7, 1.55, 0.6))  # upper
        m.box((0.34, 0.4, 0.4), (sx, -0.28, 0.05), "red", bevel=0.12)
        m.box((0.36, 0.05, 0.12), (sx, 0.25, 0.05), "white", rot=(-30, 0, 0), bevel=0.02)  # laces
        m.box((0.05, 0.5, 0.1), (sx + 0.17, 0.0, -0.1), "white", bevel=0.02)  # stripe
    return _one(m, "everyday")


def perfume():
    m = Mesh("Parcel")
    m.box((0.8, 0.45, 0.8), (0, 0, -0.2), "glass", bevel=0.12)
    m.box((0.7, 0.35, 0.55), (0, 0, -0.3), "pink", bevel=0.08)
    m.cyl(0.1, 0.15, (0, 0, 0.27), "gold", segments=12, bevel=0.02)
    m.sphere(0.2, (0, 0, 0.5), "gold", scale=(1, 1, 0.7))
    m.tube((0.2, 0, 0.45), (0.55, 0, 0.25), 0.02, "gold", segments=4)
    m.sphere(0.12, (0.6, 0, 0.2), "pink", segments=10, rings=6)  # squeeze bulb
    return _one(m, "everyday")


def plates():
    m = Mesh("Parcel")
    for k in range(6):
        m.cyl(0.75, 0.07, (0, 0, -0.35 + k * 0.1), "white", segments=28, r2=0.6, bevel=0.02)
        m.cyl(0.76, 0.02, (0, 0, -0.32 + k * 0.1), "blue", segments=28, bevel=0)  # rim line
    return _one(m, "everyday")


def teacups():
    m = Mesh("Parcel")
    m.box((1.5, 1.0, 0.12), (0, 0, -0.4), "wood", bevel=0.03)  # tray
    for k in range(3):
        x = -0.45 + k * 0.45
        m.cyl(0.2, 0.04, (x, 0, -0.32), "white", segments=18, bevel=0.01)  # saucer
        m.lathe([(0, 0), (0.14, 0), (0.19, 0.22), (0, 0.22)], (x, 0, -0.3), "white", segments=16)
        m.cyl(0.16, 0.02, (x, 0, -0.07), "darkbrown", segments=16, bevel=0)  # tea
        handle = [(x + 0.18 + math.sin(a) * 0.08, 0, -0.18 + math.cos(a) * 0.08) for a in (j / 8 * math.pi for j in range(9))]
        m.sweep(handle, 0.02, "white", segments=4)
        m.cyl(0.2, 0.04, (x, 0, -0.2), "pink", segments=16, r2=0.17, bevel=0)  # pattern band
    return _one(m, "everyday")


def light_bulbs():
    m = Mesh("Parcel")
    m.box((1.2, 0.8, 0.9), (0, 0, -0.2), "yellow", bevel=0.04)
    for k in range(3):
        x = -0.35 + k * 0.35
        m.cyl(0.08, 0.15, (x, 0, 0.35), "steel", segments=12, bevel=0.01)
        m.sphere(0.16, (x, 0, 0.55), "headlight", scale=(1, 1, 1.2), segments=14, rings=8)
    m.box((0.6, 0.05, 0.3), (0, 0.41, -0.2), "white", bevel=0.01)  # "fragile" label
    m.box((0.15, 0.05, 0.15), (-0.2, 0.43, -0.2), "red", rot=(0, 45, 0), bevel=0)
    return _one(m, "everyday")


def shovel():
    m = Mesh("Parcel")
    m.cyl(0.04, 1.8, (0, 0, 0.15), "wood", segments=8, bevel=0.01)
    m.box((0.35, 0.06, 0.08), (0, 0, 1.08), "black", bevel=0.03)  # handle grip
    m.lathe([(0, -0.45), (0.25, -0.35), (0.28, 0.0), (0.05, 0.08), (0, 0.08)], (0, 0, -0.8), "steel", rot=(0, 0, 0), segments=4)  # blade
    return _one(m, "everyday")


def rake():
    m = Mesh("Parcel")
    m.cyl(0.04, 2.0, (0, 0, 0.2), "wood", segments=8, bevel=0.01)
    m.box((0.9, 0.08, 0.08), (0, 0, -0.82), "green", bevel=0.02)
    for k in range(9):
        m.box((0.04, 0.04, 0.25), (-0.4 + k * 0.1, 0.03, -0.95), "green", bevel=0)
    return _one(m, "everyday")


def broom():
    m = Mesh("Parcel")
    m.cyl(0.04, 1.8, (0, 0, 0.3), "red", segments=8, bevel=0.01)
    m.cyl(0.12, 0.2, (0, 0, -0.62), "red", segments=12, bevel=0.02)
    m.cyl(0.35, 0.6, (0, 0, -0.95), "yellow", segments=14, r2=0.13, rot=(180, 0, 0), bevel=0.02)  # bristles
    for k in range(10):
        a = k / 10 * math.tau
        m.tube((math.cos(a) * 0.15, math.sin(a) * 0.15, -0.7), (math.cos(a) * 0.38, math.sin(a) * 0.38, -1.25), 0.015, "tan", segments=3)
    return _one(m, "everyday")


def ladder():
    m = Mesh("Parcel")
    for sx in (-1, 1):
        m.box((0.1, 0.1, 3.2), (sx * 0.45, 0, 0), "wood", bevel=0.02)
    for k in range(7):
        m.cyl(0.04, 0.82, (0, 0, -1.35 + k * 0.45), "wood", rot=(0, 90, 0), segments=8, bevel=0)
    return _one(m, "everyday")


def bike_helmet():
    m = Mesh("Parcel")
    m.sphere(0.6, (0, 0, -0.1), "lime", scale=(0.95, 1.2, 0.75))
    for k in range(4):  # vents, sunk into the shell's top
        m.box((0.08, 0.7, 0.06), (-0.27 + k * 0.18, -0.05, 0.33 - abs(k - 1.5) * 0.05), "black", rot=(0, (k - 1.5) * 12, 0), bevel=0.02)
    m.box((0.6, 0.2, 0.05), (0, 0.65, -0.05), "black", rot=(-20, 0, 0), bevel=0.02)  # visor
    m.cyl(0.55, 0.06, (0, 0, -0.5), "charcoal", segments=24, r2=0.6, bevel=0)
    for sx in (-1, 1):
        m.tube((sx * 0.5, 0, -0.5), (sx * 0.15, 0.2, -0.95), 0.02, "black", segments=4)  # straps
    return _one(m, "everyday")


def tennis_balls():
    m = Mesh("Parcel")
    m.cyl(0.38, 1.4, (0, 0, -0.1), "glass", segments=20, bevel=0.03)
    for k in range(3):
        m.sphere(0.33, (0, 0, -0.55 + k * 0.45), "lime", segments=14, rings=8)
    m.cyl(0.4, 0.12, (0, 0, 0.65), "white", segments=20, bevel=0.03)
    return _one(m, "everyday")


def hairdryer():
    m = Mesh("Parcel")
    m.cyl(0.28, 0.9, (0, 0.1, 0.3), "pink", rot=(90, 0, 0), segments=20, bevel=0.06)
    m.cyl(0.2, 0.25, (0, 0.65, 0.3), "pink", rot=(90, 0, 0), segments=18, r2=0.16, bevel=0.03)  # nozzle
    m.cyl(0.24, 0.05, (0, -0.37, 0.3), "charcoal", rot=(90, 0, 0), segments=18, bevel=0)  # grille
    m.box((0.24, 0.3, 0.8), (0, 0.0, -0.3), "pink", rot=(15, 0, 0), bevel=0.1)  # handle
    m.box((0.08, 0.06, 0.15), (0, 0.17, -0.1), "white", bevel=0.02)
    m.sweep([(0, -0.1, -0.7), (0, -0.2, -0.9), (0.2, -0.1, -1.0)], 0.025, "black", segments=4)
    return _one(m, "everyday")


def iron():
    m = Mesh("Parcel")
    m.prism([(0, 0.8), (0.4, 0.0), (0.4, -0.55), (-0.4, -0.55), (-0.4, 0.0)], -0.35, "chrome", thickness=0.12)  # soleplate
    m.sphere(0.45, (0, -0.05, -0.15), "teal", scale=(0.85, 1.5, 0.45))
    m.sweep([(0, -0.4, -0.05), (0, -0.35, 0.35), (0, 0.25, 0.35), (0, 0.35, 0.05)], 0.07, "teal", segments=6)  # handle
    m.cyl(0.07, 0.05, (0.0, 0.1, 0.12), "white", segments=10, bevel=0)  # dial
    return _one(m, "everyday")


def blender():
    m = Mesh("Parcel")
    m.box((0.75, 0.75, 0.55), (0, 0, -0.75), "black", bevel=0.1)
    for k, c in enumerate(("red", "white", "white")):
        m.cyl(0.05, 0.05, (-0.2 + k * 0.2, 0.39, -0.75), c, rot=(90, 0, 0), segments=10, bevel=0)
    m.cyl(0.38, 1.1, (0, 0, 0.1), "glass", segments=20, r2=0.3, rot=(180, 0, 0), bevel=0.03)
    m.cyl(0.32, 0.7, (0, 0, -0.08), "pink", segments=20, r2=0.27, rot=(180, 0, 0), bevel=0)  # smoothie
    m.cyl(0.4, 0.1, (0, 0, 0.7), "black", segments=20, bevel=0.03)
    sw = [(0.38 + math.sin(a) * 0.2, 0, 0.1 + math.cos(a) * 0.35) for a in (k / 10 * math.pi for k in range(11))]
    m.sweep(sw, 0.05, "black", segments=5)
    return _one(m, "everyday")


def rice_cooker():
    m = Mesh("Parcel")
    m.cyl(0.6, 0.75, (0, 0, -0.25), "white", segments=24, bevel=0.12)
    m.sphere(0.6, (0, 0, 0.12), "white", scale=(1, 1, 0.4))
    m.box((0.4, 0.06, 0.3), (0, 0.6, -0.2), "lightgrey", bevel=0.03)
    m.box((0.12, 0.04, 0.1), (0, 0.65, -0.2), "neonorange", bevel=0.01)
    m.box((0.5, 0.12, 0.08), (0, 0, 0.38), "charcoal", bevel=0.03)
    for k in range(3):
        m.sphere(0.06, (math.cos(k * 2) * 0.25, math.sin(k * 2) * 0.25, 0.42), "white", scale=(1, 1, 2), segments=6, rings=4)  # steam
    return _one(m, "everyday")


def fishing_rod():
    m = Mesh("Parcel")
    m.tube((0, 0, -1.4), (0.3, 0, 1.6), 0.04, "black", segments=6)
    m.cyl(0.07, 0.4, (0.02, 0, -1.1), "tan", segments=8, bevel=0.02)  # handle
    m.cyl(0.15, 0.1, (0.1, 0.12, -0.75), "chrome", rot=(90, 0, 0), segments=14, bevel=0.02)  # reel
    m.tube((0.3, 0, 1.6), (0.5, 0, 0.2), 0.008, "white", segments=3)  # line
    m.sphere(0.07, (0.5, 0, 0.15), "red", segments=8, rings=5)  # bobber
    return _one(m, "everyday")


def sleeping_bag():
    m = Mesh("Parcel")
    m.cyl(0.45, 1.4, (0, 0, 0), "orange", rot=(0, 90, 0), segments=20, bevel=0.15)  # rolled up
    for sx in (-0.45, 0.45):
        m.cyl(0.47, 0.08, (sx, 0, 0), "black", rot=(0, 90, 0), segments=20, bevel=0.02)  # straps
    spiral = [(0.72, math.cos(a) * 0.4 * (1 - a / 12), math.sin(a) * 0.4 * (1 - a / 12)) for a in (k * 0.3 for k in range(36))]
    m.sweep(spiral, 0.025, "darkbrown", segments=4)  # the roll's end
    return _one(m, "everyday")


def beach_ball():
    m = Mesh("Parcel")
    for k in range(6):  # six coloured gores
        a = k / 6 * math.tau + math.pi / 6
        m.sphere(0.61, (0, 0, 0), ("red", "white", "blue", "white", "yellow", "white")[k], scale=(0.35, 1, 1), rot=(0, 0, math.degrees(a)), segments=12, rings=12)
    m.sphere(0.1, (0, 0, 0.6), "white", scale=(1, 1, 0.3), segments=10, rings=6)
    return _one(m, "everyday")


def sand_bucket():
    m = Mesh("Parcel")
    m.lathe([(0, -0.45), (0.38, -0.45), (0.5, 0.35), (0.45, 0.35), (0.34, -0.4), (0, -0.4)], (0, 0, 0), "yellow", segments=20)
    m.cyl(0.46, 0.05, (0, 0, 0.2), "tan", segments=20, bevel=0)  # sand
    m.cyl(0.25, 0.35, (0.0, 0, 0.4), "tan", segments=8, r2=0.15, bevel=0.02)  # mini sandcastle
    m.sweep([(0.5, 0, 0.0), (0.7, 0, 0.3), (0.65, 0, 0.6)], 0.03, "blue", segments=4)
    m.box((0.18, 0.04, 0.22), (0.65, 0, 0.7), "blue", bevel=0.02)  # spade
    arc = [(math.cos(a) * 0.5, 0, 0.35 + math.sin(a) * 0.35) for a in (k / 12 * math.pi for k in range(13))]
    m.sweep(arc, 0.02, "red", segments=4)
    return _one(m, "everyday")


def cereal():
    m = Mesh("Parcel")
    m.box((1.1, 0.45, 1.6), (0, 0, 0), "orange", bevel=0.04)
    m.sphere(0.3, (0, 0.2, -0.15), "white", scale=(1.2, 0.2, 0.8))  # bowl on the box
    for k in range(5):
        m.sphere(0.06, (-0.2 + k * 0.1, 0.27, -0.05 + (k % 2) * 0.05), "yellow", segments=6, rings=4)
    m.box((0.8, 0.04, 0.3), (0, 0.24, 0.5), "red", bevel=0.02)  # logo
    return _one(m, "everyday")


def _jar(m, contents, lid, label):
    m.cyl(0.42, 1.0, (0, 0, -0.1), "glass", segments=20, bevel=0.06)
    m.cyl(0.38, 0.85, (0, 0, -0.16), contents, segments=20, bevel=0.04)
    m.cyl(0.44, 0.15, (0, 0, 0.45), lid, segments=20, bevel=0.04)
    m.cyl(0.43, 0.3, (0, 0, -0.1), label, segments=20, bevel=0)


def pasta_jar():
    m = Mesh("Parcel")
    _jar(m, "yellow", "red", "white")
    return _one(m, "everyday")


def honey_jar():
    m = Mesh("Parcel")
    _jar(m, "orange", "yellow", "cream")
    m.tube((0.1, 0, 0.5), (0.35, 0, 1.0), 0.03, "wood", segments=5)  # dipper
    for k in range(3):
        m.cyl(0.08, 0.05, (0.37 + k * 0.01, 0, 1.0 + k * 0.06), "wood", segments=10, bevel=0.01)
    return _one(m, "everyday")


def cookie_jar():
    m = Mesh("Parcel")
    _jar(m, "tan", "brown", "skyblue")
    m.sphere(0.12, (0, 0, 0.58), "brown", segments=10, rings=6)
    for k in range(3):
        m.cyl(0.12, 0.04, (0.55, -0.2 + k * 0.2, -0.55 + k * 0.03), "tan", rot=(10, 0, 0), segments=14, bevel=0.01)  # cookies outside
    return _one(m, "everyday")


def popcorn():
    m = Mesh("Parcel")
    m.cyl(0.45, 1.0, (0, 0, -0.2), "white", segments=24, bevel=0.03)  # straight-sided, so the stripes sit on it
    for k in range(8):
        a = k / 8 * math.tau
        m.box((0.14, 0.04, 0.98), (math.cos(a) * 0.455, math.sin(a) * 0.455, -0.2), "red", rot=(0, 0, math.degrees(a) + 90), bevel=0)
    for k in range(18):
        a, r = k * 2.3, 0.1 + (k % 4) * 0.08
        m.sphere(0.1, (math.cos(a) * r, math.sin(a) * r, 0.35 + (k % 3) * 0.08), "cream", segments=6, rings=4)
    return _one(m, "everyday")


def cupcakes():
    m = Mesh("Parcel")
    m.box((1.3, 0.9, 0.1), (0, 0, -0.45), "pink", bevel=0.02)
    for k in range(4):
        x, y = -0.3 + (k % 2) * 0.6, -0.2 + (k // 2) * 0.4
        m.cyl(0.18, 0.3, (x, y, -0.25), "white", segments=14, r2=0.22, bevel=0.01)
        m.sphere(0.22, (x, y, -0.02), ("pink", "cream", "skyblue", "lime")[k], scale=(1, 1, 0.8), segments=12, rings=8)
        m.sphere(0.05, (x, y, 0.17), "red", segments=8, rings=5)
    return _one(m, "everyday")


def pie():
    m = Mesh("Parcel")
    m.cyl(0.8, 0.25, (0, 0, -0.1), "tan", segments=28, r2=0.7, rot=(180, 0, 0), bevel=0.04)
    m.cyl(0.72, 0.05, (0, 0, 0.04), "purple", segments=28, bevel=0)  # filling
    for k in range(-2, 3):  # lattice
        m.box((0.1, 1.3 * math.sqrt(1 - (k * 0.25 / 0.72) ** 2), 0.05), (k * 0.25, 0, 0.08), "tan", bevel=0.02)
        m.box((1.3 * math.sqrt(1 - (k * 0.25 / 0.72) ** 2), 0.1, 0.05), (0, k * 0.25, 0.1), "tan", bevel=0.02)
    ring = [(math.cos(a) * 0.76, math.sin(a) * 0.76, 0.05) for a in (k / 28 * math.tau for k in range(29))]
    m.sweep(ring, 0.07, "tan", segments=6)
    return _one(m, "everyday")


def watermelon():
    m = Mesh("Parcel")
    m.sphere(0.7, (0, 0, 0), "darkgreen", scale=(1.3, 1, 0.95), segments=20, rings=12)
    for k in range(8):  # light stripes running pole to pole, on the skin (not fins through it)
        a = k / 8 * math.tau
        pts = [(math.cos(a) * math.sin(t) * 0.91, math.sin(a) * math.sin(t) * 0.705, math.cos(t) * 0.67) for t in (j / 16 * math.pi for j in range(17))]
        m.sweep(pts, 0.05, "green", segments=5)
    return _one(m, "everyday")


def pineapple():
    m = Mesh("Parcel")
    rx, rz, cz = 0.45, 0.63, -0.25
    m.sphere(rx, (0, 0, cz), "orange", scale=(1, 1, rz / rx), segments=10, rings=10)  # faceted skin
    for k in range(24):  # diamond studs on the surface of the ellipsoid
        a = k * 2.4
        z = cz + (-0.75 + (k % 6) * 0.3) * rz
        r = rx * math.sqrt(max(0.0, 1 - ((z - cz) / rz) ** 2))
        m.box((0.08, 0.02, 0.08), (math.cos(a) * r, math.sin(a) * r, z), "brown", rot=(0, 45, math.degrees(a) + 90), bevel=0)
    for k in range(8):
        a = k / 8 * math.tau
        m.cyl(0.08, 0.6 - (k % 2) * 0.15, (math.cos(a) * 0.08, math.sin(a) * 0.08, 0.6), "green", rot=(math.cos(a) * 15, math.sin(a) * 15, 0), segments=4, r2=0.01, bevel=0)
    return _one(m, "everyday")


def milkshake():
    m = Mesh("Parcel")
    m.cyl(0.38, 1.1, (0, 0, -0.2), "glass", segments=20, r2=0.28, rot=(180, 0, 0), bevel=0.03)
    m.cyl(0.33, 0.95, (0, 0, -0.25), "pink", segments=20, r2=0.24, rot=(180, 0, 0), bevel=0)
    m.sphere(0.36, (0, 0, 0.42), "white", scale=(1, 1, 0.6))  # whipped cream
    m.sphere(0.1, (0, 0, 0.68), "red", segments=10, rings=6)
    m.tube((0.15, 0, 0.2), (0.35, 0.05, 1.0), 0.04, "red", segments=6)  # straw
    m.cyl(0.25, 0.08, (0, 0, -0.78), "glass", segments=18, bevel=0.02)
    return _one(m, "everyday")


ASSETS = {
    "Parcel_DragonEgg": dragon_egg,
    "Parcel_UFO": ufo,
    "Parcel_Sarcophagus": sarcophagus,
    "Parcel_Meteorite": meteorite,
    "Parcel_Crown": crown,
    "Parcel_TreasureChest": treasure_chest,
    "Parcel_MagicLamp": magic_lamp,
    "Parcel_TimeMachine": time_machine,
    "Parcel_TRexSkull": trex_skull,
    "Parcel_RobotButler": robot_butler,
    "Parcel_GoldenGoose": golden_goose,
    "Parcel_Jetpack": jetpack,
    "Parcel_CrystalBall": crystal_ball,
    "Parcel_Throne": throne,
    "Parcel_SharkTank": shark_tank,
    "Parcel_Penguin": penguin,
    "Parcel_IceSculpture": ice_sculpture,
    "Parcel_Snowman": snowman,
    "Parcel_KnightArmour": knight_armour,
    "Parcel_DiscoBall": disco_ball,
    "Parcel_Jukebox": jukebox,
    "Parcel_ArcadeMachine": arcade_machine,
    "Parcel_Telescope": telescope,
    "Parcel_Harp": harp,
    "Parcel_GrandfatherClock": grandfather_clock,
    "Parcel_GumballMachine": gumball_machine,
    "Parcel_Totem": totem,
    "Parcel_Firework": firework,
    "Parcel_SpaceHelmet": space_helmet,
    "Parcel_Chandelier": chandelier,
    "Parcel_Globe": globe,
    "Parcel_Mannequin": mannequin,
    "Parcel_Saxophone": saxophone,
    "Parcel_DrumKit": drum_kit,
    "Parcel_Cannon": cannon,
    "Parcel_Anchor": anchor,
    "Parcel_ShipInBottle": ship_in_bottle,
    "Parcel_Gargoyle": gargoyle,
    "Parcel_Parrot": parrot,
    "Parcel_Tortoise": tortoise,
    "Parcel_Octopus": octopus,
    "Parcel_PinballMachine": pinball_machine,
    "Parcel_RobotDog": robot_dog,
    "Parcel_GrandTrophy": grand_trophy,
    "Parcel_SatelliteDish": satellite_dish,
    "Parcel_Hoverboard": hoverboard,
    "Parcel_MammothTusk": mammoth_tusk,
    "Parcel_Bagpipes": bagpipes,
    "Parcel_Guitar": guitar,
    "Parcel_Skateboard": skateboard,
    "Parcel_Surfboard": surfboard,
    "Parcel_GamingPC": gaming_pc,
    "Parcel_Goldfish": goldfish,
    "Parcel_WeddingCake": wedding_cake,
    "Parcel_Beehive": beehive,
    "Parcel_Bonsai": bonsai,
    "Parcel_LavaLamp": lava_lamp,
    "Parcel_NeonSign": neon_sign,
    "Parcel_Trophy": trophy,
    "Parcel_Microwave": microwave,
    "Parcel_Typewriter": typewriter,
    "Parcel_Gramophone": gramophone,
    "Parcel_Camera": camera,
    "Parcel_Drone": drone,
    "Parcel_Keyboard": keyboard,
    "Parcel_Violin": violin,
    "Parcel_Trumpet": trumpet,
    "Parcel_Accordion": accordion,
    "Parcel_BeanBag": bean_bag,
    "Parcel_Armchair": armchair,
    "Parcel_Bookshelf": bookshelf,
    "Parcel_WashingMachine": washing_machine,
    "Parcel_RockingHorse": rocking_horse,
    "Parcel_Dollhouse": dollhouse,
    "Parcel_IceCreamTub": ice_cream_tub,
    "Parcel_FrozenTurkey": frozen_turkey,
    "Parcel_Lobster": lobster,
    "Parcel_CheeseWheel": cheese_wheel,
    "Parcel_Balloons": balloons,
    "Parcel_Pinata": pinata,
    "Parcel_Kite": kite,
    "Parcel_SnowGlobe": snow_globe,
    "Parcel_ModelShip": model_ship,
    "Parcel_RobotToy": robot_toy,
    "Parcel_DinoPlush": dino_plush,
    "Parcel_HamsterCage": hamster_cage,
    "Parcel_PuppyBasket": puppy_basket,
    "Parcel_KittenBox": kitten_box,
    "Parcel_Birdcage": birdcage,
    "Parcel_Cactus": cactus,
    "Parcel_CoffeeMachine": coffee_machine,
    "Parcel_Amp": amp,
    "Parcel_TennisRacket": tennis_racket,
    "Parcel_GolfBag": golf_bag,
    "Parcel_Snowboard": snowboard,
    "Parcel_Rollerskates": rollerskates,
    "Parcel_Mirror": mirror,
    "Parcel_Painting": painting,
    "Parcel_Bust": bust,
    "Parcel_ChessSet": chess_set,
    "Parcel_Easel": easel,
    "Parcel_RoboVac": robovac,
    "Parcel_Ukulele": ukulele,
    "Parcel_Mug": mug,
    "Parcel_Books": books,
    "Parcel_PlantPot": plant_pot,
    "Parcel_DeskLamp": desk_lamp,
    "Parcel_ShoeBox": shoe_box,
    "Parcel_Football": football,
    "Parcel_Basketball": basketball,
    "Parcel_Toaster": toaster,
    "Parcel_Kettle": kettle,
    "Parcel_Teapot": teapot,
    "Parcel_Clock": clock,
    "Parcel_Radio": radio,
    "Parcel_Phone": phone,
    "Parcel_Headphones": headphones,
    "Parcel_Backpack": backpack,
    "Parcel_Suitcase": suitcase,
    "Parcel_Umbrella": umbrella,
    "Parcel_Bucket": bucket,
    "Parcel_WateringCan": watering_can,
    "Parcel_Toolbox": toolbox,
    "Parcel_PaintTin": paint_tin,
    "Parcel_Lunchbox": lunchbox,
    "Parcel_Flask": flask,
    "Parcel_Bread": bread,
    "Parcel_Baguette": baguette,
    "Parcel_Donuts": donuts,
    "Parcel_Burger": burger,
    "Parcel_Sushi": sushi,
    "Parcel_Taco": taco,
    "Parcel_HotDog": hot_dog,
    "Parcel_FruitBasket": fruit_basket,
    "Parcel_MilkCrate": milk_crate,
    "Parcel_Eggs": eggs,
    "Parcel_Flowers": flowers,
    "Parcel_Candle": candle,
    "Parcel_Fan": fan,
    "Parcel_RubberDuck": rubber_duck,
    "Parcel_Plunger": plunger,
    "Parcel_TrafficCone": traffic_cone,
    "Parcel_Extinguisher": extinguisher,
    "Parcel_LaundryBasket": laundry_basket,
    "Parcel_DogBed": dog_bed,
    "Parcel_BoardGame": board_game,
    "Parcel_Jigsaw": jigsaw,
    "Parcel_PuzzleCube": puzzle_cube,
    "Parcel_AlarmClock": alarm_clock,
    "Parcel_PiggyBank": piggy_bank,
    "Parcel_Gnome": gnome,
    "Parcel_Birdhouse": birdhouse,
    "Parcel_HatBox": hat_box,
    "Parcel_Sneakers": sneakers,
    "Parcel_Perfume": perfume,
    "Parcel_Plates": plates,
    "Parcel_Teacups": teacups,
    "Parcel_LightBulbs": light_bulbs,
    "Parcel_Shovel": shovel,
    "Parcel_Rake": rake,
    "Parcel_Broom": broom,
    "Parcel_Ladder": ladder,
    "Parcel_BikeHelmet": bike_helmet,
    "Parcel_TennisBalls": tennis_balls,
    "Parcel_Hairdryer": hairdryer,
    "Parcel_Iron": iron,
    "Parcel_Blender": blender,
    "Parcel_RiceCooker": rice_cooker,
    "Parcel_FishingRod": fishing_rod,
    "Parcel_SleepingBag": sleeping_bag,
    "Parcel_BeachBall": beach_ball,
    "Parcel_SandBucket": sand_bucket,
    "Parcel_Cereal": cereal,
    "Parcel_PastaJar": pasta_jar,
    "Parcel_HoneyJar": honey_jar,
    "Parcel_CookieJar": cookie_jar,
    "Parcel_Popcorn": popcorn,
    "Parcel_Cupcakes": cupcakes,
    "Parcel_Pie": pie,
    "Parcel_Watermelon": watermelon,
    "Parcel_Pineapple": pineapple,
    "Parcel_Milkshake": milkshake,
}
