"""The in-game map's picture (src/client/Minimap.client.luau): the big world from straight above, north up, drawn from the
same data the game is built from, so it's always true to the land.

python art/map/world_map_image.py     (after world_export, world_scenery or world_landmarks change anything you can see)
Writes art/export/map/map_all.png (1024, the whole world) and map_<col>_<row>.png (SPLIT x SPLIT tiles of 1024, the detail),
which are uploaded by hand; their ids go in src/shared/MapImages.luau.
"""
import glob
import json
import math
import os
import re
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageEnhance, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from world_scenery import ROOT, WORLD, blur, load  # noqa: E402

OUT = os.path.join(ROOT, "art", "export", "map")
SPLIT, TILE = 4, 1024
SIZE = SPLIT * TILE
# ground by terrain material (WorldBuilder.CARTOON), softened to sit behind the roads
GROUND = {0: "8fce72", 1: "6fb757", 2: "f0dfae", 3: "e6c79c", 4: "a9a49c", 5: "f3f6fb", 6: "4ba3e3", 7: "4ba3e3", 8: "a2d97f", 9: "7cc163",
          10: "b9ad97", 11: "b7b2aa", 12: "eac760", 13: "b98560"}
ROAD = {"motorway": ("ffd23f", "a87a12"), "trail": ("c9a577", "94764f")}
WIDER = {"motorway": 1.0, "avenue": 1.05, "street": 1.15, "lane": 1.35, "trail": 1.6}


def rgb(h):
    return tuple(int(h[i : i + 2], 16) for i in (0, 2, 4))


def shade(c, f):
    return tuple(max(0, min(255, round(v * f))) for v in c)


