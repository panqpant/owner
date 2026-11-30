"""Renders an icon for every item (art/items/spec.py) and packs them into icon sheets the game shows
with ImageRectOffset: 16 x 16 icons of 128 px per 2048 px sheet, item id order.

    python items/render_icons.py                 every item (a few hours: run it in the background)
    python items/render_icons.py --base Teddy    one base's variants, for checking the finishes
Writes export/items/sheet_NN.png (and previews/_items_<base>.png for a single base).
"""

import colorsys
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ART = os.path.dirname(HERE)
sys.path.insert(0, ART)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ART, "marketing"))

import lib  # noqa: E402  (imports bpy)
import bpy  # noqa: E402

import build_icons  # noqa: E402  (stage and framing shared with the store icons)
import spec  # noqa: E402
from assets import deliverables, parcels  # noqa: E402

CELL, PER_ROW = 128, 16
PER_SHEET = PER_ROW * PER_ROW
OUT = os.path.join(lib.EXPORT, "items")
TMP = os.path.join(OUT, "_cells")
MODELS = {**parcels.ASSETS, **deliverables.ASSETS}


def lin(hexcol):
    return tuple(((c / 255) / 12.92 if c / 255 <= 0.04045 else ((c / 255 + 0.055) / 1.055) ** 2.4) for c in bytes.fromhex(hexcol))


