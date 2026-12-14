"""Builds the world's road meshes and looks straight down at every lane: is the asphalt on top, at the road's height?

blender -b -P tools/roadcheck/lanes.py [-- <folder>]   with a folder, also renders each square and turning circle there.
"""
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "art", "map"))
import world_roads as wr  # noqa: E402
from mathutils import Vector  # noqa: E402
from mathutils.bvhtree import BVHTree  # noqa: E402

plan = wr.load_plan()
wr.lib.reset()
ch, stats = wr.build(plan, wr.load_terrain(plan))
print(stats)
objs = [ch.meshes[k].done(sharp=40) for k in sorted(ch.meshes)]
print("over the triangle limit:", [(o.name, wr.lib.tris([o])) for o in objs if wr.lib.tris([o]) > wr.LIMIT])
verts, polys, layer = [], [], []
for o in objs:
    base = len(verts)
    verts += [o.matrix_world @ v.co for v in o.data.vertices]
    for p in o.data.polygons:
        polys.append([base + i for i in p.vertices])
        layer.append(o.name.split("_")[3][0])
tree = BVHTree.FromPolygons(verts, polys)
bad, total = {}, 0
for i, r in enumerate(plan["roads"]):
    road = wr.Road(i, r)
    for k in range(len(road.pts) - 1):
        for f in (-0.7, -0.35, 0, 0.35, 0.7):
            # between samples: a ray down a shared edge of two faces can slip through it
            (x, y, z), (x2, y2, z2) = road.off([k, k + 1], f * road.hw)
            x, y, z = x * 0.6 + x2 * 0.4, y * 0.6 + y2 * 0.4, z * 0.6 + z2 * 0.4
            total += 1
            hit, _, idx, _ = tree.ray_cast(Vector(wr.to_blender((x, y + 8, z))), Vector((0, 0, -1)), 30)
            why = "hole" if hit is None else "covered" if layer[idx] not in "ads" else f"{hit.z - y:+.1f}" if abs(hit.z - y) > 0.8 else None
            if why:
                bad.setdefault(road.name, []).append((why, round(x), round(y), round(z), round(hit.z - y, 1) if hit else None))
for name, b in sorted(bad.items(), key=lambda kv: -len(kv[1])):
    print(f"{len(b):3} {name}: {b[:4]}")
print(f"{sum(len(b) for b in bad.values())} of {total} lane points wrong")

if "--" in sys.argv:
    import bpy

    out = sys.argv[sys.argv.index("--") + 1]
    sc = bpy.context.scene
    sc.render.engine = "BLENDER_WORKBENCH"
    sc.display.shading.light, sc.display.shading.color_type = "STUDIO", "TEXTURE"
    sc.display.shading.show_cavity = True
    sc.render.resolution_x, sc.render.resolution_y = 560, 420
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.clip_end = 2000
    sc.collection.objects.link(cam)
    sc.camera = cam
    for n, s in enumerate(plan["squares"]):
        c = Vector(wr.to_blender((sum(s["p"][0::2]) / len(s["p"]) * 2, s["y"], sum(s["p"][1::2]) / len(s["p"]) * 2)))
        cam.location = c + Vector((40, -75, 75))
        cam.rotation_euler = (c - cam.location).to_track_quat("-Z", "Y").to_euler()
        sc.render.filepath = os.path.join(out, f"sq{n:02}.png")
        bpy.ops.render.render(write_still=True)
