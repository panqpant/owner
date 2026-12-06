"""Renders the city's signs, billboards and posters in Blender (v2, Dec 2026), replacing the flat PIL drawings
from build_textures.py for those three kinds. Each is a small 3D scene seen head-on by an orthographic
camera: a bevelled panel, extruded Fredoka lettering with a dark outline, and the game's own models as the
pictures (vehicles, parcels, deliverables), under soft studio light. Same file names and sizes as before,
so the map places them unchanged. Road markings, cracks, graffiti and particles stay in build_textures.py.

Run:  blender -b -P <wrapper> -- textures/render_decals.py [name ...]
"""

import math
import os
import sys

ART = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, ART)

import lib  # noqa: E402  (imports bpy)
import bpy  # noqa: E402
from mathutils import Vector  # noqa: E402

from assets import deliverables, items, parcels, vehicles  # noqa: E402

FONT = os.path.join(ART, "fonts", "FredokaOne-Regular.ttf")
OUT = os.path.join(lib.EXPORT, "textures", "decals")
MODELS = {**parcels.ASSETS, **deliverables.ASSETS, **vehicles.ASSETS, **items.ASSETS}
INK = "1b1c21"


# ------------------------------------------------------------------ scene pieces


def lin(hexcol):
    return tuple(((c / 255) / 12.92 if c / 255 <= 0.04045 else ((c / 255 + 0.055) / 1.055) ** 2.4) for c in bytes.fromhex(hexcol))


_mats = {}


def mat(hexcol, rough=0.45, emit=0.0):
    key = (hexcol, rough, emit)
    if key not in _mats:
        m = bpy.data.materials.new(f"m_{hexcol}_{rough}_{emit}")
        m.use_nodes = True
        b = m.node_tree.nodes["Principled BSDF"]
        b.inputs["Base Color"].default_value = (*lin(hexcol), 1)
        b.inputs["Roughness"].default_value = rough
        if emit:
            b.inputs["Emission Color"].default_value = (*lin(hexcol), 1)
            b.inputs["Emission Strength"].default_value = emit
        _mats[key] = m
    return _mats[key]


def gradient_mat(top, bottom):
    """Vertical gradient (top colour to bottom colour) on a plane's generated Z, lit softly."""
    m = bpy.data.materials.new(f"g_{top}_{bottom}")
    m.use_nodes = True
    N, L = m.node_tree.nodes, m.node_tree.links
    b = N["Principled BSDF"]
    b.inputs["Roughness"].default_value = 0.8
    coord, sep, ramp = N.new("ShaderNodeTexCoord"), N.new("ShaderNodeSeparateXYZ"), N.new("ShaderNodeValToRGB")
    L.new(coord.outputs["Generated"], sep.inputs[0])
    L.new(sep.outputs["Z"], ramp.inputs[0])
    ramp.color_ramp.elements[0].color = (*lin(bottom), 1)
    ramp.color_ramp.elements[1].color = (*lin(top), 1)
    L.new(ramp.outputs[0], b.inputs["Base Color"])
    L.new(ramp.outputs[0], b.inputs["Emission Color"])
    b.inputs["Emission Strength"].default_value = 0.35  # backgrounds glow a little: never muddy
    return m


def solid(name, mesh: lib.Mesh, material):
    o = mesh.done()
    o.name = name
    o.data.materials.clear()
    o.data.materials.append(material)
    return o


def panel(w, h, fill, border=INK, edge=0.05, depth=0.12, y=0.0, z=0.0, x=0.0, radius=0.08):
    """A sign board: a dark rim with the coloured face set into it, both bevelled."""
    solid("rim", lib.Mesh("rim").box((w, depth, h), (x, y + depth / 2, z), "white", bevel=radius, segments=3), mat(border, 0.5))
    face = fill if isinstance(fill, bpy.types.Material) else mat(fill, 0.55)
    solid("face", lib.Mesh("face").box((w - 2 * edge, depth, h - 2 * edge), (x, y - 0.02 + depth / 2, z), "white", bevel=radius * 0.7, segments=3), face)


