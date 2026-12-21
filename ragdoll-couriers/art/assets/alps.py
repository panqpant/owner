"""The mountain and desert scenery kit (vault: Greybox, "Mountain and desert fill"), one FBX. world_scenery.alps places it.

python art/assets/alps.py [--preview]
Writes art/export/alps.fbx and alps.json (each mesh's centre, which world_scenery reads). Feet at z = 0, front +Y.
"""
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lib  # noqa: E402
from lib import Mesh  # noqa: E402


def snow_pine():
    m = Mesh("Alp_SnowPine")
    m.cyl(0.55, 2.4, (0, 0, 1.0), "darkbrown", segments=6, bevel=0)
    for k, (r, h, z) in enumerate(((3.4, 3.8, 3.2), (2.7, 3.4, 5.6), (1.9, 3.2, 7.9), (1.1, 2.6, 10.0))):
        m.cyl(r, h, (0, 0, z), "darkgreen", segments=8, r2=0.25, bevel=0)
        m.cyl(r * 0.72, h * 0.74, (0.12, 0.08, z + h * 0.19), "white", segments=8, r2=0.2, bevel=0, rot=(0, 0, 20 * k))
    return m.done()


def spire(name, seed, towers):
    """A knot of pale rock towers, Dolomites fashion: sheer, blocky and broken-topped, with snow lying on the shelves."""
    rng = random.Random(seed)
    m = Mesh(name)
    for x, y, r, h in towers:
        z, rr, n = -3.0, r, 5
        cx, cy = x, y
        for k in range(n):
            hh = (h + 3) / n * rng.uniform(0.8, 1.25)
            r2 = rr * (rng.uniform(0.84, 0.97) if k < n - 1 else 0.5)
            turn = (0, 0, rng.uniform(0, 72))
            sides = rng.choice((5, 6, 7))
            m.cyl(rr, hh, (cx, cy, z + hh / 2), ("stone", "concrete", "lightgrey")[k % 3], segments=sides, r2=r2, bevel=0, rot=turn)
            z += hh * 0.97
            step = rng.uniform(0.62, 0.9)  # each block set back off-centre: a shelf on one side, sheer on the other
            a = rng.uniform(0, math.tau)
            off = r2 * (1 - step) * 0.8
            m.cyl(r2 * 1.02, 0.8, (cx, cy, z + 0.1), "white", segments=sides, r2=r2 * 0.86, bevel=0, rot=turn)
            cx, cy, rr = cx + math.cos(a) * off, cy + math.sin(a) * off, r2 * step
        for q in range(3):  # a broken crown
            a = q * 2.1 + seed
            m.cyl(rr * 0.7, h * 0.11, (cx + math.cos(a) * rr * 0.5, cy + math.sin(a) * rr * 0.5, z + h * 0.03 * q), ("concrete", "white", "stone")[q], segments=5, r2=0.3, bevel=0)
    for k in range(7):  # scree round the foot
        a = k / 7 * math.tau + rng.random()
        d = max(math.hypot(x, y) + r for x, y, r, _ in towers) * rng.uniform(0.85, 1.1)
        m.rock(rng.uniform(1.4, 3.2), (math.cos(a) * d, math.sin(a) * d, 0.3), "stone", seed=seed + k, subdivisions=1)
    for v in m.bm.verts:  # knock every corner about, the same way for the copies that share it
        t = random.Random(hash((round(v.co.x, 2), round(v.co.y, 2), round(v.co.z, 2), seed)))
        v.co.x += t.uniform(-0.9, 0.9)
        v.co.y += t.uniform(-0.9, 0.9)
        v.co.z += t.uniform(-0.5, 0.5) if v.co.z > 0 else 0
    return m.done(sharp=20)


def igloo():
    m = Mesh("Alp_Igloo")
    m.sphere(5, (0, 0, 0), "white", scale=(1, 1, 0.92), segments=16, rings=10)
    for z, r in ((1.5, 4.88), (3.0, 4.02)):  # block courses
        m.cyl(r + 0.05, 0.16, (0, 0, z), "skyblue", segments=16, bevel=0)
    m.cyl(2.1, 4.2, (0, 5.2, 0.4), "white", segments=12, rot=(90, 0, 0), bevel=0)
    m.cyl(1.5, 0.2, (0, 7.35, 0.4), "navy", segments=12, rot=(90, 0, 0), bevel=0)
    return m.done()


