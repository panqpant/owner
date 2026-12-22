"""Building art for the 6,000-stud world, district by district, in the old city kit's look (art/assets/world.py:
office towers and apartment blocks), each built to its exact plan footprint and height.

Run (Blender 5.3):  blender -b -P art/map/world_buildings.py -- downtown [--preview]
Writes art/export/world_<sheet>.fbx (+ .json) and src/map/World/<Sheet>Meshes.luau for WorldBuilder.
--preview renders art/previews/world_<sheet>.png instead of exporting.

- 7 floors and up: glass tower, coloured lobby, floor bands every floor and mullions, canopy over the door,
  parapet and roof plant (a spire on the tallest).
- Under 7: a coloured block with framed windows every floor, a shopfront and awning on the door side, parapet,
  water tanks and vents on the roof.
Colours are palette swatches picked per building (every face on the atlas), so a whole chunk merges into one mesh;
chunks roll over to a new mesh before Roblox's 20k triangle limit.
"""

import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.dirname(HERE))

import lib  # noqa: E402
from world_roads import CHUNK, WORLD, load_plan, to_blender  # noqa: E402

WALLS = ["coral", "skyblue", "yellow", "pink", "teal", "orange", "cream", "brick", "tan", "white", "lightgrey"]
FRAMES = ["navy", "charcoal", "white", "teal", "skyblue", "coral", "lightgrey", "black"]
AWNINGS = ["coral", "skyblue", "yellow", "teal", "navy", "pink", "white"]
ROOF_RUN = {121, 120, 59, 62, 61, 7}  # world_landmarks.ROOF_RUN's buildings
LIMIT = 11000  # one big building adds up to ~8k


class Builder:
    """Boxes in a building's local frame (u along the front, v inwards from it, up), placed in world space."""

    def __init__(self, mesh, origin, u, v, y0):
        self.m, self.o, self.u, self.v, self.y0 = mesh, origin, u, v, y0

    def box(self, size, at, colour, bevel=0.0):
        """size (along u, along v, up); at = local centre (u, v, height above y0)."""
        x = self.o[0] + self.u[0] * at[0] + self.v[0] * at[1]
        z = self.o[1] + self.u[1] * at[0] + self.v[1] * at[1]
        self.m.box(size, to_blender((x, self.y0 + at[2], z)), colour, rot=(0, 0, self.yaw_b), bevel=bevel)

    @property
    def yaw_b(self):
        # local u in Blender plan coords is (u.x, -u.z): the rotation that takes +X to it
        return math.degrees(math.atan2(-self.u[1], self.u[0]))

    def cyl(self, r, h, at, colour, r2=None, segments=10):
        """Upright cylinder (a cone with r2) centred at local at."""
        x = self.o[0] + self.u[0] * at[0] + self.v[0] * at[1]
        z = self.o[1] + self.u[1] * at[0] + self.v[1] * at[1]
        self.m.cyl(r, h, to_blender((x, self.y0 + at[2], z)), colour, segments=segments, bevel=0, r2=r2)

    def wedge(self, size, at, colour, down="+v"):
        """A ramp: size (across, along the slope, height), centred at local at; its top is high on one side and
        falls to the base toward `down` ("+v" = toward the back, "-v" = toward the front, "+u", "-u").
        Two wedges back to back make a gable roof."""
        sign = -1.0 if down[0] == "-" else 1.0
        t = self.v if down[1] == "v" else self.u
        tx, tz = t[0] * sign, t[1] * sign
        x = self.o[0] + self.u[0] * at[0] + self.v[0] * at[1]
        z = self.o[1] + self.u[1] * at[0] + self.v[1] * at[1]
        # lib's wedge falls toward its local +Y; turn local +Y onto the plan direction (tx, tz)
        yaw = math.degrees(math.atan2(-tx, -tz))
        self.m.wedge(size, to_blender((x, self.y0 + at[2], z)), colour, rot=(0, 0, yaw), bevel=0)


def frame_of(b):
    """Front edge = the footprint edge nearest the door. Returns origin (front-left corner), u, v, width, depth."""
    c = [(b["c"][i], b["c"][i + 1]) for i in range(0, 8, 2)]
    door = (b["door"][0], b["door"][2]) if "door" in b else None
    best = None
    for k in range(4):
        a, e = c[k], c[(k + 1) % 4]
        mid = ((a[0] + e[0]) / 2, (a[1] + e[1]) / 2)
        score = math.dist(mid, door) if door else -math.dist(a, e)  # no door: the longest side faces out
        if best is None or score < best[0]:
            best = (score, k)
    k = best[1]
    a, e, f = c[k], c[(k + 1) % 4], c[(k + 3) % 4]
    w = math.dist(a, e)
    d = math.dist(a, f)
    u = ((e[0] - a[0]) / w, (e[1] - a[1]) / w)
    v = ((f[0] - a[0]) / d, (f[1] - a[1]) / d)
    return a, u, v, w, d