def main():
    plan, H, M = load()
    k = SIZE / plan["extent"]
    q = lambda x, z: (x * k, z * k)
    # the land: colours, then hill shading from the north-west and a soft shore
    lut = np.array([rgb(GROUND[m]) for m in range(14)], np.uint8)
    land = Image.fromarray(lut[M]).resize((SIZE, SIZE), Image.BICUBIC).filter(ImageFilter.GaussianBlur(2.5))
    wet = Image.fromarray((((M == 6) | (M == 7) | (H < 0)) * 255).astype(np.uint8)).resize((SIZE, SIZE), Image.BICUBIC).filter(ImageFilter.GaussianBlur(4))
    wet = wet.point(lambda v: 255 if v > 127 else 0)
    Hs = np.asarray(Image.fromarray(blur(H, 1.2).astype(np.float32), "F").resize((SIZE, SIZE), Image.BICUBIC))
    gz, gx = np.gradient(Hs, 1 / k)
    light = np.clip(1 + (gx + gz) * -0.42, 0.62, 1.16)  # north-west slopes lit
    a = np.asarray(land).astype(np.float32) * light[..., None]
    img = Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))
    deep = Image.new("RGB", img.size, rgb("4ba3e3"))
    shallow = wet.filter(ImageFilter.GaussianBlur(16))
    sea = Image.composite(deep, Image.new("RGB", img.size, rgb("8ed0f5")), shallow.point(lambda v: max(0, min(255, (v - 128) * 2))))
    img.paste(sea, (0, 0), wet)
    d = ImageDraw.Draw(img)
    rim = wet.filter(ImageFilter.FIND_EDGES).filter(ImageFilter.MaxFilter(3))
    img.paste(Image.new("RGB", img.size, rgb("3a7fb8")), (0, 0), rim)

    sc = open(os.path.join(WORLD, "Scenery.luau"), encoding="utf-8").read()
    get = lambda key: json.loads(re.search(key + r" = H:JSONDecode\(\[==\[(.*?)\]==\]\)", sc, re.S).group(1))
    props, sites = get("props"), get("sites")
    for b in plan["plazas"] + plan["squares"]:
        c = b.get("c") or b["p"]
        d.polygon([q(c[i], c[i + 1]) for i in range(0, len(c), 2)], fill=rgb("d9d4cb"))
    for p in props:  # hedges under the roads
        if p["a"] == "Street_Hedge":
            x, y = q(p["p"][0], p["p"][2])
            t = math.radians(p["r"])
            dx, dy = math.cos(t) * 5 * k * p["s"], -math.sin(t) * 5 * k * p["s"]
            d.line([(x - dx, y - dy), (x + dx, y + dy)], fill=rgb("4f8f42"), width=3)

    # roads: every casing first, then the surfaces, small roads under big ones
    order = {"trail": 0, "alley": 1, "lane": 2, "cobble": 3, "quay": 3, "street": 4, "avenue": 5, "motorway": 6}
    roads = sorted(plan["roads"], key=lambda r: order.get(r["k"], 3))
    def lay(r, colour, extra):
        w = r["w"] * WIDER.get(r["k"], 1.2) * k + extra
        pts = [q(r["p"][i], r["p"][i + 2]) for i in range(0, len(r["p"]), 3)]
        d.line(pts, fill=colour, width=max(2, round(w)), joint="curve")
        for x, y in (pts[0], pts[-1]):
            d.ellipse([x - w / 2, y - w / 2, x + w / 2, y + w / 2], fill=colour)
    for r in roads:
        lay(r, rgb(ROAD.get(r["k"], ("", "8d8a86"))[1]), 5)
    for r in roads:
        lay(r, rgb(ROAD.get(r["k"], ("fffdf6", ""))[0]), 0)

    def block(pts, colour, tall):
        """A footprint with a drop shadow the longer the taller, a dark edge and a lit roof."""
        s = min(16, 2.5 + tall * 0.055)
        d.polygon([(x + s, y + s) for x, y in pts], fill=(70, 74, 92))
        d.polygon(pts, fill=colour, outline=shade(colour, 0.55), width=2)

    for b in plan["buildings"]:
        c = b["c"]
        r, g, bl = rgb(b["col"])
        block([q(c[i], c[i + 1]) for i in range(0, len(c), 2)], (r, g, bl), b["h"])
    for s in sites:
        if "yard" in s:
            x, _, z, yaw, w, ln = s["yard"]
        else:
            x, z, yaw, w, ln = *s["at"], 0, 24, 24
        t = math.radians(yaw)
        pts = []
        for sa, sb in ((1, 1), (1, -1), (-1, -1), (-1, 1)):
            pts.append((x + math.cos(t) * w / 2 * sa + math.sin(t) * ln / 2 * sb, z - math.sin(t) * w / 2 * sa + math.cos(t) * ln / 2 * sb))
        d.polygon([q(*p) for p in pts], fill=rgb("e3d8bd"), outline=rgb("9d8f6d"))
    roof = {"Mountain_Cabin": ("2f8f5b", 17), "Mountain_Lodge": ("2f8f5b", 26), "Docks_Warehouse": ("d0503f", 36), "Hub_Garage": ("d0503f", 34), "Docks_FishMarket": ("3b82d0", 28),
            "OldTown_Shop": ("c4694f", 17), "Site_Portacabin": ("e8e4da", 16), "OldTown_Church": ("7d86a3", 26), "Suburbs_School": ("c4694f", 40), "Alp_HayHut": ("6b4630", 14),
            "Docks_Lighthouse": ("e8443a", 18), "House_A": ("a65b43", 19), "House_B": ("5b7fb0", 17), "House_C": ("a65b43", 24), "House_D": ("c98a4b", 17), "House_E": ("7d86a3", 22)}
    for p in props:
        x, y = q(p["p"][0], p["p"][2])
        a, s = p["a"], p["s"]
        if a in roof:
            c, w = roof[a]
            t, h = math.radians(p["r"]), w * s * k / 2
            pts = [(x + math.cos(t) * h * sa + math.sin(t) * h * 0.8 * sb, y - math.sin(t) * h * sa + math.cos(t) * h * 0.8 * sb) for sa, sb in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
            block(pts, rgb(c), 12)
            continue
        if a in ("Mountain_Pine", "Alp_SnowPine", "Street_Tree"):
            r = {"Mountain_Pine": 3.3, "Alp_SnowPine": 3.6, "Street_Tree": 5.2}[a] * s * k
            c = rgb({"Mountain_Pine": "3f8a4c", "Alp_SnowPine": "5f9f7c", "Street_Tree": "57a848"}[a])
        elif a.startswith("Alp_Spire"):
            r, c = 19 * s * k, rgb("9c9a9b")
        elif a in ("Mountain_RockLarge", "Mountain_Boulder"):
            r, c = 4 * s * k, rgb("8f8c88")
        elif a == "Alp_Igloo":
            r, c = 5.5 * s * k, rgb("ffffff")
        elif a == "Alp_Cactus":
            r, c = 2.6 * s * k, rgb("3f8a4c")
        elif a == "Alp_Arch":
            r, c = 9 * s * k, rgb("b9623a")
        else:
            continue
        o = max(1, r * 0.35)
        d.ellipse([x - r + o, y - r + o, x + r + o, y + r + o], fill=shade(c, 0.6))
        d.ellipse([x - r, y - r, x + r, y + r], fill=c)
        d.ellipse([x - r * 0.75, y - r * 0.75, x + r * 0.1, y + r * 0.1], fill=shade(c, 1.22))

    for f in glob.glob(os.path.join(WORLD, "*Landmarks.luau")):  # set pieces, from their collision boxes
        name = os.path.basename(f)[:-14]
        m = re.search(r"boxes = \{(.*?)\n\t\}", open(f, encoding="utf-8").read(), re.S)
        boxes = [[float(v) for v in t.split(",")] for t in re.findall(r"\{([-\d., e]+)\}", m.group(1))]
        for x, y, z, w, h, ln, fx, _, fz in sorted(boxes, key=lambda b: b[1] + b[4] / 2):
            t = math.hypot(fx, fz) or 1
            fx, fz = fx / t, fz / t
            pts = [q(x + fx * ln / 2 * sa - fz * w / 2 * sb, z + fz * ln / 2 * sa + fx * w / 2 * sb) for sa, sb in ((1, 1), (1, -1), (-1, -1), (-1, 1))]
            colour = rgb("5a9a4a" if name == "Attractions" and 5.3 < h < 5.7 else {"Peaks": "b8b6b0", "Attractions": "ef8354"}.get(name, "98a2bd"))
            pad = h == 6 and min(w, ln) > 16
            if pad:
                d.polygon(pts, fill=rgb("8b8f99" if name == "Airfield" and w < 60 else "d9d4cb"))
            elif min(w, ln) > 1.4:
                d.polygon(pts, fill=colour, outline=shade(colour, 0.6))
    img = ImageEnhance.Color(img).enhance(1.08)
    os.makedirs(OUT, exist_ok=True)
    img.resize((1024, 1024), Image.LANCZOS).save(os.path.join(OUT, "map_all.png"))
    for col in range(SPLIT):
        for row in range(SPLIT):
            img.crop((col * TILE, row * TILE, (col + 1) * TILE, (row + 1) * TILE)).save(os.path.join(OUT, f"map_{col}_{row}.png"))
    print("map pictures in", OUT)


if __name__ == "__main__":
    main()
