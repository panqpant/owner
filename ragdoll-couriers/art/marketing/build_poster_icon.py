"""Batch 9: the game icon in the front-page "advert" style. One huge screaming courier with a painted
cartoon face, thick black outlines on everything, the TV and scooter flying, on a loud starburst. No
scenery: it has to read at the ~150 px the front page shows it at.

Run:  python marketing/build_poster_icon.py           (the icon)
      python marketing/build_poster_icon.py b c       (alternatives for Roblox's icon A/B test)
Writes export/marketing/icon.png (or icon_b.png, icon_c.png) and previews/_icon_check*.png (at front-page sizes).
"""

import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.dirname(HERE)
sys.path.insert(0, ART)
sys.path.insert(0, HERE)

import lib  # noqa: E402  (imports bpy)
import bpy  # noqa: E402
from mathutils import Matrix, Vector  # noqa: E402

import build_thumbnails as bt  # noqa: E402  (vehicle / parcel staging helpers)
import courier as courier_mod  # noqa: E402
from assets import deliverables  # noqa: E402

OUT = os.path.join(lib.EXPORT, "marketing")
SIZE = int(os.environ.get("ICON_SIZE", 1024))  # ICON_SIZE=400 for a quick look
INK = (24, 22, 30, 255)


# ---------------------------------------------------------------- the painted face
def face_texture(path):
    """A screaming cartoon face, drawn big and simple: wide eyes, tiny pupils, brows up, mouth wide open."""
    from PIL import Image, ImageDraw

    n = 1024
    img = Image.new("RGBA", (n, n), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    w = 22  # outline width
    for cx, tilt in ((300, 1), (724, -1)):
        d.ellipse((cx - 140, 320, cx + 140, 640), fill=(255, 255, 255, 255), outline=INK, width=w)  # eye
        d.ellipse((cx - 42 + tilt * 12, 400, cx + 42 + tilt * 12, 490), fill=INK)  # pupil, shrunk with fright
        d.ellipse((cx - 16 + tilt * 12 + 18, 415, cx + 4 + tilt * 12 + 18, 437), fill=(255, 255, 255, 255))  # catchlight
        # brow: a thick tilted bar, high and raised toward the middle (panic)
        x0, x1 = cx - 150, cx + 150
        y_out, y_in = 300, 240  # just under the Pal Hair fringe
        pts = [(x0, y_out if tilt > 0 else y_in), (x1, y_in if tilt > 0 else y_out)]
        d.line(pts, fill=INK, width=50, joint="curve")
        for p in pts:
            d.ellipse((p[0] - 25, p[1] - 25, p[0] + 25, p[1] + 25), fill=INK)
    # mouth: a wide open D, teeth along the top, tongue at the bottom
    mouth = (392, 690, 632, 1012)  # a tall "O": a scream, not a grin
    d.ellipse(mouth, fill=(120, 20, 30, 255))
    d.chord(mouth, 205, 335, fill=(255, 255, 255, 255))  # top teeth
    d.ellipse((440, 905, 584, 1004), fill=(240, 95, 110, 255))  # tongue
    d.ellipse(mouth, outline=INK, width=w)
    # sweat drops flying off
    for x, y, s in ((60, 120, 1.0), (930, 330, 0.8)):
        d.polygon([(x, y - 70 * s), (x + 38 * s, y), (x - 38 * s, y)], fill=(130, 210, 255, 255))
        d.ellipse((x - 40 * s, y - 30 * s, x + 40 * s, y + 50 * s), fill=(130, 210, 255, 255), outline=INK, width=8)
    img.save(path)
    return path


def face_decal(head, path):
    """The face image on a quad just proud of the head's front (+Y), oriented so it reads from the front."""
    me = bpy.data.meshes.new("Face")
    y, w, z0, z1 = 0.615, 0.64, 0.0, 1.22  # as big as the head front allows
    me.from_pydata([(w, y, z0), (-w, y, z0), (-w, y, z1), (w, y, z1)], [], [(0, 1, 2, 3)])
    uv = me.uv_layers.new()
    for li, c in enumerate(((0, 0), (1, 0), (1, 1), (0, 1))):
        uv.data[li].uv = c
    m = bpy.data.materials.new("FaceMat")
    m.use_nodes = True
    nt = m.node_tree
    tex = nt.nodes.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(path)
    b = nt.nodes["Principled BSDF"]
    nt.links.new(tex.outputs["Color"], b.inputs["Base Color"])
    nt.links.new(tex.outputs["Alpha"], b.inputs["Alpha"])
    b.inputs["Roughness"].default_value = 0.6
    me.materials.append(m)
    o = bpy.data.objects.new("Face", me)
    bpy.context.scene.collection.objects.link(o)
    o.parent = head
    return o


# ---------------------------------------------------------------- ink outlines
def outline_material():
    m = bpy.data.materials.new("Ink")
    m.use_nodes = True
    nt = m.node_tree
    nt.nodes.clear()
    geo, em, tr, mix, out = (nt.nodes.new(t) for t in ("ShaderNodeNewGeometry", "ShaderNodeEmission", "ShaderNodeBsdfTransparent", "ShaderNodeMixShader", "ShaderNodeOutputMaterial"))
    em.inputs["Color"].default_value = (0.01, 0.008, 0.015, 1)
    # see-through where the hull faces away (its near side: flipped normals point inward) and to every
    # non-camera ray, or the shell would shadow the model inside it black
    lp, inv, mx = nt.nodes.new("ShaderNodeLightPath"), nt.nodes.new("ShaderNodeMath"), nt.nodes.new("ShaderNodeMath")
    inv.operation, mx.operation = "SUBTRACT", "MAXIMUM"
    inv.inputs[0].default_value = 1.0
    nt.links.new(lp.outputs["Is Camera Ray"], inv.inputs[1])
    nt.links.new(geo.outputs["Backfacing"], mx.inputs[0])
    nt.links.new(inv.outputs[0], mx.inputs[1])
    nt.links.new(mx.outputs[0], mix.inputs["Fac"])
    nt.links.new(em.outputs[0], mix.inputs[1])
    nt.links.new(tr.outputs[0], mix.inputs[2])
    nt.links.new(mix.outputs[0], out.inputs["Surface"])
    return m


def ink(objs, thickness):
    """Inverted-hull outlines: a flipped, slightly fatter shell behind every mesh."""
    m = outline_material()
    for o in objs:
        if o.type != "MESH" or o.name.startswith("Face"):
            continue
        o.data.materials.append(m)
        mod = o.modifiers.new("Ink", "SOLIDIFY")
        mod.thickness = thickness
        mod.offset = 1
        mod.use_flip_normals = True
        mod.use_rim = False
        mod.material_offset = len(o.data.materials) - 1


# ---------------------------------------------------------------- variants (for Roblox's icon A/B test)
# a: the icon, the giant goose about to eat the courier. b: the crash, with a cake flying (it says "delivery").
# c: the mother dragon. Same courier, face and logo in all three: one character. Each monster is placed by its head.
VARIANTS = {
    "a": {"file": "icon.png", "monster": ("Goose", (-2.7, -1.0, 4.1), -55, 0.19), "courier": (1.9, 0.0, -0.5),
          "base": (30, 130, 255), "rays": (85, 185, 255), "glow": (230, 248, 255), "edge": (15, 45, 160)},
    "b": {"file": "icon_b.png", "parcel": ("Parcel_Cake", (-2.6, 1.0, 4.4), (-50, 15, 25)), "scooter": "e8443a", "courier": (1.2, 0, 0.3),
          "base": (255, 178, 30), "rays": (255, 214, 70), "glow": (255, 250, 220), "edge": (230, 90, 20)},
    "c": {"file": "icon_c.png", "monster": ("Dragon", (-2.4, -1.5, 3.7), -50, 0.26), "courier": (2.0, 0.0, -0.5),
          "base": (150, 70, 235), "rays": (190, 120, 255), "glow": (255, 235, 255), "edge": (70, 20, 140)},
}

HEADS = {"Goose": (30, 86), "Dragon": (18, 20)}  # how far forward and how high each one's head is, in studs


# ---------------------------------------------------------------- background and finish
def starburst(n, centre, v=VARIANTS["a"]):
    from PIL import Image, ImageDraw, ImageFilter

    img = Image.new("RGB", (n, n), v["base"])
    d = ImageDraw.Draw(img)
    cx, cy = centre
    rays = 18
    for k in range(rays):
        a0, a1 = (k * 2) * math.pi / rays, (k * 2 + 1) * math.pi / rays
        R = n * 1.5
        d.polygon([(cx, cy), (cx + math.cos(a0) * R, cy + math.sin(a0) * R), (cx + math.cos(a1) * R, cy + math.sin(a1) * R)], fill=v["rays"])
    glow = Image.new("L", (n, n), 0)
    ImageDraw.Draw(glow).ellipse((cx - n * 0.35, cy - n * 0.35, cx + n * 0.35, cy + n * 0.35), fill=255)
    glow = glow.filter(ImageFilter.GaussianBlur(n // 8))
    img = Image.composite(Image.new("RGB", (n, n), v["glow"]), img, glow)
    edge = Image.new("L", (n, n), 0)
    ImageDraw.Draw(edge).ellipse((-n * 0.25, -n * 0.25, n * 1.25, n * 1.25), fill=255)
    edge = edge.filter(ImageFilter.GaussianBlur(n // 10))
    return Image.composite(img, Image.new("RGB", (n, n), v["edge"]), edge)  # vignette


def finish(render_path, out_path, v=VARIANTS["a"]):
    """Starburst behind, a thick dark sticker outline round the whole cut-out, then the render on top."""
    from PIL import Image, ImageFilter

    fg = Image.open(render_path).convert("RGBA")
    n = fg.width
    a = fg.getchannel("A")
    bbox = a.getbbox()
    bg = starburst(n, ((bbox[0] + bbox[2]) // 2, (bbox[1] + bbox[3]) // 2), v).convert("RGBA")
    rim = a.point(lambda v: 255 if v > 40 else 0).filter(ImageFilter.MaxFilter(15)).filter(ImageFilter.GaussianBlur(1.5))
    sticker = Image.new("RGBA", (n, n), INK)
    sticker.putalpha(rim)
    shadow = Image.new("RGBA", (n, n), (90, 30, 0, 0))
    shadow.putalpha(rim.filter(ImageFilter.GaussianBlur(14)).point(lambda v: v * 120 // 255))
    bg.alpha_composite(shadow, (10, 16))
    bg.alpha_composite(sticker)
    bg.alpha_composite(fg)
    logo = Image.open(os.path.join(OUT, "logo.png")).convert("RGBA")
    logo = logo.crop(logo.getchannel("A").getbbox())
    w = int(n * 0.74)
    logo = logo.resize((w, w * logo.height // logo.width), Image.LANCZOS)
    m = n // 60
    halo = Image.new("L", (w + 4 * m, logo.height + 4 * m), 0)
    halo.paste(logo.getchannel("A"), (2 * m, 2 * m))
    halo = halo.filter(ImageFilter.MaxFilter(m | 1)).filter(ImageFilter.GaussianBlur(1.5))
    at = ((n - w) // 2, n - logo.height - n // 40)
    bg.paste(Image.new("RGB", halo.size, INK[:3]), (at[0] - 2 * m, at[1] - 2 * m), halo)
    bg.alpha_composite(logo, at)
    bg.convert("RGB").save(out_path)


def check_sheet(icon_path, name="_icon_check"):
    """The icon at the sizes players actually see it: front-page tile, search result, and full."""
    from PIL import Image

    icon = Image.open(icon_path).convert("RGB")
    out = Image.new("RGB", (512 + 40 + 150 + 30 + 90 + 40, 552), (30, 31, 36))
    out.paste(icon.resize((512, 512), Image.LANCZOS), (20, 20))
    out.paste(icon.resize((150, 150), Image.LANCZOS), (552, 20))
    out.paste(icon.resize((90, 90), Image.LANCZOS), (552 + 180, 20))
    out.save(os.path.join(lib.PREVIEWS, name + ".png"))


def monster(kind, head, yaw, scale):
    """One of the creatures from the game's own FBX (assets/monsters.py), its head at `head`, turned by `yaw` degrees."""
    before = set(bpy.data.objects)
    bpy.ops.import_scene.fbx(filepath=os.path.join(lib.EXPORT, "import", "monsters.fbx"))
    root = bpy.data.objects.new(kind, None)
    bpy.context.scene.collection.objects.link(root)
    for o in [o for o in bpy.data.objects if o not in before and o != root]:
        if not o.name.startswith(kind + "_"):
            bpy.data.objects.remove(o)
            continue
        o.data.materials.clear()
        o.data.materials.append(lib.material())
        o.data.transform(o.matrix_world)
        o.matrix_world = Matrix()
        o.parent = root
    a, forward, up = math.radians(yaw), HEADS[kind][0] * scale, HEADS[kind][1] * scale
    root.location = (head[0] + math.sin(a) * forward, head[1] - math.cos(a) * forward, head[2] - up)
    root.rotation_euler, root.scale = (0, 0, a), (scale,) * 3


def main(key="a"):
    v = VARIANTS[key]
    os.makedirs(OUT, exist_ok=True)
    lib.reset()
    lib.write_palette()
    sc = bpy.context.scene
    face = face_texture(os.path.join(OUT, "_face_scream.png"))

    # courier, big and central, flung back toward the camera with arms out
    root, parts = courier_mod.courier("fly", location=v["courier"], rotation=(-12, 14, 8), face="none", hair="pal")
    head = next(p for p in parts if p.name.startswith("C_Head"))
    head.scale = (1.5, 1.5, 1.5)  # cartoon big head: the face is what reads at 150 px
    face_decal(head, face)
    # the camera looks toward -Y, so -X is frame right
    if v.get("monster"):
        monster(*v["monster"])
    else:
        kind, where, turn = v["parcel"]
        bt.place(deliverables.ASSETS[kind]()[0], where, turn, None, kind) if kind not in bt.parcels.ASSETS else bt.parcel(kind, where, turn)
        bt.vehicle("Vehicle_Scooter", (3.2, -3.0, -0.6), (40, -35, 120), v["scooter"])  # flipping away, lower left
    bpy.context.view_layer.update()
    ink([o for o in sc.objects if o.type == "MESH"], 0.07)

    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = 48 if SIZE > 600 else 12
    sc.cycles.use_denoising = True
    sc.render.film_transparent = True
    sc.render.resolution_x = sc.render.resolution_y = SIZE
    sc.view_settings.view_transform = "AgX"
    sc.view_settings.look = "AgX - Punchy"
    w = bpy.data.worlds.new("w")
    w.use_nodes = True
    w.node_tree.nodes["Background"].inputs[0].default_value = (1, 0.95, 0.85, 1)
    w.node_tree.nodes["Background"].inputs[1].default_value = 1.1
    sc.world = w
    sun = bpy.data.objects.new("Sun", bpy.data.lights.new("Sun", "SUN"))
    sun.data.energy = 3.0
    sun.data.angle = math.radians(15)
    sun.rotation_euler = Vector((0.5, 1.0, 1.2)).to_track_quat("Z", "Y").to_euler()  # from the front, above, left
    sc.collection.objects.link(sun)

    cam = bpy.data.objects.new("Cam", bpy.data.cameras.new("Cam"))
    cam.data.lens = 50
    cam.location = (0.6, 14.0, 3.5)  # close: the courier fills most of the square
    cam.rotation_euler = (Vector((0, 0, 1.5)) - cam.location).to_track_quat("-Z", "Y").to_euler()
    sc.collection.objects.link(cam)
    sc.camera = cam

    import tempfile

    raw = os.path.join(tempfile.gettempdir(), "_icon_raw.png")
    sc.render.filepath = raw
    bpy.ops.render.render(write_still=True)
    out = os.path.join(OUT, v["file"])
    finish(raw, out, v)
    check_sheet(out, "_icon_check" if key == "a" else "_icon_check_" + key)
    print("wrote", out)


if __name__ == "__main__":
    for key in sys.argv[1:] or ["a"]:
        main(key)