def finish_material(finish, colour):
    """A node material on top of the palette texture: the colourway re-hues saturated areas, then the finish."""
    m = bpy.data.materials.new(f"{finish}_{colour['id']}")
    m.use_nodes = True
    nt = m.node_tree
    N, L = nt.nodes, nt.links
    b = N["Principled BSDF"]
    tex = N.new("ShaderNodeTexImage")
    tex.image = bpy.data.images.load(os.path.join(lib.EXPORT, "palette_color.png"), check_existing=True)
    tex.interpolation = "Closest"
    uv = N.new("ShaderNodeUVMap")
    L.new(uv.outputs[0], tex.inputs[0])
    col = tex.outputs["Color"]
    if colour["hex"]:
        h, s, v = colorsys.rgb_to_hsv(*(c / 255 for c in bytes.fromhex(colour["hex"])))
        sep, comb = N.new("ShaderNodeSeparateColor"), N.new("ShaderNodeCombineColor")
        sep.mode = comb.mode = "HSV"
        L.new(col, sep.inputs[0])
        mask = N.new("ShaderNodeMapRange")  # only coloured areas change: greys, blacks and whites stay
        mask.inputs["From Min"].default_value, mask.inputs["From Max"].default_value = 0.12, 0.3
        L.new(sep.outputs[1], mask.inputs["Value"])
        comb.inputs[0].default_value = h
        smax = N.new("ShaderNodeMath")
        smax.operation = "MAXIMUM"
        smax.inputs[1].default_value = s * 0.8
        L.new(sep.outputs[1], smax.inputs[0])
        L.new(smax.outputs[0], comb.inputs[1])
        L.new(sep.outputs[2], comb.inputs[2])
        mix = N.new("ShaderNodeMix")
        mix.data_type = "RGBA"
        L.new(mask.outputs[0], mix.inputs[0])  # RGBA mix: Factor 0, colours A/B 6/7, result 2
        L.new(col, mix.inputs[6])
        L.new(comb.outputs[0], mix.inputs[7])
        col = mix.outputs[2]
    tint = lin(colour["hex"]) if colour["hex"] else None

    def mixc(a, b_, fac):
        mx = N.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        mx.inputs[0].default_value = fac
        for slot, v in ((6, a), (7, b_)):
            if isinstance(v, tuple):
                mx.inputs[slot].default_value = (*v, 1)
            else:
                L.new(v, mx.inputs[slot])
        return mx.outputs[2]

    obj = N.new("ShaderNodeTexCoord").outputs["Object"]

    def punch(c, sat, val):
        hs = N.new("ShaderNodeHueSaturation")
        hs.inputs["Saturation"].default_value = sat
        hs.inputs["Value"].default_value = val
        L.new(c, hs.inputs["Color"])
        return hs.outputs["Color"]

    b.inputs["Roughness"].default_value = 0.55
    if finish == "Glossy":
        b.inputs["Roughness"].default_value = 0.12
        b.inputs["Coat Weight"].default_value = 1.0
    elif finish == "Neon":
        glow = punch(col, 2.2, 1.0)  # neon wants full saturation and its own light
        L.new(glow, b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = 3.0
        col = punch(col, 2.0, 0.25)
    elif finish == "Frosted":
        col = mixc(punch(col, 1.8, 1.0), (0.85, 0.95, 1.0), 0.2)  # icy, but the colour still reads
        b.inputs["Roughness"].default_value = 0.35
        b.inputs["Transmission Weight"].default_value = 0.12
        b.inputs["Coat Weight"].default_value = 1.0
    elif finish == "Candy":
        wave = N.new("ShaderNodeTexWave")
        wave.inputs["Scale"].default_value = 1.6
        wave.bands_direction = "DIAGONAL"
        L.new(obj, wave.inputs["Vector"])
        ramp = N.new("ShaderNodeMath")
        ramp.operation = "GREATER_THAN"
        ramp.inputs[1].default_value = 0.85  # thick coloured bands, thin white stripes
        L.new(wave.outputs["Fac"], ramp.inputs[0])
        mx = N.new("ShaderNodeMix")
        mx.data_type = "RGBA"
        L.new(ramp.outputs[0], mx.inputs[0])
        L.new(punch(col, 1.6, 1.05), mx.inputs[6])
        mx.inputs[7].default_value = (1, 1, 1, 1)
        col = mx.outputs[2]
        b.inputs["Roughness"].default_value = 0.15
        b.inputs["Coat Weight"].default_value = 1.0
    elif finish == "Camo":
        noise = N.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 2.2
        noise.inputs["Detail"].default_value = 1.0
        L.new(obj, noise.inputs["Vector"])
        cr = N.new("ShaderNodeValToRGB")
        cr.color_ramp.interpolation = "CONSTANT"
        base = tint or (0.12, 0.2, 0.08)
        cr.color_ramp.elements[0].color = (*[c * 0.35 for c in base], 1)
        cr.color_ramp.elements[1].position = 0.45
        cr.color_ramp.elements[1].color = (*[c * 0.7 for c in base], 1)
        e = cr.color_ramp.elements.new(0.6)
        e.color = (0.25, 0.2, 0.12, 1)
        L.new(noise.outputs["Fac"], cr.inputs[0])
        col = cr.outputs["Color"]
        b.inputs["Roughness"].default_value = 0.8
    elif finish == "Chrome":
        col = mixc((0.9, 0.92, 0.95), tint or (0.9, 0.92, 0.95), 0.7)  # coloured chrome, like anodised metal
        b.inputs["Metallic"].default_value = 1.0
        b.inputs["Roughness"].default_value = 0.06
    elif finish == "Golden":
        col = mixc((1.0, 0.68, 0.18), tint or (1.0, 0.68, 0.18), 0.35)
        b.inputs["Metallic"].default_value = 1.0
        b.inputs["Roughness"].default_value = 0.2
    elif finish == "Galaxy":
        vor = N.new("ShaderNodeTexVoronoi")
        vor.inputs["Scale"].default_value = 18
        vor.feature = "F1"
        L.new(obj, vor.inputs["Vector"])
        stars = N.new("ShaderNodeMath")
        stars.operation = "LESS_THAN"
        stars.inputs[1].default_value = 0.16  # big enough to read at icon size
        L.new(vor.outputs["Distance"], stars.inputs[0])
        noise = N.new("ShaderNodeTexNoise")
        noise.inputs["Scale"].default_value = 1.5
        L.new(obj, noise.inputs["Vector"])
        cr = N.new("ShaderNodeValToRGB")
        cr.color_ramp.elements[0].color = (0.02, 0.01, 0.08, 1)
        cr.color_ramp.elements[1].color = (*[c * 0.55 for c in (tint or (0.35, 0.1, 0.6))], 1)  # deep space, so stars show
        L.new(noise.outputs["Fac"], cr.inputs[0])
        col = cr.outputs["Color"]
        boost = N.new("ShaderNodeMath")
        boost.operation = "MULTIPLY"
        boost.inputs[1].default_value = 6
        L.new(stars.outputs[0], boost.inputs[0])
        L.new(boost.outputs[0], b.inputs["Emission Strength"])
        b.inputs["Emission Color"].default_value = (1, 1, 1, 1)
        b.inputs["Roughness"].default_value = 0.25
        b.inputs["Coat Weight"].default_value = 1.0
    elif finish == "Rainbow":
        sep = N.new("ShaderNodeSeparateXYZ")
        L.new(obj, sep.inputs[0])
        hue = N.new("ShaderNodeMath")
        hue.operation = "MULTIPLY_ADD"
        hue.inputs[1].default_value = 0.35
        hue.inputs[2].default_value = 0.0 if not colour["hex"] else colorsys.rgb_to_hsv(*(c / 255 for c in bytes.fromhex(colour["hex"])))[0]
        L.new(sep.outputs["Z"], hue.inputs[0])
        comb = N.new("ShaderNodeCombineColor")
        comb.mode = "HSV"
        L.new(hue.outputs[0], comb.inputs[0])
        comb.inputs[1].default_value, comb.inputs[2].default_value = 1.0, 1.0
        col = comb.outputs[0]
        L.new(col, b.inputs["Emission Color"])
        b.inputs["Emission Strength"].default_value = 0.8
        b.inputs["Roughness"].default_value = 0.15
        b.inputs["Coat Weight"].default_value = 1.0
    L.new(col, b.inputs["Base Color"])
    return m


def render_base(base, variants):
    """Builds one base model and renders each of its variants to TMP/<id>.png."""
    lib.reset()
    lib.write_palette()
    objs, _ = MODELS[base["model"]]()
    build_icons.stage()
    build_icons.frame(objs)
    sc = bpy.context.scene
    sc.render.resolution_x = sc.render.resolution_y = CELL
    sc.cycles.samples = 10
    cache = {}
    for it in variants:
        key = (it["finish"], it["colour"])
        if key not in cache:
            colour = next(c for c in spec.COLOURWAYS if c["id"] == it["colour"])
            cache[key] = finish_material(it["finish"], colour)
        for o in objs:
            o.data.materials.clear()
            o.data.materials.append(cache[key])
        sc.render.filepath = os.path.join(TMP, f"{it['id']}.png")
        bpy.ops.render.render(write_still=True)


# Bases Roblox moderation could read as weapons, explosives or alcohol: their cells stay empty in the sheets
# (src/shared/ItemIcons.luau has the same list and shows a tile instead). Remove a base here only together.
NO_ICON = {"Cannon", "Firework", "ShipInBottle"}


def pack(ids, path):
    from PIL import Image

    hidden = {it["id"] for it in spec.items() if it["base"] in NO_ICON}

    sheet = Image.new("RGBA", (CELL * PER_ROW, CELL * PER_ROW), (0, 0, 0, 0))
    for k, i in enumerate(ids):
        p = os.path.join(TMP, f"{i}.png")
        if i not in hidden and os.path.exists(p):
            sheet.paste(Image.open(p).convert("RGBA"), ((k % PER_ROW) * CELL, (k // PER_ROW) * CELL))
    sheet.save(path)


def main():
    os.makedirs(TMP, exist_ok=True)
    items = spec.items()
    only = sys.argv[sys.argv.index("--base") + 1] if "--base" in sys.argv else None
    for base in spec.BASES:
        if only and base["id"] != only:
            continue
        variants = [it for it in items if it["base"] == base["id"]]
        if not only and all(os.path.exists(os.path.join(TMP, f"{it['id']}.png")) for it in variants):
            continue  # already rendered: rerunning only fills gaps
        render_base(base, variants)
        print("rendered", base["id"], len(variants), flush=True)
    if only:
        variants = [it["id"] for it in items if it["base"] == only]
        pack(variants, os.path.join(lib.PREVIEWS, f"_items_{only}.png"))
        return
    for s in range(math.ceil(len(items) / PER_SHEET)):
        pack(range(s * PER_SHEET + 1, min((s + 1) * PER_SHEET, len(items)) + 1), os.path.join(OUT, f"sheet_{s + 1:02d}.png"))
    print("packed", math.ceil(len(items) / PER_SHEET), "sheets")


if __name__ == "__main__":
    main()
