"""The open land's scenery (vault/Plans/Landscape Plan.md): pine stands with clearings, copses in the meadows,
rocks on the slopes and a few lone huts. Kit assets only; WorldBuilder places them.

python art/map/world_scenery.py   (from ragdoll-couriers/, after world_export.py)
Writes src/map/World/Scenery.luau: {centres, props = {a = asset, p = position, r = yaw, s = scale}}.
"""
import json
import math
import os
import random
import re

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WORLD = os.path.join(ROOT, "src", "map", "World")
OUT = os.path.join(WORLD, "Scenery.luau")
LAYOUT = os.path.join(ROOT, "src", "map", "Layout.luau")
ALPHA = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/"
GRID = 4  # studs per occupancy pixel
STEP = 12  # studs between tree candidates (jittered)
CAPS = {"Mountain_Pine": 7000, "Street_Tree": 2500}  # whole map; about 3.3M triangles at most, streamed


def load():
    with open(os.path.join(WORLD, "Plan.luau"), encoding="utf-8") as f:
        plan = json.loads(re.search(r"\[==\[(.*)\]==\]", f.read(), re.S).group(1))
    look = {c: i for i, c in enumerate(ALPHA)}
    rows = []
    for k in range(1, 7):
        with open(os.path.join(WORLD, f"Terrain{k}.luau"), encoding="utf-8") as f:
            rows += re.findall(r'"([^"]+)"', f.read())
    v = np.array([[look[r[i]] * 4096 + look[r[i + 1]] * 64 + look[r[i + 2]] for i in range(0, len(r), 3)] for r in rows])
    return plan, (v // 16) / 2 - 100, v % 16


def occupancy(plan, M, cell):
    """True where nothing may stand: roads and their verges, buildings, plazas, set pieces, water."""
    n = plan["extent"] // GRID
    im = Image.new("L", (n, n), 0)
    d = ImageDraw.Draw(im)
    g = lambda x, z: (x / GRID, z / GRID)
    for r in plan["roads"]:
        p = r["p"]
        d.line([g(p[i], p[i + 2]) for i in range(0, len(p), 3)], fill=255, width=round((r["w"] + 28) / GRID))
    for key, pad in (("buildings", 8), ("plazas", 4), ("squares", 6)):
        for b in plan[key]:
            c = b.get("c") or b["p"]
            pts = [g(c[i], c[i + 1]) for i in range(0, len(c), 2)]
            d.polygon(pts, fill=255)
            d.line(pts + pts[:1], fill=255, width=round(2 * pad / GRID))
    for l in plan["landmarks"]:
        x, _, z = l["p"]
        rr = (l["r"] + 12) / GRID
        d.ellipse([x / GRID - rr, z / GRID - rr, x / GRID + rr, z / GRID + rr], fill=255)
    wet = Image.fromarray(((M == 6) | (M == 7)).astype(np.uint8) * 255).resize((n, n), Image.NEAREST)
    wet = wet.filter(ImageFilter.MaxFilter(5))  # 8 studs back from the water
    return (np.asarray(im) > 0) | (np.asarray(wet) > 0)


def noise(n, wavelength, extent, seed):
    k = max(2, int(extent / wavelength) + 2)
    a = np.random.default_rng(seed).random((k, k)).astype(np.float32)
    return np.asarray(Image.fromarray(a, "F").resize((n, n), Image.BICUBIC)) * 2 - 1


def main():
    plan, H, M = load()
    n, cell, extent = plan["n"], plan["cell"], plan["extent"]
    occ = occupancy(plan, M, cell)
    gz, gx = np.gradient(H, cell)
    slope = np.hypot(gx, gz)
    clearing = noise(n, 260, extent, 61)  # holes in the forests
    copse = noise(n, 340, extent, 62)  # where the meadows get a stand of trees
    rng = random.Random(17)

    def height(x, z):
        fx, fz = min(max(x / cell, 0), n - 1.001), min(max(z / cell, 0), n - 1.001)
        i, j = int(fx), int(fz)
        tx, tz = fx - i, fz - j
        return (H[j, i] * (1 - tx) + H[j, i + 1] * tx) * (1 - tz) + (H[j + 1, i] * (1 - tx) + H[j + 1, i + 1] * tx) * tz

    def free(x, z, r):
        i0, i1 = int((x - r) / GRID), int((x + r) / GRID) + 1
        j0, j1 = int((z - r) / GRID), int((z + r) / GRID) + 1
        if i0 < 0 or j0 < 0 or i1 >= occ.shape[1] or j1 >= occ.shape[0]:
            return False
        return not occ[j0:j1, i0:i1].any()

    def take(x, z, r):
        occ[int((z - r) / GRID) : int((z + r) / GRID) + 1, int((x - r) / GRID) : int((x + r) / GRID) + 1] = True

    props, count = [], {}

    def put(asset, x, z, s, r=None, sink=0.6):
        if count.get(asset, 0) >= CAPS.get(asset, 10**9):
            return
        count[asset] = count.get(asset, 0) + 1
        props.append(dict(a=asset, p=[round(x, 2), round(height(x, z) - sink * s, 2), round(z, 2)],
                          r=r if r is not None else rng.randrange(360), s=round(s, 2)))

    # huts first: a few, alone, on level meadow in view of a road but not on it
    huts = []
    cands = [(rng.uniform(0, extent), rng.uniform(0, extent)) for _ in range(40000)]
    for x, z in cands:
        if len(huts) >= 30:
            break
        i, j = int(x / cell), int(z / cell)
        if M[j, i] not in (0, 8, 9) or slope[max(0, j - 2) : j + 3, max(0, i - 2) : i + 3].max() > 0.07:
            continue
        if not free(x, z, 26) or free(x, z, 160) or any(math.dist((x, z), h) < 350 for h in huts):
            continue  # free(x, z, 160) true = no road within 160: too far out to be seen
        down = math.degrees(math.atan2(-gx[j, i], -gz[j, i])) if slope[j, i] > 1e-3 else rng.randrange(360)
        put("Mountain_Cabin", x, z, 1.0, r=round(down) % 360, sink=0.3)
        take(x, z, 20)
        huts.append((x, z))

    quay_lamps = []
    for z0 in np.arange(STEP / 2, extent, STEP):
        for x0 in np.arange(STEP / 2, extent, STEP):
            x, z = x0 + rng.uniform(-STEP * 0.4, STEP * 0.4), z0 + rng.uniform(-STEP * 0.4, STEP * 0.4)
            i, j = int(x / cell), int(z / cell)
            if not (0 <= i < n and 0 <= j < n):
                continue
            m, s_, h = M[j, i], slope[j, i], H[j, i]
            if m == 10:  # river shore: stones at the water, now and then a tree on the bank above
                if rng.random() < 0.05 and free(x, z, 3):
                    put("Mountain_RockSmall", x, z, 0.6 + 0.8 * rng.random(), sink=0.3)
                    take(x, z, 3)
                elif rng.random() < 0.04:
                    up = (gx[j, i], gz[j, i])
                    k = 14 / max(math.hypot(*up), 1e-3)
                    tx, tz = x + up[0] * k, z + up[1] * k
                    if free(tx, tz, 4):
                        put("Street_Tree", tx, tz, 1.2 + 0.5 * rng.random())
                        take(tx, tz, 4)
                continue
            if m == 11:  # town quays: lamps along the edge, a bench between
                if not any(math.dist((x, z), q) < 36 for q in quay_lamps) and free(x, z, 2):
                    water = round(math.degrees(math.atan2(-gx[j, i], -gz[j, i])))
                    put("Street_Lamp" if len(quay_lamps) % 3 else "Street_Bench", x, z, 1.0, r=water, sink=0)
                    take(x, z, 2)
                    quay_lamps.append((x, z))
                continue
            if s_ > 0.6 or m in (2, 3, 5, 6, 7):
                continue
            if m == 1:  # the forest areas: dense, with clearings
                p = 0.0 if clearing[j, i] < -0.1 else 0.4 * min(1, (clearing[j, i] + 0.1) * 2.5)  # belts with open glades, not a wall
            elif m == 4:  # rock slopes below the snow: a scatter of pines
                p = 0.07 if h < 300 else 0
            else:  # meadows: copses, and the odd lone tree
                p = 0.42 if copse[j, i] > 0.62 else 0.004
            if rng.random() < p and free(x, z, 3):
                pine = m in (1, 4) or h > 45 or rng.random() < 0.35
                if pine:
                    put("Mountain_Pine", x, z, 1.6 + 1.4 * rng.random() ** 0.8)
                else:
                    put("Street_Tree", x, z, 1.1 + 0.5 * rng.random())
                take(x, z, 2)
            elif 0.2 < s_ < 0.6 and rng.random() < 0.02 and free(x, z, 4):
                put(rng.choice(("Mountain_RockSmall", "Mountain_RockLarge")), x, z, 0.8 + 1.4 * rng.random(), sink=0.25)
                take(x, z, 3)
            elif m in (0, 8, 9) and rng.random() < 0.0012 and free(x, z, 6):
                put("Mountain_Boulder", x, z, 0.9 + 0.8 * rng.random(), sink=0.3)
                take(x, z, 5)

    with open(LAYOUT, encoding="utf-8") as f:
        text = f.read()
    assets = json.loads(text[text.index("[==[") + 4 : text.index("]==]")])["assets"]
    centres = {a: assets[a]["centre"] for a in count}
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("-- Generated by art/map/world_scenery.py. Do not edit by hand.\n")
        f.write("-- The open land's scenery in world-local studs: kit asset, position, yaw, scale.\n")
        f.write("local H = game:GetService(\"HttpService\")\nreturn {\n")
        f.write(f"\tcentres = H:JSONDecode([==[{json.dumps(centres, separators=(',', ':'))}]==]),\n")
        f.write(f"\tprops = H:JSONDecode([==[{json.dumps(props, separators=(',', ':'))}]==]),\n}}\n")
    print("scenery:", dict(sorted(count.items())), "total", len(props))


if __name__ == "__main__":
    main()