def text(body, size, x, z, fill, max_w=None, y=-0.05, outline=INK, extrude=0.03, align="CENTER", rough=0.35, out_w=0.075):
    """Extruded lettering facing the camera, with a thicker dark copy behind it as the outline."""
    objs = []
    # the outline sits fully behind the letters (font extrusion goes both ways, so step back past it)
    for k, (colour, offset, dy) in enumerate(((fill, 0.0, 0.0), (outline, size * out_w, extrude * 2 + 0.01))):
        if k == 1 and not outline:
            break
        cu = bpy.data.curves.new(f"t{k}", "FONT")
        cu.body = body
        cu.font = bpy.data.fonts.load(FONT, check_existing=True)
        cu.size = size
        cu.align_x = align
        cu.align_y = "CENTER"
        cu.extrude = extrude
        cu.bevel_depth = size * 0.02 if k == 0 else 0
        cu.offset = offset
        o = bpy.data.objects.new(f"t{k}", cu)
        o.rotation_euler = (math.radians(90), 0, 0)
        o.location = (x, y + dy, z)
        o.data.materials.append(mat(colour, rough))
        bpy.context.scene.collection.objects.link(o)
        objs.append(o)
    bpy.context.view_layer.update()
    if max_w:
        wid = max(o.dimensions.x for o in objs)
        if wid > max_w:
            for o in objs:
                o.scale = (max_w / wid,) * 3
    return objs


def hero(model, x, z, height, yaw=200, pitch=12, y=-0.3, scale_w=None, roll=0):
    """One of the game's models, scaled to `height` (or to fit `scale_w` wide), turned to show its 3/4 side."""
    objs, _ = MODELS[model]()
    lo, hi = lib.bounds(objs)
    centre = Vector([(lo[i] + hi[i]) / 2 for i in range(3)])
    s = height / max(hi[2] - lo[2], 1e-3)
    if scale_w:
        s = min(s, scale_w / max(hi[0] - lo[0], hi[1] - lo[1]))
    root = bpy.data.objects.new("hero", None)
    bpy.context.scene.collection.objects.link(root)
    for o in objs:
        o.parent = root
        o.location -= centre
    root.scale = (s, s, s)
    root.rotation_euler = (math.radians(pitch), math.radians(roll), math.radians(yaw))
    root.location = (x, y, z)
    return root


def stage(w_px, h_px, transparent=True, samples=48):
    lib.reset()
    _mats.clear()
    sc = bpy.context.scene
    sc.render.engine = "CYCLES"
    sc.cycles.device = "CPU"
    sc.cycles.samples = samples
    sc.cycles.use_denoising = True
    sc.render.resolution_x, sc.render.resolution_y = w_px, h_px
    sc.render.film_transparent = transparent
    sc.view_settings.view_transform = "Standard"  # signs need the palette's real, punchy colours (AgX washed them out)
    world = bpy.data.worlds.new("w")
    world.use_nodes = True
    world.node_tree.nodes["Background"].inputs[0].default_value = (0.9, 0.93, 1.0, 1)
    world.node_tree.nodes["Background"].inputs[1].default_value = 0.6
    sc.world = world
    sun = bpy.data.objects.new("sun", bpy.data.lights.new("sun", "SUN"))
    sun.data.energy = 2.2
    sun.data.angle = math.radians(8)
    sun.rotation_euler = (math.radians(55), 0, math.radians(-25))  # from the front, high on the left
    sc.collection.objects.link(sun)
    W = w_px / h_px  # the canvas is W x 1 in world units, centred on the origin, facing -Y
    cam = bpy.data.objects.new("cam", bpy.data.cameras.new("cam"))
    cam.data.type = "ORTHO"
    cam.data.ortho_scale = max(W, 1.0)
    cam.location = (0, -20, 0)
    cam.rotation_euler = (math.radians(90), 0, 0)
    cam.data.clip_end = 60
    sc.collection.objects.link(cam)
    sc.camera = cam
    return W


def render(name):
    os.makedirs(OUT, exist_ok=True)
    sc = bpy.context.scene
    sc.render.filepath = os.path.join(OUT, name + ".png")
    bpy.ops.render.render(write_still=True)
    print("rendered", name, flush=True)


# ------------------------------------------------------------------ the decals


def wide_sign(name, w_px, h_px, title, fill, letters="ffffff", left=None, right=None, border=INK):
    """Building fascia signs (depot, garage, VIP, lodge, leaderboard): a long board, lettering, models at the ends."""
    W = stage(w_px, h_px)
    panel(W, 1.0, fill, border, edge=0.06)
    room = W - (2.6 if left or right else 0.5)
    text(title, 0.62, 0, -0.02, letters, max_w=room)
    if left:
        hero(left, -W / 2 + 0.6, 0, 0.72, yaw=210, scale_w=0.8)
    if right:
        hero(right, W / 2 - 0.6, 0, 0.72, yaw=150, scale_w=0.8)
    render(name)


