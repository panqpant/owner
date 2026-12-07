"""Renders the style-bible hero shots into previews/style/.
Run: blender -b -P <run_build.py> -- style/render.py [shot ...]   (shots: moped_front moped_rear heli district)
"""

import math
import os
import sys

import bpy
from mathutils import Euler, Vector

import lib
from assets import vehicles
from lib import Mesh
from style import heroes

OUT = os.path.join(lib.PREVIEWS, "style")


def stage():
    """Daylight street: concrete, a road with lane dashes, a soft blue sky and a warm low sun."""
    scene = bpy.context.scene
    scene.render.engine = "BLENDER_EEVEE"  # cheap and quick (the owner's call): seconds a shot on the GTX 1060
    scene.eevee.taa_render_samples = 64
    scene.view_settings.view_transform = "AgX"
    scene.view_settings.look = "AgX - Medium High Contrast"
    world = bpy.data.worlds.new("sky")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.55, 0.72, 1.0, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.8
    scene.world = world
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 4.0
    sun.data.color = (1.0, 0.94, 0.84)
    sun.data.angle = math.radians(4)
    sun.rotation_euler = Euler((math.radians(52), 0, math.radians(215)))
    scene.collection.objects.link(sun)
    g = Mesh("ground")
    g.box((400, 400, 0.2), (0, 0, -1.9), "concrete", bevel=0)
    g.box((22, 400, 0.04), (0, 0, -1.8), "asphalt", bevel=0)
    for y in range(-200, 200, 10):
        g.box((0.35, 4.5, 0.02), (0, y, -1.77), "white", bevel=0)
    for sx in (-1, 1):
        g.box((0.8, 400, 0.3), (sx * 11.4, 0, -1.75), "lightgrey", bevel=0.05)
    g.done()


def move(objs, offset, yaw=0):
    for o in objs:
        o.location = Euler((0, 0, math.radians(yaw))).to_matrix() @ o.location + Vector(offset)
        o.rotation_euler.z += math.radians(yaw)


def shot(name, target, dist, yaw, pitch, lens=50, w=1100, h=700):
    """Camera `dist` from target; yaw 0 = straight in front (+Y), 90 = from the right (+X)."""
    scene = bpy.context.scene
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.lens = lens
    cam.data.clip_end = 2000
    y, p = math.radians(yaw), math.radians(pitch)
    t = Vector(target)
    cam.location = t + Vector((math.sin(y) * math.cos(p), math.cos(y) * math.cos(p), math.sin(p))) * dist
    cam.rotation_euler = (t - cam.location).to_track_quat("-Z", "Y").to_euler()
    scene.collection.objects.link(cam)
    scene.camera = cam
    scene.render.resolution_x, scene.render.resolution_y = w, h
    os.makedirs(OUT, exist_ok=True)
    scene.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)
    bpy.data.objects.remove(cam)
    print("rendered", scene.render.filepath)


def main(only):
    def want(n):
        return not only or n in only

    if want("moped_front") or want("moped_rear"):
        lib.reset(); stage(); heroes.moped()
        if want("moped_front"):
            shot("moped_front", (0, -0.3, -0.1), 13.5, 38, 14)
        if want("moped_rear"):
            shot("moped_rear", (0, -0.6, -0.1), 13.5, 215, 18)
    if want("heli"):
        lib.reset(); stage()
        move(heroes.helicopter(), (0, 0, 15.5))
        shot("heli", (0, -2.5, 10.5), 40, 40, 16, lens=40)
        shot("heli_side", (0, -3.5, 15.5), 34, 90, 6, lens=50)
    if want("district"):
        # an Old Town street from the game's own kit (world pieces sit at z = 0; vehicles' ground is z = -1.8)
        from assets import landmarks, world

        lib.reset(); stage()

        paints = iter(["coral", "skyblue", "yellow", "lime", "pink", "teal", "orange", "cream", "purple", "coral"] * 3)

        def put(builder, x, y, yaw=90):
            objs, _ = builder()
            for o in objs:  # the game recolours every Paint part per building; white renders would misrepresent it
                if o.name.startswith("Paint"):
                    uv, u = o.data.uv_layers[0], lib.uv_of(next(paints))
                    for loop in uv.data:
                        loop.uv = u
            move(objs, (0, 0, -1.8))
            move(objs, (x, y, 0), yaw=yaw)

        W = world.ASSETS
        y = -70
        for name in ["OldTown_Townhouse", "OldTown_TownhouseLow", "OldTown_Shop", "OldTown_Townhouse",
                     "OldTown_TownhouseLow", "OldTown_Townhouse", "OldTown_Shop", "OldTown_TownhouseLow",
                     "OldTown_Townhouse", "OldTown_TownhouseLow"]:
            width = 16.8 if name == "OldTown_Shop" else 12.8
            put(W[name], 23.5, y + width / 2)
            y += width
        for ly in range(-60, 80, 24):
            put(W["Street_Lamp"], 13, ly)
            put(W["Street_Lamp"], -13, ly + 12, yaw=-90)
        for ty in (-48, -12, 36):
            put(W["Street_Tree"], -18, ty, yaw=0)
        put(W["OldTown_MarketStall"], 15.5, 4)
        put(W["Street_Bench"], 14.5, 22)
        put(landmarks.ASSETS["OldTown_ClockTower"], 40, 95, yaw=0)
        move(heroes.moped(), (3.5, -6, 0))
        objs, _ = vehicles.van()
        move(objs, (-5, 14, 0))
        move(heroes.helicopter(), (4, 6, 26))
        shot("district", (8, 12, 8), 70, -55, 16, lens=32, w=1300, h=720)


if __name__ == "__main__":
    main(set(sys.argv[1:]))