GLASS = ["tintdark", "tintdark", "tint", "tint", "chrome", "steel", "navy", "teal", "screen"]  # gold: rare, below
TOWER_FRAMES = ["white", "white", "lightgrey", "charcoal", "concrete", "steel", "stone"]
GLOWS = ["neonblue", "neonorange", "neongreen", "taillight", "gold"]


def shaft(B, x0, v0, w, d, z0, z1, frame, glass, style):
    """A tower body on [x0, x0 + w] x [v0, v0 + d] from z0 to z1 in one of three facade styles."""
    B.box((w - 1.4, d - 1.4, z1 - z0), (x0 + w / 2, v0 + d / 2, (z0 + z1) / 2), glass)
    if style == "ribbon":  # solid spandrel band every floor, glass ribbons between
        k = z0 + 3.5
        while k <= z1 - 3:
            B.box((w + 0.3, d + 0.3, 3.4), (x0 + w / 2, v0 + d / 2, k), frame)
            k += 10
        for cu, cv in ((0.6, 0.6), (w - 0.6, 0.6), (0.6, d - 0.6), (w - 0.6, d - 0.6)):
            B.box((1.6, 1.6, z1 - z0), (x0 + cu, v0 + cv, (z0 + z1) / 2), frame)
        return
    pitch = 9 if style == "curtain" else 5.5
    fin = 0.6 if style == "curtain" else 1.4
    depth = 0.4 if style == "curtain" else 1.2
    k = z0
    while k <= z1 - 2:
        B.box((w + 0.2, d + 0.2, 0.9 if style == "curtain" else 0.6), (x0 + w / 2, v0 + d / 2, k), frame)
        k += 10
    for length, along_u in ((w, True), (d, False)):
        n = max(2, round(length / pitch))
        for i in range(n + 1):
            t = 0.4 + (length - 0.8) * i / n
            for s in (0.3 - depth / 2, (d if along_u else w) - 0.3 + depth / 2):
                at = (x0 + t, v0 + s) if along_u else (x0 + s, v0 + t)
                size = (fin, depth, z1 - z0) if along_u else (depth, fin, z1 - z0)
                B.box(size, (at[0], at[1], (z0 + z1) / 2), frame)


def crown(B, rx, rw, rd, top, frame, glass, rng, tallest):
    """Roof of a tower: helipad, stepped glass top or plant deck, a lit band on some."""
    B.box((rw + 0.6, rd + 0.6, 1.4), (rx + rw / 2, rx + rd / 2, top + 0.7), frame)  # parapet
    pick = rng.random()
    if min(rw, rd) > 26 and pick < 0.3:  # helipad (helicopter drops land here)
        B.box((rw * 0.7, rd * 0.7, 1.2), (rx + rw / 2, rx + rd / 2, top + 1.4), "charcoal")
        B.cyl(min(rw, rd) * 0.3, 0.2, (rx + rw / 2, rx + rd / 2, top + 2.05), "yellow")
        B.cyl(min(rw, rd) * 0.3 - 1, 0.25, (rx + rw / 2, rx + rd / 2, top + 2.1), "charcoal")
        h = min(rw, rd) * 0.22
        B.box((1.2, 0.2 + h, 0.3), (rx + rw / 2 - h * 0.35, rx + rd / 2, top + 2.3), "white")
        B.box((1.2, 0.2 + h, 0.3), (rx + rw / 2 + h * 0.35, rx + rd / 2, top + 2.3), "white")
        B.box((h * 0.7, 1.2, 0.3), (rx + rw / 2, rx + rd / 2, top + 2.3), "white")
    elif pick < 0.5:  # stepped glass crown
        sw, sd, z = rw, rd, top
        for _ in range(rng.choice((2, 3))):
            sw, sd = sw * 0.72, sd * 0.72
            hh = rng.uniform(6, 12)
            B.box((sw, sd, hh), (rx + rw / 2, rx + rd / 2, z + hh / 2), glass)
            B.box((sw + 0.6, sd + 0.6, 1.0), (rx + rw / 2, rx + rd / 2, z + hh), frame)
            z += hh
        if tallest:
            B.cyl(0.6, 34, (rx + rw / 2, rx + rd / 2, z + 17), "steel")
            B.cyl(1.2, 2, (rx + rw / 2, rx + rd / 2, z + 35), "taillight")
    else:  # plant deck
        B.box((rw * 0.35, rd * 0.3, 5), (rx + rw * 0.33, rx + rd * 0.62, top + 3.2), "grey")
        B.box((rw * 0.2, rd * 0.2, 3), (rx + rw * 0.72, rx + rd * 0.3, top + 2.2), "lightgrey")
        for i in range(3):
            B.cyl(1.3, 2.5, (rx + rw * (0.25 + i * 0.22), rx + rd * 0.25, top + 2.4), "steel")
        if tallest:
            B.cyl(0.6, 30, (rx + rw / 2, rx + rd / 2, top + 16), "steel")
            B.cyl(1.2, 2, (rx + rw / 2, rx + rd / 2, top + 31), "taillight")
    if rng.random() < 0.35:  # a lit band under the roof line
        B.box((rw + 0.5, rd + 0.5, 1.0), (rx + rw / 2, rx + rd / 2, top - 3), rng.choice(GLOWS))