SHOPS = [  # (file, name, face, letters, model)
    ("sign_shop_1", "Parcel & Pastry", "ffe3b0", "8b5a3c", "Parcel_Cupcakes"),
    ("sign_shop_2", "Page Turner Books", "3a7bf0", "ffffff", "Parcel_Books"),
    ("sign_shop_3", "The Fragile Vase", "6ec6ff", "ffffff", "Parcel_Vase"),
    ("sign_shop_4", "Lucky Laptops", "43b85c", "ffffff", "Parcel_Laptop"),
    ("sign_shop_5", "Cake Expectations", "ff8fc7", "ffffff", "Parcel_WeddingCake"),
    ("sign_shop_6", "Piano Forte", "1b1c21", "ffffff", "Parcel_Piano"),
    ("sign_shop_7", "Teddy's Toys", "ff7b5c", "ffffff", "Parcel_Teddy"),
    ("sign_shop_8", "Fishy Business", "1fb5a8", "ffffff", "Parcel_Goldfish"),
]

DISTRICTS = [  # (file, label, face)
    ("sign_district_hub", "HUB", "43b85c"),
    ("sign_district_suburbs", "SUBURBS", "43b85c"),
    ("sign_district_old_town", "OLD TOWN", "43b85c"),
    ("sign_district_docks", "DOCKS", "3a7bf0"),
    ("sign_district_downtown", "DOWNTOWN", "3a7bf0"),
    ("sign_district_mountain_road", "MOUNTAIN ROAD", "8b5a3c"),
]


def shop_sign(name, title, face, letters, model):
    W = stage(512, 96)
    panel(W, 1.0, face, INK, edge=0.07)
    hero(model, -W / 2 + 0.55, 0, 0.74, yaw=205, scale_w=0.8)
    text(title, 0.56, 0.45, -0.02, letters, max_w=W - 1.35)
    render(name)


def district_sign(name, label, face):
    """Road-sign style: a reflective white inner border, big white letters."""
    W = stage(512, 112)
    panel(W, 1.0, face, "f4f4f8", edge=0.07)
    panel(W - 0.2, 0.8, face, "f4f4f8", edge=0.03, depth=0.05, y=-0.08)
    text(label, 0.6, 0, -0.02, "ffffff", max_w=W - 0.6, y=-0.14, outline=None, extrude=0.03)  # in front of the inner border
    render(name)


def billboard(name, top, bottom, headline, sub, model, model_h=0.72, yaw=215, extras=(), pitch=12):
    """2:1 billboard: gradient sky, sun rays, the product big on the left, the pitch on the right."""
    W = stage(1024, 512, transparent=False, samples=64)
    solid("bg", lib.Mesh("bg").box((W, 0.05, 1.0), (0, 0.6, 0), "white", bevel=0), gradient_mat(top, bottom))
    for k in range(9):  # soft rays fanning out behind the product
        ang = -70 + k * 17.5
        solid("ray", lib.Mesh("ray").box((0.12, 0.01, 1.6), (-0.55, 0.5, -0.05), "white", rot=(0, ang, 0), bevel=0), mat("ffffff", 0.9, 0.25))
    hero(model, -0.5, -0.04, model_h * 0.85, yaw=yaw, pitch=pitch, scale_w=0.8)
    for m, x, z, h, yw, r in extras:
        hero(m, x, z, h, yaw=yw, roll=r, y=-0.5)
    text(headline, 0.2, 0.42, 0.13, "ffffff", max_w=1.05)
    text(sub, 0.1, 0.42, -0.14, "ffd23f", max_w=1.0, out_w=0.06)  # a thin outline: thick ones spike on small text
    render(name)


def poster(name, title, title2, caption, paper, title_colour, model, yaw=210):
    """Portrait paper poster: big two-line headline, a 'photo' of the subject, a caption."""
    W = stage(256, 384, transparent=False, samples=48)
    solid("paper", lib.Mesh("paper").box((W, 0.05, 1.0), (0, 0.6, 0), "white", bevel=0), mat(paper, 0.9, 0.15))
    text(title, 0.16, 0, 0.36, title_colour, max_w=W - 0.1)
    text(title2, 0.085, 0, 0.23, INK, max_w=W - 0.12, outline=None)
    panel(W - 0.14, 0.46, "c9ccd4", INK, edge=0.015, depth=0.03, y=0.5, z=-0.07)  # the photo frame
    hero(model, 0, -0.08, 0.36, yaw=yaw, y=0.2, scale_w=0.5)
    text(caption, 0.05, 0, -0.39, INK, max_w=W - 0.1, outline=None)
    render(name)


