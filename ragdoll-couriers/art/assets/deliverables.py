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
    m = Mesh("Parcel")
    outline = [(-0.55, -2.2), (0.55, -2.2), (0.75, 1.2), (0.62, 2.2), (-0.62, 2.2), (-0.75, 1.2)]
    m.prism(outline, 0.55, "gold", thickness=1.1)
    m.prism([(x * 0.86, y * 0.95) for x, y in outline], 0.6, "blue", thickness=0.1)  # lid inlay
    m.box((1.35, 0.9, 0.3), (0, 1.62, 0.66), "blue", bevel=0.1)  # headdress (nemes)
    for k in range(6):
        m.box((1.37, 0.07, 0.31), (0, 1.25 + k * 0.15, 0.665), "gold", bevel=0)  # its stripes
    m.box((1.0, 1.3, 0.25), (0, 0.1, 0.62), "gold", bevel=0.1)  # body raised under the lid
    m.sphere(0.5, (0, 1.65, 0.9), "gold", scale=(0.95, 1.0, 0.6))  # the face
    for sx in (-1, 1):
        m.sphere(0.09, (sx * 0.18, 1.85, 1.15), "black", scale=(1.7, 1, 0.6), segments=8, rings=5)  # eyes
        m.box((0.32, 0.05, 0.06), (sx * 0.18, 1.83, 1.19), "blue", rot=(0, sx * 8, 0), bevel=0.01)  # kohl lines
        m.box((0.22, 1.0, 0.16), (sx * 0.2, 0.55, 0.7), "gold", rot=(0, 0, sx * 32), bevel=0.06)  # crossed arms
    m.box((0.14, 0.3, 0.12), (0, 1.38, 0.8), "blue", bevel=0.03)  # beard
    for k in range(4):
        m.box((0.9, 0.08, 0.05), (0, -0.3 - k * 0.4, 0.62), "red", bevel=0)  # hieroglyph bands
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
}
