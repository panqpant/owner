"""Portraits of the couriers you can hire (src/shared/Company.luau): art/export/icons/crew_<id>.png, 512 px, transparent.
Our own people kit (assets/pedestrians.person), head and shoulders. Run: python art/marketing/build_crew.py [id ...]"""
import math
import os
import sys

import bpy
from mathutils import Vector

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.dirname(HERE)]
import lib  # noqa: E402
from assets.pedestrians import person  # noqa: E402
from build_icons import OUT, sheet, stage  # noqa: E402

# id: shirt, skin, hair, style, extras, face (see face())
CREW = {
    "dave": ("orange", "skin", "brown", "short", (), "grin,brows"),
    "wendy": ("purple", "tan", "black", "long", ("headphones",), "shades"),
    "nana": ("pink", "skin", "lightgrey", "long", (), "glasses,smile,lips"),
    "turbo": ("red", "brown", "black", "headband", (), "grin,angry"),
    "colin": ("white", "skin", "darkbrown", "short", ("tie",), "glasses,worry"),
    "mo": ("teal", "brown", "black", "short", ("backpack",), "smile,beard"),
    "bricks": ("neonorange", "tan", "brown", "hardhat", ("hivis",), "moustache,brows"),
    "gary": ("skyblue", "skin", "orange", "sunhat", ("camera",), "grin,glasses"),
    "olga": ("navy", "skin", "yellow", "long", (), "angry"),
    "pip": ("lime", "skin", "orange", "short", ("backpack", "headphones"), "grin,freckles"),
    "captain": ("white", "tan", "lightgrey", "flatcap", (), "beard,eyepatch"),
    "midnight": ("black", "brown", "purple", "short", ("headphones",), "shades,smile"),
    "beatrix": ("yellow", "brown", "darkbrown", "headband", (), "smile,lips"),
    "steve": ("green", "skin", "brown", "flatcap", ("tie",), "moustache"),
    "zoom": ("blue", "tan", "red", "short", ("headphones",), "grin,shades"),
    "mrs_p": ("purple", "skin", "white", "sunhat", (), "monocle,lips"),
    "tank": ("charcoal", "brown", "black", "hardhat", (), "angry,beard"),
    "lucky": ("gold", "tan", "orange", "long", (), "grin,freckles"),
    "kevin": ("grey", "skin", "darkbrown", "short", ("tie", "backpack"), "worry,sweat"),
    "sunny": ("yellow", "tan", "yellow", "sunhat", ("camera",), "smile,shades"),
    "ivy": ("green", "brown", "teal", "long", ("backpack",), "smile,freckles"),
    "rex": ("brown", "skin", "black", "flatcap", ("hivis",), "beard,angry"),
    "duchess": ("pink", "skin", "yellow", "long", ("tie",), "monocle,smile"),
    "baz": ("red", "skin", "orange", "headband", ("backpack",), "grin,brows,freckles"),
}


def face(bits, hair):
    """The bits that make them somebody, stuck on the front of the head (its face is at y 0.58)."""
    m = lib.Mesh("Face")
    for bit in bits.split(","):
        if bit == "grin":
            m.box((0.62, 0.08, 0.26), (0, 0.6, 4.36), "black", bevel=0.03)
            m.box((0.52, 0.06, 0.1), (0, 0.63, 4.43), "white", bevel=0.01)
        elif bit == "smile":
            for x, z in ((-0.24, 4.44), (0.24, 4.44)):
                m.box((0.13, 0.07, 0.13), (x, 0.59, z), "darkbrown", bevel=0.02)
        elif bit == "lips":
            m.box((0.34, 0.09, 0.13), (0, 0.6, 4.38), "red", bevel=0.03)
        elif bit in ("brows", "angry", "worry"):
            tilt = {"brows": 0, "angry": 20, "worry": -20}[bit]
            for sx in (-1, 1):
                m.box((0.32, 0.09, 0.09), (sx * 0.27, 0.6, 4.93), hair, rot=(0, sx * -tilt, 0), bevel=0.02)
        elif bit in ("glasses", "shades"):
            for sx in (-1, 1):
                if bit == "shades":
                    m.box((0.46, 0.1, 0.3), (sx * 0.27, 0.63, 4.72), "black", bevel=0.04)
                else:
                    m.torus(0.2, 0.045, (sx * 0.27, 0.66, 4.72), "charcoal", rot=(90, 0, 0)) if hasattr(m, "torus") else m.cyl(0.24, 0.04, (sx * 0.27, 0.6, 4.72), "white", rot=(90, 0, 0), segments=18, bevel=0)
                    m.sphere(0.1, (sx * 0.27, 0.62, 4.72), "black", segments=8, rings=6)
                m.box((0.05, 0.6, 0.06), (sx * 0.62, 0.32, 4.76), "charcoal", bevel=0)
            m.box((0.16, 0.05, 0.06), (0, 0.66, 4.75), "charcoal", bevel=0)
        elif bit == "monocle":
            m.cyl(0.26, 0.05, (0.27, 0.6, 4.72), "gold", rot=(90, 0, 0), segments=20, bevel=0)
            m.cyl(0.21, 0.07, (0.27, 0.6, 4.72), "white", rot=(90, 0, 0), segments=20, bevel=0)
            m.sphere(0.1, (0.27, 0.64, 4.72), "black", segments=8, rings=6)
        elif bit == "eyepatch":
            m.box((0.36, 0.08, 0.32), (-0.27, 0.61, 4.72), "black", bevel=0.05)
            m.box((1.24, 1.2, 0.07), (0, 0, 4.9), "black", bevel=0)
        elif bit == "moustache":
            for sx in (-1, 1):
                m.box((0.42, 0.14, 0.17), (sx * 0.2, 0.63, 4.47), hair, rot=(0, sx * 14, 0), bevel=0.05)
        elif bit == "beard":
            m.box((1.0, 0.3, 0.42), (0, 0.52, 4.12), hair, bevel=0.08)
            for sx in (-1, 1):
                m.box((0.2, 0.8, 0.62), (sx * 0.55, 0.22, 4.34), hair, bevel=0.05)
        elif bit == "freckles":
            for x, z in ((-0.42, 4.55), (-0.32, 4.49), (0.42, 4.55), (0.32, 4.49)):
                m.box((0.05, 0.05, 0.05), (x, 0.57, z), "brown", bevel=0)
        elif bit == "sweat":
            m.sphere(0.09, (0.5, 0.58, 4.98), "skyblue", segments=8, rings=6)
    return m.done()


def portrait(spec):
    shirt, skin, hair, style, extras, bits = spec
    objs, _ = person(shirt, "navy", "black", skin, hair, style, extras, 1.0)
    for o in objs[4:]:  # head and shoulders: no legs
        bpy.data.objects.remove(o)
    face(bits, hair)
    stage()
    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = 2.55
    centre = Vector((0, 0, 4.55))
    cam.location = centre + Vector((0.42, 1.3, 0.16)).normalized() * 12
    cam.rotation_euler = (centre - cam.location).to_track_quat("-Z", "Y").to_euler()
    bpy.context.scene.collection.objects.link(cam)
    bpy.context.scene.camera = cam


if __name__ == "__main__":
    lib.write_palette()
    done = []
    for name, spec in CREW.items():
        if sys.argv[1:] and name not in sys.argv[1:]:
            continue
        lib.reset()
        portrait(spec)
        bpy.context.scene.render.filepath = os.path.join(OUT, f"crew_{name}.png")
        bpy.ops.render.render(write_still=True)
        done.append(f"crew_{name}")
        print("icon", name)
    sheet(done, "_crew")
