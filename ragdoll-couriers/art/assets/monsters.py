"""The things that chase you (vault: Special Deliveries): the giant goose, the mother dragon, the UFO and a meteor.

python art/assets/monsters.py [--preview]
Writes art/export/import/monsters.fbx and src/shared/MonsterSpecs.luau (where each moving part sits and turns).
Built small, exported at the size below; feet or belly at z = 0, front +Y.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lib  # noqa: E402  (bpy first)
from lib import Mesh, uv_of  # noqa: E402
import bmesh  # noqa: E402
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

SCALE = {"Goose": 10.0, "Dragon": 5.0, "Ufo": 9.0, "Meteor": 3.0}
JOINTS = {}  # part -> the point it turns about, in the model's own space
ORDER = {}


def blob(m, balls, colour, res=0.16):
    """One smooth skin over overlapping balls ((x, y, z), radius, (sx, sy, sz)); `colour` is a name or f(centre, normal)."""
    data = bpy.data.metaballs.new("blob")
    data.resolution = res
    data.threshold = 0.05
    for at, r, s in balls:
        e = data.elements.new(type="ELLIPSOID")
        e.co, e.radius, e.stiffness = at, r * 1.22, 2.0
        e.size_x, e.size_y, e.size_z = s
    o = bpy.data.objects.new("blob", data)
    bpy.context.scene.collection.objects.link(o)
    bpy.context.view_layer.update()
    me = bpy.data.meshes.new_from_object(o.evaluated_get(bpy.context.evaluated_depsgraph_get()))
    bpy.data.objects.remove(o)
    tmp = bmesh.new()
    tmp.from_mesh(me)
    bmesh.ops.smooth_vert(tmp, verts=tmp.verts, factor=0.5, use_axis_x=True, use_axis_y=True, use_axis_z=True)
    bmesh.ops.triangulate(tmp, faces=tmp.faces[:])
    tmp.normal_update()
    uv = tmp.loops.layers.uv.get("UVMap") or tmp.loops.layers.uv.new("UVMap")
    for f in tmp.faces:
        name = colour if isinstance(colour, str) else colour(f.calc_center_median(), f.normal)
        for loop in f.loops:
            loop[uv].uv = uv_of(name)
    out = bpy.data.meshes.new("blob")
    tmp.to_mesh(out)
    tmp.free()
    m.bm.from_mesh(out)


def chain(points, r0, r1, n=9):
    """Balls along a bending path, for necks and tails."""
    pts = [Vector(p) for p in points]
    out = []
    for k in range(n):
        t = k / (n - 1) * (len(pts) - 1)
        i = min(int(t), len(pts) - 2)
        out.append((tuple(pts[i].lerp(pts[i + 1], t - i)), r0 + (r1 - r0) * k / (n - 1), (1, 1, 1)))
    return out


def part(kind, name, joint):
    m = Mesh(f"{kind}_{name}")
    JOINTS[m.name] = joint
    ORDER.setdefault(kind, []).append(m)
    return m


def angry_eye(m, sx, at, r):
    x, y, z = at
    m.sphere(r, (sx * x, y, z), "white", segments=14, rings=10)
    m.sphere(r * 0.5, (sx * (x + r * 0.45), y + r * 0.72, z), "black", segments=10, rings=7)
    m.sphere(r * 0.16, (sx * (x + r * 0.5), y + r * 1.1, z + r * 0.25), "white", segments=6, rings=5)
    m.box((r * 2.1, r * 0.9, r * 0.5), (sx * (x + r * 0.05), y + r * 0.35, z + r * 0.85), "charcoal", rot=(-12, sx * -28, 0), bevel=0.05)


def goose():
    m = part("Goose", "Body", (0, 0, 4.4))
    blob(m, [
        ((0, 0.2, 4.4), 1.9, (1.0, 1.35, 0.95)),
        ((0, -1.4, 4.6), 1.5, (0.95, 1.2, 0.85)),
        ((0, 1.6, 4.7), 1.35, (0.95, 1, 1)),
        ((0, -2.9, 5.2), 0.75, (1.1, 1.4, 0.7)),
        ((0, -3.7, 5.75), 0.42, (1.3, 1.4, 0.6)),
    ], lambda c, n: "lightgrey" if c.y < -2.7 and c.z > 5.0 else "white")
    for sx in (-1, 0, 1):  # tail feathers
        m.sphere(0.5, (sx * 0.42, -4.1, 6.0 - abs(sx) * 0.12), "grey" if sx else "lightgrey", scale=(0.5, 1.5, 0.22), rot=(-28, 0, sx * -22), segments=10, rings=7)

    m = part("Goose", "Head", (0, 1.7, 5.1))
    neck = [(0, 1.6, 4.9), (0, 2.35, 5.7), (0, 2.25, 6.7), (0, 2.1, 7.6), (0, 2.45, 8.35)]
    blob(m, chain(neck, 1.0, 0.62, 11) + [((0, 2.75, 8.5), 0.86, (0.95, 1.15, 0.95))], "white", 0.13)
    # beak, open mid-honk, with the teeth real geese have
    for z, tilt, top in ((8.42, 6, True), (7.98, -20, False)):
        m.cyl(0.52 if top else 0.42, 1.5, (0, 3.95 if top else 3.75, z), "orange", rot=(-90 + tilt, 0, 0), r2=0.2, segments=16, bevel=0.06)
    m.sphere(0.3, (0, 4.6, 8.5), "neonorange", scale=(1, 0.9, 0.6), segments=10, rings=7)
    m.sphere(0.3, (0, 3.6, 8.14), "magenta", scale=(0.8, 1.7, 0.35), rot=(-14, 0, 0), segments=10, rings=7)
    for sx in (-1, 1):
        for k in range(4):
            m.cyl(0.07, 0.2, (sx * (0.36 - k * 0.05), 3.5 + k * 0.28, 8.13 - k * 0.015), "white", rot=(180, 0, 0), r2=0.01, segments=5, bevel=0)
        angry_eye(m, sx, (0.62, 3.0, 8.82), 0.27)
        m.sphere(0.05, (sx * 0.16, 4.35, 8.72), "charcoal", segments=6, rings=4)
    # a courier's cap, not its own
    m.sphere(0.72, (0, 2.5, 9.18), "red", scale=(1, 1.08, 0.62), segments=18, rings=10)
    m.cyl(0.74, 0.16, (0, 2.5, 9.14), "white", segments=20, bevel=0.03)
    m.sphere(0.62, (0, 3.22, 9.14), "red", scale=(0.95, 0.85, 0.14), rot=(-8, 0, 0), segments=16, rings=7)
    m.sphere(0.1, (0, 2.5, 9.62), "white", segments=8, rings=6)

    for sx, side in ((-1, "L"), (1, "R")):
        m = part("Goose", "Wing" + side, (sx * 1.55, 1.1, 5.2))
        blob(m, [
            ((sx * 1.85, 0.5, 4.95), 0.95, (0.42, 1.25, 1)),
            ((sx * 1.95, -0.9, 4.85), 0.85, (0.36, 1.5, 0.85)),
            ((sx * 1.85, -2.3, 4.95), 0.5, (0.36, 1.6, 0.7)),
        ], lambda c, n: "charcoal" if c.y < -2.1 else ("grey" if c.y < -0.9 else "lightgrey"), 0.14)
        m = part("Goose", "Leg" + side, (sx * 0.85, -0.2, 3.3))
        m.sphere(0.62, (sx * 0.85, -0.2, 2.95), "white", scale=(0.9, 1, 1.15), segments=14, rings=9)
        m.cyl(0.24, 2.7, (sx * 0.85, -0.2, 1.4), "orange", segments=12, r2=0.27, bevel=0.03)
        m.sphere(0.33, (sx * 0.85, -0.2, 1.55), "neonorange", segments=10, rings=7)
        foot = [(sx * 0.85, -0.65)] + [(sx * 0.85 + math.sin(a) * 1.55, -0.2 + math.cos(a) * 1.55) if k % 2 == 0 else (sx * 0.85 + math.sin(a) * 1.15, -0.2 + math.cos(a) * 1.15) for k, a in enumerate((-0.62, -0.31, 0, 0.31, 0.62))]
        m.prism(foot, 0.2, "orange", 0.2)
        for a in (-0.62, 0, 0.62):
            tip = (sx * 0.85 + math.sin(a) * 1.5, -0.2 + math.cos(a) * 1.5, 0.2)
            m.tube((sx * 0.85, -0.2, 0.32), tip, 0.13, "neonorange", 8)
            m.cyl(0.12, 0.35, (tip[0] + math.sin(a) * 0.12, tip[1] + math.cos(a) * 0.12, 0.17), "charcoal", rot=(-100, 0, -math.degrees(a)), r2=0.02, segments=7, bevel=0)


def dragon():
    def skin(c, n):
        if n.z < -0.45 and abs(c.x) < 1.3:
            return "tape"
        return "darkgreen" if math.sin(c.y * 5.2 + c.x * 2) > 0.72 and n.z > 0.1 else "green"

    m = part("Dragon", "Body", (0, 0, 2.6))
    blob(m, [((0, 0.6, 2.6), 1.35, (1.05, 1.25, 0.95)), ((0, -1.0, 2.5), 1.2, (1, 1.35, 0.9)), ((0, -2.4, 2.45), 0.75, (1, 1.3, 0.9))], skin, 0.13)
    for k in range(6):
        y = 1.3 - k * 0.72
        m.cyl(0.24 - abs(k - 2) * 0.02, 0.8 - abs(k - 2) * 0.08, (0, y, 3.95 - abs(k - 1.5) * 0.13), "orange", rot=(18, 0, 0), r2=0.02, segments=6, bevel=0)
    for sx in (-1, 1):  # legs tucked for flight, claws out
        for y, s in ((1.0, 0.85), (-1.5, 1.0)):
            m.sphere(0.5 * s, (sx * 0.95, y, 1.85), "green", scale=(0.8, 1.2, 1.2), rot=(25, 0, 0), segments=12, rings=8)
            m.tube((sx * 1.0, y - 0.1, 1.6), (sx * 1.1, y - 0.75, 0.95), 0.2 * s, "darkgreen", 8)
            for k in (-1, 0, 1):
                m.cyl(0.09, 0.42, (sx * 1.1 + k * 0.17, y - 0.62, 0.72), "cream", rot=(150, 0, k * -14), r2=0.01, segments=6, bevel=0)

    m = part("Dragon", "Head", (0, 1.7, 3.1))
    blob(m, chain([(0, 1.4, 2.95), (0, 2.5, 3.5), (0, 3.3, 4.3), (0, 4.0, 4.6)], 0.85, 0.6, 10)
         + [((0, 4.35, 4.7), 0.78, (1.05, 1.1, 0.85)), ((0, 5.35, 4.52), 0.5, (1.15, 1.45, 0.62))], skin, 0.11)
    m.sphere(0.5, (0, 5.05, 3.98), "green", scale=(0.95, 1.7, 0.34), rot=(-16, 0, 0), segments=14, rings=8)  # jaw
    m.sphere(0.4, (0, 5.15, 4.14), "red", scale=(0.9, 1.7, 0.22), rot=(-14, 0, 0), segments=12, rings=7)
    for sx in (-1, 1):
        for k in range(5):
            m.cyl(0.08, 0.32, (sx * (0.46 - k * 0.05), 4.85 + k * 0.26, 4.26), "white", rot=(180, 0, 0), r2=0.005, segments=6, bevel=0)
            if k < 4:
                m.cyl(0.07, 0.24, (sx * (0.4 - k * 0.05), 4.9 + k * 0.25, 4.1 - k * 0.05), "white", r2=0.005, segments=6, bevel=0)
        angry_eye(m, sx, (0.55, 4.75, 5.12), 0.24)
        m.sphere(0.1, (sx * 0.24, 6.0, 4.74), "black", segments=7, rings=5)
        m.sweep([(sx * 0.4, 4.05, 5.2), (sx * 0.62, 3.5, 5.75), (sx * 0.7, 2.9, 6.0)], 0.17, "cream", 8)
        m.cyl(0.17, 0.6, (sx * 0.72, 2.62, 6.08), "cream", rot=(82, 0, sx * -8), r2=0.01, segments=8, bevel=0)
        m.sphere(0.4, (sx * 0.95, 4.0, 4.75), "orange", scale=(1.1, 0.3, 0.6), rot=(0, sx * -20, sx * 35), segments=8, rings=6)  # ear frills
    for k in range(4):
        m.cyl(0.18, 0.55, (0, 3.7 - k * 0.55, 5.35 - k * 0.42), "orange", rot=(38, 0, 0), r2=0.02, segments=6, bevel=0)

    m = part("Dragon", "Tail", (0, -2.7, 2.5))
    blob(m, chain([(0, -2.6, 2.45), (0, -4.0, 2.35), (0, -5.4, 2.6), (0, -6.6, 3.1)], 0.7, 0.2, 11), skin, 0.11)
    for k in range(5):
        m.cyl(0.17, 0.5 - k * 0.04, (0, -3.2 - k * 0.68, 3.12 + max(0, k - 1) * 0.02), "orange", rot=(22, 0, 0), r2=0.02, segments=6, bevel=0)
    m.prism([(0, -7.9), (0.75, -6.8), (0.2, -6.55), (-0.2, -6.55), (-0.75, -6.8)], 3.25, "orange", 0.16)

    for sx, side in ((-1, "L"), (1, "R")):
        m = part("Dragon", "Wing" + side, (sx * 0.9, 0.9, 3.4))
        wrist = (sx * 3.2, 1.9, 4.3)
        m.sweep([(sx * 0.8, 0.9, 3.4), (sx * 2.0, 1.2, 4.1), wrist], 0.2, "darkgreen", 8)
        tips = [(sx * 6.6, 1.2, 3.9), (sx * 6.0, -0.9, 3.7), (sx * 4.3, -2.2, 3.5), (sx * 2.3, -2.4, 3.3)]
        for t in tips:
            m.tube(wrist, t, 0.1, "darkgreen", 7)
        m.cyl(0.13, 0.55, (wrist[0], wrist[1] + 0.25, wrist[2] + 0.1), "cream", rot=(-70, 0, 0), r2=0.01, segments=7, bevel=0)
        hinge = (sx * 0.9, -1.5, 3.2)
        rim = tips + [hinge]
        for a, b in zip(rim, rim[1:]):  # membrane, scalloped between the fingers
            mid = (Vector(a) + Vector(b)) / 2
            mid = mid.lerp(Vector(wrist), 0.22)
            for p, q in ((a, tuple(mid)), (tuple(mid), b)):
                m.cap([wrist, p, q] if sx < 0 else [wrist, q, p], "orange", 0.08)
        m.cap([(sx * 0.8, 0.9, 3.4), wrist, hinge] if sx < 0 else [(sx * 0.8, 0.9, 3.4), hinge, wrist], "orange", 0.08)


def ufo():
    m = part("Ufo", "Body", (0, 0, 0.6))
    m.lathe([(0, 0.1), (0.7, 0.1), (0.85, 0.22), (2.0, 0.55), (2.45, 0.78), (2.45, 0.9), (1.9, 1.1), (1.05, 1.3), (0, 1.34)], colour="steel", segments=40)
    m.cyl(0.68, 0.16, (0, 0, 0.1), "neongreen", segments=28, bevel=0.03)
    m.cyl(1.12, 0.14, (0, 0, 1.3), "charcoal", segments=32, bevel=0.03)
    m.sphere(0.95, (0, 0, 1.34), "glass", scale=(1, 1, 0.95), segments=24, rings=14)
    m.sphere(0.4, (0, 0, 1.75), "alien", scale=(1.15, 1, 1), segments=16, rings=10)
    m.cyl(0.24, 0.5, (0, 0, 1.4), "alien", segments=12, r2=0.15)
    for sx in (-1, 1):
        m.sphere(0.15, (sx * 0.17, 0.33, 1.78), "black", scale=(0.8, 0.5, 1.35), rot=(0, sx * 20, 0), segments=10, rings=7)
        m.sphere(0.13, (sx * 0.5, 0.42, 1.5), "alien", segments=8, rings=6)
        m.tube((sx * 0.2, 0, 1.4), (sx * 0.5, 0.42, 1.5), 0.05, "alien", 6)
    m = part("Ufo", "Ring", (0, 0, 0.8))
    for k in range(12):
        a = k / 12 * math.tau
        m.sphere(0.17, (math.cos(a) * 2.36, math.sin(a) * 2.36, 0.84), ("neongreen", "neonblue", "neonorange")[k % 3], segments=10, rings=7)
    for k in range(3):
        a = k / 3 * math.tau
        m.tube((math.cos(a) * 1.2, math.sin(a) * 1.2, 0.35), (math.cos(a) * 1.6, math.sin(a) * 1.6, -0.15), 0.08, "chrome", 8)
        m.sphere(0.16, (math.cos(a) * 1.62, math.sin(a) * 1.62, -0.2), "chrome", segments=10, rings=7)


def meteor():
    m = part("Meteor", "Rock", (0, 0, 0))
    m.rock(1.0, colour="charcoal", seed=4, lumpiness=0.16, subdivisions=2)
    m.rock(0.985, colour="neonorange", seed=9, lumpiness=0.17, subdivisions=2)


lib.reset()
goose(), dragon(), ufo(), meteor()
objs, spec = [], {}
for kind, meshes in ORDER.items():
    s = SCALE[kind]
    made = [m.done(sharp=40) for m in meshes]
    for o in made:
        o.data.transform(Matrix.Scale(s, 4))
    spec[kind] = made
    objs += made
rows = []
for kind, made in spec.items():
    s = SCALE[kind]
    rows.append(f"\t{kind} = {{")
    for o in made:
        lo, hi = lib.bounds([o])
        c = [(lo[i] + hi[i]) / 2 for i in range(3)]
        j = [v * s for v in JOINTS[o.name]]
        d = [hi[i] - lo[i] for i in range(3)]
        v = lambda p: f"Vector3.new({p[0]:.2f}, {p[2]:.2f}, {-p[1]:.2f})"  # noqa: E731
        size = f"Vector3.new({d[0]:.2f}, {d[2]:.2f}, {d[1]:.2f})"
        rows.append(f"\t\t{o.name.split('_')[1]} = {{ centre = {v(c)}, joint = {v(j)}, size = {size} }},")
    rows.append("\t},")
with open(os.path.join(lib.ROOT, "..", "src", "shared", "MonsterSpecs.luau"), "w", newline="\n") as f:
    f.write("-- Generated by art/assets/monsters.py. Do not edit by hand.\n-- Studs from the monster's feet (its belly, for the UFO): each part's middle, the point it turns about, and its size.\nreturn {\n" + "\n".join(rows) + "\n}\n")
print({o.name: lib.tris([o]) for o in objs})
lib.export("monsters", objs)
os.replace(os.path.join(lib.EXPORT, "monsters.fbx"), os.path.join(lib.EXPORT, "import", "monsters.fbx"))
if "--preview" in sys.argv:
    sys.path.insert(0, os.path.join(lib.ROOT, "style"))
    for kind, made in spec.items():
        for o in objs:
            o.hide_render = o not in made
        print(lib.preview("monster_" + kind.lower(), made))
