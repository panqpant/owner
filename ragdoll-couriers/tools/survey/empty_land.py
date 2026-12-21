"""Where the built world is empty: decodes src/map/World (Plan + Terrain1-6) and paints a top-down map.

python tools/survey/empty_land.py [out.png]   (run from ragdoll-couriers/)
Red: dry land with nothing (road, building, plaza, prop, landmark) within REACH studs. Prints the share per district.
"""
import json, re, sys
import numpy as np
from PIL import Image, ImageDraw

W = "src/map/World"
REACH = 60  # a spot this far from anything made reads as empty from a vehicle
ALPHA = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
LUT = {c: i for i, c in enumerate(ALPHA)}

plan = json.loads(re.search(r"\[==\[(.*)\]==\]", open(f"{W}/Plan.luau", encoding="utf-8").read(), re.S).group(1))
rows = []
for k in range(1, 7):
    rows += re.findall(r'"([^"]+)"', open(f"{W}/Terrain{k}.luau", encoding="utf-8").read())
n, cell, ext = plan["n"], plan["cell"], plan["extent"]
v = np.array([[LUT[r[i]] * 4096 + LUT[r[i + 1]] * 64 + LUT[r[i + 2]] for i in range(0, len(r), 3)] for r in rows])
H, mat = (v // 16) / 2 - 100, v % 16
water = (mat == 6) | (mat == 7)  # seabed / riverbed
land = ~water & (H > 1)

S = 2  # survey pixel = 2 cells = 16 studs
img = Image.new("L", (ext // (cell * S) + 1,) * 2, 0)
d = ImageDraw.Draw(img)
px = lambda x, z: (x / (cell * S), z / (cell * S))
for r in plan["roads"]:
    p = r["p"]
    d.line([px(p[i], p[i + 2]) for i in range(0, len(p), 3)], fill=255, width=max(1, int((r["w"] + 20) / (cell * S))))
for key in ("buildings", "plazas", "squares"):
    for b in plan[key]:
        c = b.get("c") or b["p"]
        d.polygon([px(c[i], c[i + 1]) for i in range(0, len(c), 2)], fill=255)
for l in plan["landmarks"]:
    x, _, z = l["p"]
    r = l["r"] / (cell * S)
    d.ellipse([px(x, z)[0] - r, px(x, z)[1] - r, px(x, z)[0] + r, px(x, z)[1] + r], fill=255)
import glob, math  # set pieces' collision boxes (World/*Landmarks.luau): {x, y, z, width, height, length, facing x, y, z}
for f in glob.glob(f"{W}/*Landmarks.luau"):
    boxes = re.search(r"boxes = \{(.*?)\n\t\}", open(f, encoding="utf-8").read(), re.S)
    for b in re.findall(r"\{([-\d., e]+)\}", boxes.group(1)) if boxes else []:
        x, _, z, w, _, ln, fx, _, fz = map(float, b.split(","))
        n = math.hypot(fx, fz) or 1
        fx, fz = fx / n, fz / n
        d.polygon([px(x + fx * ln / 2 * sa - fz * w / 2 * sb, z + fz * ln / 2 * sa + fx * w / 2 * sb) for sa, sb in ((1, 1), (1, -1), (-1, -1), (-1, 1))], fill=255)
made = np.asarray(img) > 0
try:  # street props (only the districts in WorldStreets)
    ws = open("src/shared/WorldStreets.luau", encoding="utf-8").read()
    for x, z in re.findall(r"Vector3\.new\(([-\d.]+),\s*[-\d.]+,\s*([-\d.]+)\)", ws):
        i, j = int(float(x) / (cell * S)), int(float(z) / (cell * S))
        if 0 <= i < made.shape[1] and 0 <= j < made.shape[0]:
            made[j, i] = True
except FileNotFoundError:
    pass

# the open land's scenery and rural sites (art/map/world_scenery.py)
sc = open(f"{W}/Scenery.luau", encoding="utf-8").read()
for key in ("props", "sites"):
    for o in json.loads(re.search(key + r" = H:JSONDecode\(\[==\[(.*?)\]==\]\)", sc, re.S).group(1)):
        x, z = (o["p"][0], o["p"][2]) if key == "props" else o["at"]
        i, j = int(x / (cell * S)), int(z / (cell * S))
        if 0 <= i < made.shape[1] and 0 <= j < made.shape[0]:
            made[j, i] = True

from PIL import ImageFilter
k = 2 * round(REACH / (cell * S)) + 1  # square reach: close enough for a survey
far = np.asarray(Image.fromarray((made * 255).astype(np.uint8)).filter(ImageFilter.MaxFilter(k))) == 0
landS = land[::S, ::S][: made.shape[0], : made.shape[1]]
waterS = water[::S, ::S][: made.shape[0], : made.shape[1]]
empty = landS & far
print(f"dry land {landS.mean() * 100:.0f}% of the map; {empty.sum() / landS.sum() * 100:.0f}% of it is empty (> {REACH} studs from anything)")

# share per district: each land pixel belongs to the sheet of its nearest building
bx = np.array([np.mean(b["c"][0::2]) for b in plan["buildings"]])
bz = np.array([np.mean(b["c"][1::2]) for b in plan["buildings"]])
bs = np.array([b["s"] for b in plan["buildings"]])
jj, ii = np.nonzero(landS)
xs, zs = ii * cell * S, jj * cell * S
own = np.empty(len(xs), dtype=object)
for k in range(0, len(xs), 20000):
    dd = (xs[k:k + 20000, None] - bx) ** 2 + (zs[k:k + 20000, None] - bz) ** 2
    near = dd.argmin(1)
    own[k:k + 20000] = np.where(dd.min(1) < 900 ** 2, bs[near], "countryside (no town)")
e = empty[jj, ii]
for s in sorted(set(own)):
    m = own == s
    print(f"  {s:24s} land {m.sum() * (cell * S) ** 2 / 1e6:5.2f} M sq studs, empty {e[m].mean() * 100:3.0f}%")

rgb = np.zeros(made.shape + (3,), np.uint8)
rgb[landS] = (120, 176, 100)
rgb[waterS] = (70, 130, 200)
rgb[(H[::S, ::S][: made.shape[0], : made.shape[1]] <= 1) & ~waterS] = (40, 80, 150)
rgb[empty] = (220, 70, 60)
rgb[made] = (235, 232, 225)
Image.fromarray(rgb).resize((made.shape[1] * 3, made.shape[0] * 3), Image.NEAREST).save(sys.argv[1] if len(sys.argv) > 1 else "empty_land.png")