def snowman():
    m = Mesh("Alp_Snowman")
    for r, z in ((1.7, 1.4), (1.25, 3.7), (0.85, 5.4)):
        m.sphere(r, (0, 0, z), "white", segments=10, rings=7)
    m.cyl(0.18, 0.95, (0, 1.15, 5.4), "orange", segments=6, r2=0.03, rot=(-90, 0, 0), bevel=0)
    for sx in (-1, 1):
        m.sphere(0.13, (sx * 0.3, 0.76, 5.65), "black", segments=6, rings=4)
        m.tube((sx * 1.1, 0, 3.9), (sx * 2.5, 0.2, 4.9), 0.1, "darkbrown", segments=4)
    m.cyl(1.0, 0.28, (0, 0, 4.7), "red", segments=10, bevel=0)  # scarf
    m.box((0.4, 0.2, 1.4), (0.55, 0.95, 4.0), "red", bevel=0)
    m.cyl(1.0, 0.14, (0, 0, 6.1), "black", segments=10, bevel=0)
    m.cyl(0.66, 1.0, (0, 0, 6.6), "black", segments=10, bevel=0)
    return m.done()


def ski_gate(name, colour):
    m = Mesh(name)
    for x in (-3, 3):
        m.cyl(0.14, 6, (x, 0, 3), colour, segments=6, bevel=0)
    m.box((6, 0.12, 2), (0, 0, 4.7), colour, bevel=0)
    m.box((6, 0.16, 0.4), (0, 0, 4.7), "white", bevel=0)
    return m.done()


def hay_hut():
    m = Mesh("Alp_HayHut")
    m.box((9, 7, 1.0), (0, 0, 0.3), "stone", bevel=0)
    for k in range(5):  # logs, crossed at the corners
        z = 1.35 + k * 1.05
        for s in (-1, 1):
            m.cyl(0.55, 9.6, (0, s * 3, z), "brown" if k % 2 else "wood", segments=6, rot=(0, 90, 0), bevel=0)
            m.cyl(0.55, 7.4, (s * 4, 0, z + 0.4), "brown", segments=6, rot=(90, 0, 0), bevel=0)
    m.box((3, 0.3, 3.4), (0, 3.6, 2.6), "darkbrown", bevel=0)
    m.box((2.4, 0.5, 2.6), (0, 3.7, 2.4), "yellow", bevel=0)  # hay in the doorway
    for s in (-1, 1):
        m.box((11.6, 5.6, 0.5), (0, s * 2.25, 7.9), "darkbrown", rot=(-s * 34, 0, 0), bevel=0)
    for s in (-1, 1):
        m.box((8.4, 0.3, 1.5), (0, s * 1.5, 6.9), "wood", bevel=0)
    for x, y in ((-3, 1.5), (2, -1.6), (4, 1.8), (-1, -2.6)):  # stones that hold the roof down
        m.rock(0.5, (x, y, 9.35 - abs(y) * 0.67), "stone", seed=int(x * 3 + 20), subdivisions=1)
    return m.done()


def cow():
    m = Mesh("Alp_Cow")
    m.box((2.1, 4.4, 2.2), (0, 0, 3.0), "white", bevel=0.5, segments=1)
    for x, y, z, s in ((0.9, 0.9, 3.3, 0.85), (-0.95, -0.7, 3.2, 0.95), (0.7, -1.6, 3.7, 0.7), (-0.6, 1.5, 3.8, 0.6)):
        m.sphere(s, (x * 0.72, y, z), "brown", segments=8, rings=6)
    m.box((1.3, 1.6, 1.5), (0, 2.9, 3.9), "brown", bevel=0.3, segments=1)
    m.box((1.1, 0.5, 0.8), (0, 3.75, 3.5), "skin", bevel=0.2, segments=1)
    for s in (-1, 1):
        m.cyl(0.13, 0.7, (s * 0.65, 2.7, 4.9), "cream", segments=5, r2=0.03, rot=(0, s * 30, 0), bevel=0)
        m.sphere(0.13, (s * 0.45, 3.68, 4.2), "black", segments=6, rings=4)
        for y in (-1.5, 1.5):
            m.cyl(0.28, 2.0, (s * 0.7, y, 1.0), "white", segments=6, bevel=0)
    m.sphere(0.34, (0, 2.5, 2.6), "gold", segments=8, rings=6)  # her bell
    m.tube((0, -2.2, 3.7), (0.2, -2.7, 1.8), 0.1, "brown", segments=4)
    return m.done()


def cairn():
    m = Mesh("Alp_Cairn")
    z = 0
    for k, r in enumerate((2.4, 2.0, 1.6, 1.2, 0.8, 0.5)):
        m.rock(r, (0.15 * (-1) ** k, 0.1 * k % 0.3, z + r * 0.42), "stone" if k % 2 else "concrete", scale=(1, 0.95, 0.5), seed=k + 3, subdivisions=1)
        z += r * 0.86
    m.cyl(0.1, 5, (0.4, 0, z + 1.4), "darkbrown", segments=5, bevel=0)
    for k, c in enumerate(("blue", "white", "red", "green", "yellow")):  # a string of flags
        m.box((1.0, 0.06, 0.8), (0.95 + k * 1.0, 0, z + 3.3 - k * 0.5), c, rot=(0, 27, 0), bevel=0)
    return m.done()