def jobs():
    out = {
        "sign_depot": lambda: wide_sign("sign_depot", 1024, 160, "RAGDOLL COURIERS", "23306b", "ffd23f", "Parcel_Post", "Vehicle_Scooter"),
        "sign_leaderboard": lambda: wide_sign("sign_leaderboard", 1024, 128, "TOP COURIERS", "1b1c21", "ffd23f", "Parcel_GrandTrophy", "Parcel_Crown"),
        "sign_garage": lambda: wide_sign("sign_garage", 1024, 136, "GARAGE", "3a7bf0", "ffffff", "Vehicle_Scooter", "Vehicle_EBike"),
        "sign_vip": lambda: wide_sign("sign_vip", 1024, 136, "VIP GARAGE", "1b1c21", "ffd23f", "Parcel_Crown", "Vehicle_RocketScooter", border="ffc83d"),
        "sign_lodge": lambda: wide_sign("sign_lodge", 1024, 124, "SUMMIT LODGE", "23306b", "ffffff", "Parcel_Snowman", None),
        "billboard_couriers": lambda: billboard(
            "billboard_couriers", "6ec6ff", "3a7bf0", "DELIVER ANYTHING", "in one piece (probably)", "Vehicle_Scooter",
            extras=[("Parcel_Post", -0.05, 0.3, 0.18, 30, 25), ("Parcel_Post", -1.0, 0.32, 0.14, 70, -20)],
        ),
        # (the file keeps its old name so the map needn't change; the pass is Foam Packing now)
        "billboard_bubblewrap": lambda: billboard("billboard_bubblewrap", "6ee0d0", "1fb5a8", "FOAM PACKING", "half the damage, all the fun", "Parcel_Post", 0.55),
        "billboard_rocket": lambda: billboard("billboard_rocket", "ffb02e", "e8443a", "ROCKET SCOOTER", "now 90% more rocket", "Vehicle_RocketScooter"),
        "billboard_insurance": lambda: billboard("billboard_insurance", "a6e34a", "2c7a43", "PARCEL INSURANCE", "because ramps", "Item_Shield", 0.62, yaw=180, pitch=-75),  # the shield model lies face-up: tip its face toward the camera
        "billboard_lodge": lambda: billboard("billboard_lodge", "b9a2ff", "23306b", "SUMMIT LODGE", "hot cocoa at the top", "Parcel_Snowman", 0.75, yaw=190),
        "billboard_fish": lambda: billboard("billboard_fish", "6ec6ff", "23306b", "FISHY BUSINESS", "fresh catch at the docks", "Parcel_Lobster", 0.5),
        "poster_lost_chicken": lambda: poster("poster_lost_chicken", "LOST", "CHICKEN", "last seen flying off a scooter", "fff1d6", "e8443a", "Parcel_Chicken"),
        "poster_courier_month": lambda: poster("poster_courier_month", "COURIER", "OF THE MONTH", "0 crashes (we checked)", "e3f3ff", "3a7bf0", "Parcel_GrandTrophy"),
        "poster_cake_contest": lambda: poster("poster_cake_contest", "CAKE", "CONTEST", "Saturday · Old Town square", "ffe6f2", "e83e8c", "Parcel_WeddingCake"),
        "poster_beware_dog": lambda: poster("poster_beware_dog", "BEWARE", "OF THE DOG", "he does not like scooters", "fff6c8", "e8443a", "Parcel_RobotDog"),
    }
    for f, title, face, letters, model in SHOPS:
        out[f] = lambda f=f, t=title, fc=face, lt=letters, m=model: shop_sign(f, t, fc, lt, m)
    for f, label, face in DISTRICTS:
        out[f] = lambda f=f, lb=label, fc=face: district_sign(f, lb, fc)
    return out


def main(only):
    lib.write_palette()
    for name, job in jobs().items():
        if not only or name in only:
            job()


if __name__ == "__main__":
    main(set(sys.argv[1:]))