def shopfront(B, x0, x1, ground, rng, sign=True):
    """Street-level shop on the front face between x0 and x1: glass, door, awning, sign board."""
    w = x1 - x0
    mid = (x0 + x1) / 2
    B.box((w - 1, 0.5, 6.4), (mid, -0.1, ground + 3.6), "tint")
    B.box((3.4, 0.6, 5.8), (mid, -0.15, ground + 2.9), "glass")
    B.box((w - 0.6, 0.6, 1.2), (mid, -0.2, ground + 0.6), "charcoal")  # stall riser
    B.box((w - 0.4, 3.6, 0.4), (mid, -1.8, ground + 7.4), rng.choice(AWNINGS))
    if sign:
        B.box((w * 0.7, 0.5, 2.0), (mid, -0.25, ground + 9.0), rng.choice(["cream", "white", "black", "navy", "red"]))


def tower(B, w, d, top, ground, rng, tallest):
    frame = rng.choice(TOWER_FRAMES)
    glass = "gold" if rng.random() < 0.05 else rng.choice(GLASS)
    style = rng.choice(["curtain", "curtain", "ribbon", "piers"])
    podium = ground + (16 if min(w, d) > 30 else 9)
    # podium: shops all along the front, a stone or concrete base around the rest
    base = rng.choice(["stone", "concrete", "charcoal", "lightgrey"])
    B.box((w, d, podium), (w / 2, d / 2, podium / 2), base)
    bays = max(1, int(w // 16))
    for i in range(bays):
        shopfront(B, i * w / bays + 0.5, (i + 1) * w / bays - 0.5, ground, rng)
    if podium > ground + 12:
        B.box((w - 2, 0.4, 4), (w / 2, -0.05, ground + 12.5), "tintdark")  # first-floor glazing
    B.box((w + 0.8, d + 0.8, 1.2), (w / 2, d / 2, podium), "concrete")
    inset = 1.5 if min(w, d) > 20 else 0.0
    x0, w1, d1 = inset, w - 2 * inset, d - 2 * inset
    if top > 160 and min(w1, d1) > 24:  # setback: the upper third steps in
        mid = podium + (top - podium) * rng.uniform(0.55, 0.7)
        mid = podium + round((mid - podium) / 10) * 10
        step = min(w1, d1) * rng.uniform(0.12, 0.2)
        shaft(B, x0, x0, w1, d1, podium, mid, frame, glass, style)
        B.box((w1 + 0.6, d1 + 0.6, 1.4), (x0 + w1 / 2, x0 + d1 / 2, mid + 0.7), "concrete")
        shaft(B, x0 + step, x0 + step, w1 - 2 * step, d1 - 2 * step, mid, top, frame, glass, style)
        crown(B, x0 + step, w1 - 2 * step, d1 - 2 * step, top, frame, glass, rng, tallest)
    else:
        shaft(B, x0, x0, w1, d1, podium, top, frame, glass, style)
        crown(B, x0, w1, d1, top, frame, glass, rng, tallest)


def block(B, w, d, top, ground, rng, door):
    wall = rng.choice(WALLS)
    trim = "white" if wall not in ("white", "cream", "lightgrey") else "charcoal"
    B.box((w, d, top), (w / 2, d / 2, top / 2), wall)
    plinth = rng.choice(["stone", "charcoal", "brick", "concrete"])
    B.box((w + 0.4, d + 0.4, ground + 1.2), (w / 2, d / 2, (ground + 1.2) / 2), plinth)
    # cornice: a deep moulding and a thin band under it
    B.box((w + 1.6, d + 1.6, 1.4), (w / 2, d / 2, top + 0.2), trim)
    B.box((w + 0.8, d + 0.8, 0.6), (w / 2, d / 2, top - 1.6), trim)
    floors = max(1, int((top - ground) // 10))
    B.box((w + 0.5, d + 0.5, 0.5), (w / 2, d / 2, ground + 10), trim)  # string course over the shop floor
    balconies = rng.random() < 0.4
    tall_windows = rng.random() < 0.5
    wh = 6.0 if tall_windows else 4.4
    for face, length, depth_at in ((0, w, -0.05), (1, w, d + 0.05), (2, d, -0.05), (3, d, w + 0.05)):
        n = max(1, int((length - 4) // 7))
        step = (length - 4) / n
        for f in range(1 if door else 0, floors):
            zc = ground + f * 10 + 5
            if zc + wh / 2 + 1 > top:
                break
            for i in range(n):
                t = 2 + step * (i + 0.5)
                out = -1 if face in (0, 2) else 1
                if face < 2:
                    B.box((3.0, 0.4, wh), (t, depth_at, zc), trim)
                    B.box((2.4, 0.5, wh - 0.6), (t, depth_at, zc), "tintdark")
                    if balconies and face == 0 and f > 0:
                        B.box((3.6, 2.0, 0.4), (t, depth_at + out * 1.0, zc - wh / 2 - 0.2), "concrete")
                        B.box((3.6, 0.2, 1.6), (t, depth_at + out * 2.0, zc - wh / 2 + 0.8), "charcoal")
                    elif (i + f) % 4 == 1:
                        B.box((1.6, 1.0, 1.0), (t + 1.2, depth_at + out * 0.5, zc - wh / 2 - 0.4), "lightgrey")  # AC unit
                else:
                    B.box((0.4, 3.0, wh), (depth_at, t, zc), trim)
                    B.box((0.5, 2.4, wh - 0.6), (depth_at, t, zc), "tintdark")
    if door:
        bays = max(1, int(w // 14))
        for i in range(bays):
            shopfront(B, i * w / bays + 0.4, (i + 1) * w / bays - 0.4, ground, rng)
    roof = top + 0.9
    if rng.random() < 0.5:
        B.cyl(2.2, 6, (w * 0.7, d * 0.6, roof + 3), "wood")  # water tank
        for sx in (-1.4, 1.4):
            B.box((0.4, 0.4, 3), (w * 0.7 + sx, d * 0.6, roof + 0.2), "charcoal")
    B.box((3, 3, 2), (w * 0.3, d * 0.4, roof + 1), "lightgrey")  # vent
    if min(w, d) > 14:
        B.box((5, 5, 4), (w * 0.25, d * 0.75, roof + 2), wall)  # stair hut
        B.box((5.6, 5.6, 0.5), (w * 0.25, d * 0.75, roof + 4.2), trim)


def _styles():
    """District styles (art/map/styles/): sheet -> building(B, b, w, d, top, ground, rng, door). A sheet without one
    gets the Downtown look below (towers and coloured blocks)."""
    import importlib

    out = {}
    for module, sheets in (
        ("downtown", ["downtown"]),
        ("old_town", ["old_town"]),
        ("houses", ["suburbs", "millbrook", "gullhaven", "beach"]),
        ("industry", ["port_city", "industrial"]),
        ("business_park", ["business_park"]),
        ("alpine", ["pinecrest", "snowpeak"]),
        ("western", ["dust_creek"]),
    ):
        try:
            mod = importlib.import_module(f"styles.{module}")
        except ModuleNotFoundError as e:
            if e.name != f"styles.{module}":
                raise
            continue
        for s in sheets:
            out[s] = mod.building
    return out


STYLES = _styles()


class Chunks:
    """One mesh per 500-stud chunk, rolling over to a new one past LIMIT triangles."""

    def __init__(self, sheet):
        self.sheet, self.current, self.tris, self.done = sheet, {}, {}, []

    def mesh(self, x, z):
        key = (int(x // CHUNK), int(z // CHUNK))
        if key not in self.current or self.tris[key] > LIMIT:
            idx = sum(1 for m in self.done if m.name.startswith(f"World_{self.sheet}_{key[0]}_{key[1]}_"))
            self.current[key] = lib.Mesh(f"World_{self.sheet}_{key[0]}_{key[1]}_{idx}")
            self.tris[key] = 0
            self.done.append(self.current[key])
        return key, self.current[key]

    def add(self, key, tris):
        self.tris[key] += tris


def build(plan, sheet):
    rng = random.Random(sheet)
    ch = Chunks(sheet)
    n = 0
    for i, b in enumerate(plan["buildings"]):
        if b["s"] != sheet:
            continue
        b["_run"] = i in ROOF_RUN  # the rooftop run crosses it: a flat, open roof
        o, u, v, w, d = frame_of(b)
        cx = sum(b["c"][0::2]) / 4
        cz = sum(b["c"][1::2]) / 4
        key, m = ch.mesh(cx, cz)
        before = len(m.bm.faces)
        y0 = b["y"]
        top = b["h"]
        ground = (b["door"][1] - y0) if "door" in b else 1.0
        B = Builder(m, o, u, v, y0)
        style = STYLES.get(sheet)
        if style:
            style(B, b, w, d, top, ground, rng, "door" in b)
        elif b["f"] >= 7 and not (b["f"] <= 14 and rng.random() < 0.4):  # some mid-height ones in brick and colour
            tower(B, w, d, top, ground, rng, top > 320)
        else:
            block(B, w, d, top, ground, rng, "door" in b)
        ch.add(key, (len(m.bm.faces) - before) * 2)
        n += 1
    return ch, n


SHEETS = ["downtown", "port_city", "pinecrest", "old_town", "suburbs", "business_park", "industrial", "millbrook",
          "gullhaven", "dust_creek", "beach", "snowpeak"]  # street_plan.all_sheets(), as WorldBuilder's DISTRICTS


def write_centres(sheet, parts):
    name = sheet.title().replace("_", "")
    with open(os.path.join(WORLD, f"{name}Meshes.luau"), "w", encoding="utf-8") as f:
        f.write("-- Generated by art/map/world_buildings.py. Do not edit by hand.\n")
        f.write("-- Each building mesh's centre in world-local studs (Roblox frame), for WorldBuilder.\nreturn {\n")
        for part, p in sorted(parts.items()):
            x, y, z = p["centre"]
            f.write(f"\t{part} = Vector3.new({x}, {y}, {z}),\n")
        f.write("}\n")


def main():
    """`-- <sheet>` exports world_<sheet>.fbx; `-- all` exports every district except Downtown into one
    world_districts.fbx (one Studio import; sort its meshes into ServerStorage.World<Title> by the World_<sheet>_
    name prefix)."""
    args = sys.argv[sys.argv.index("--") + 1 :] if "--" in sys.argv else []
    sheet = next((a for a in args if not a.startswith("--")), "downtown")
    plan = load_plan()
    lib.reset()
    sheets = [s for s in SHEETS if s != "downtown"] if sheet == "all" else [sheet]
    objs, per = [], {}
    for s in sheets:
        ch, n = build(plan, s)
        mine = [m.done(sharp=40) for m in ch.done]
        big = [(o.name, lib.tris([o])) for o in mine if lib.tris([o]) > 19000]
        assert not big, big
        print(f"{s}: {n} buildings, {len(mine)} meshes, {lib.tris(mine)} triangles")
        kinds = getattr(sys.modules.get(getattr(STYLES.get(s), "__module__", "")), "KINDS", {})
        if any(k[0] == s for k in kinds):
            print("   kinds:", {k[1]: v for k, v in kinds.items() if k[0] == s})
        objs += mine
        per[s] = {o.name for o in mine}
    if "--preview" in args:
        preview(sheet, objs)
        return
    info = lib.export("world_districts" if sheet == "all" else f"world_{sheet}", objs)
    for s in sheets:
        write_centres(s, {k: v for k, v in info["parts"].items() if k in per[s]})


def preview(sheet, objs):
    import bpy
    from mathutils import Vector

    lo, hi = lib.bounds(objs)
    c = Vector([(lo[i] + hi[i]) / 2 for i in range(3)])
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"
    scene.render.resolution_x, scene.render.resolution_y = 1600, 900
    world = bpy.data.worlds.new("w")
    world.color = (0.75, 0.85, 1.0)
    scene.world = world
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 4
    sun.rotation_euler = (math.radians(50), 0, math.radians(30))
    scene.collection.objects.link(sun)
    k = min(1, max(hi[0] - lo[0], hi[1] - lo[1]) / 500)  # closer for a single small piece
    for name, loc in (("a", c + Vector((-500, -650, 420)) * k), ("b", c + Vector((-60, -260, 60)))):
        cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
        cam.location = loc
        cam.rotation_euler = (c - loc).to_track_quat("-Z", "Y").to_euler()
        cam.data.lens = 35
        cam.data.clip_end = 5000
        scene.collection.objects.link(cam)
        scene.camera = cam
        scene.render.filepath = os.path.join(os.path.dirname(HERE), "previews", f"world_{sheet}_{name}.png")
        bpy.ops.render.render(write_still=True)


if __name__ == "__main__":
    main()