def flowers():
    m = Mesh("Alp_Flowers")
    rng = random.Random(4)
    for k in range(30):
        a, d = rng.uniform(0, math.tau), 7 * math.sqrt(rng.random())
        x, y, h = math.cos(a) * d, math.sin(a) * d, rng.uniform(0.7, 1.4)
        m.cyl(0.07, h, (x, y, h / 2), "green", segments=3, bevel=0)
        m.cyl(0.4, 0.22, (x, y, h), ("pink", "yellow", "white", "purple", "red")[k % 5], segments=6, r2=0.18, bevel=0)
    return m.done()


def ice():
    m = Mesh("Alp_Ice")
    rng = random.Random(9)
    for k in range(8):
        a, d = k * 0.785 + rng.random() * 0.4, 0 if k == 0 else rng.uniform(2, 4.2)
        h = 13 if k == 0 else rng.uniform(4, 9)
        m.cyl(1.5 if k == 0 else rng.uniform(0.7, 1.2), h, (math.cos(a) * d, math.sin(a) * d, h / 2 - 0.6), ("neonblue", "skyblue", "white")[k % 3],
              segments=5, r2=0.08, rot=(math.sin(a) * -d * 5, math.cos(a) * d * 5, k * 31), bevel=0)
    return m.done()


def cactus():
    m = Mesh("Alp_Cactus")
    def limb(a, b, r):
        m.tube(a, b, r, "darkgreen", segments=8)
        m.sphere(r, b, "darkgreen", segments=8, rings=6)
    limb((0, 0, -0.5), (0, 0, 9.5), 1.1)
    limb((0, 0, 4), (3, 0, 4.4), 0.7)
    limb((3, 0, 4.4), (3, 0, 8), 0.7)
    limb((0, 0, 5.4), (-2.7, 0, 5.8), 0.62)
    limb((-2.7, 0, 5.8), (-2.7, 0, 8.4), 0.62)
    for x, z in ((0, 10.7), (3, 8.8), (-2.7, 9.1)):
        m.cyl(0.5, 0.5, (x, 0, z), "pink", segments=6, r2=0.8, bevel=0)
    return m.done()


def arch():
    """A red rock arch, 26 studs wide and 17 high inside: ride through it."""
    m = Mesh("Alp_Arch")
    n = 9
    pts = [(math.cos(math.pi * k / n) * 17, 0, max(-3, math.sin(math.pi * k / n) * 21)) for k in range(n + 1)]
    for k, (a, b) in enumerate(zip(pts, pts[1:])):
        c = [(a[i] + b[i]) / 2 for i in range(3)]
        ln = math.dist(a, b) + 3.4
        ang = math.degrees(math.atan2(b[0] - a[0], b[2] - a[2]))
        wide = 6.6 - 2.2 * math.sin(math.pi * (k + 0.5) / n)
        m.box((wide, wide * 1.35, ln), c, ("rust", "pumpkin", "tan")[k % 3], rot=(0, ang, 0), bevel=0.9, segments=1)
    for s in (-1, 1):
        for k in range(3):
            m.rock(2.8 - k * 0.6, (s * (20 + k * 2.4), 3 - k * 3, 0.4), "rust", seed=k + 11 * s + 20, subdivisions=1)
    return m.done()


lib.reset()
objs = [snow_pine(),
        spire("Alp_SpireA", 3, ((0, 0, 13, 58), (14, 4, 10, 38), (-13, -3, 9, 44), (3, 14, 7, 20))),
        spire("Alp_SpireB", 8, ((0, 0, 11, 40), (-13, 5, 10, 52), (12, -6, 8, 26))),
        igloo(), snowman(), ski_gate("Alp_GateRed", "red"), ski_gate("Alp_GateBlue", "blue"),
        hay_hut(), cow(), cairn(), flowers(), ice(), cactus(), arch()]
info = lib.export("alps", objs)
print({k: v["triangles"] for k, v in info["parts"].items()})
if "--preview" in sys.argv:
    x = 0
    for o in objs:
        w = o.dimensions.x / 2 + 3
        x += w
        o.location = (x, 0, 0)
        x += w
    from mathutils import Euler, Vector
    import bpy
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_EEVEE"
    sc.render.resolution_x, sc.render.resolution_y = 1800, 520
    w = bpy.data.worlds.new("w")
    w.color = (0.55, 0.7, 0.9)
    sc.world = w
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy, sun.rotation_euler = 4, Euler((math.radians(48), 0, math.radians(150)))
    sc.collection.objects.link(sun)
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.type, cam.data.ortho_scale, cam.data.clip_end = "ORTHO", x * 1.02, 5000
    at = Vector((x / 2, 0, 22))
    cam.location = at + Vector((0, 600, 160))
    cam.rotation_euler = (at - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(cam)
    sc.camera = cam
    sc.render.filepath = os.path.join(lib.PREVIEWS, "alps.png")
    bpy.ops.render.render(write_still=True)
