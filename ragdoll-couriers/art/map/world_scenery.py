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
CAPS = {"Mountain_Pine": 7000, "Street_Tree": 3200, "Street_Hedge": 4500, "Street_Fence": 1800, "Street_Bush": 1800}
FIELDS = os.path.join(ROOT, "art", "export", "world_fields.npz")  # world_export.landscape: fields, crops, ponds
HOUSES = ("House_A", "House_B", "House_C", "House_D", "House_E")  # whole map; about 3.3M triangles at most, streamed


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


def blur(a, sigma):
    r = int(sigma * 3)
    k = np.exp(-np.arange(-r, r + 1) ** 2 / (2 * sigma * sigma))
    k /= k.sum()
    pad = np.pad(a, r, mode="edge")
    rows = np.array([np.convolve(row, k, mode="valid") for row in pad])
    return np.array([np.convolve(col, k, mode="valid") for col in rows.T]).T


def farm_props(plan, H, M, gx, gz, slope, rng, free, take, put, cell):
    """Farmsteads by the lanes, orchards in rows, hedgerows and fences along the field edges, reeds round the ponds,
    rock tors on the crests and scrub along the forest edges. Fields are then closed to the meadow trees."""
    data = np.load(FIELDS)
    ids = data["ids"].astype(int)
    crop = dict(zip(data["crop_ids"].tolist(), data["crop_names"].tolist()))
    angle = dict(zip(data["crop_ids"].tolist(), data["angles"].tolist()))
    n = ids.shape[0]
    jj, ii = np.mgrid[0:n, 0:n]
    cx = {f: float(ii[ids == f].mean()) * cell for f in crop}
    cz = {f: float(jj[ids == f].mean()) * cell for f in crop}

    # farmsteads: a house facing the nearest lane, a barn beside it
    lanes = np.array([(r["p"][k], r["p"][k + 2]) for r in plan["roads"] if r["k"] in ("street", "lane", "trail", "avenue")
                      for k in range(0, len(r["p"]), 3)])
    farms = 0
    for f in sorted(crop, key=lambda _: rng.random()):
        if farms >= 22 or crop[f] == "orchard":
            continue
        cells = np.argwhere(ids == f)
        d2 = ((lanes[None, :, 0] - cells[:, 1, None] * cell) ** 2 + (lanes[None, :, 1] - cells[:, 0, None] * cell) ** 2).min(1)
        k = int(np.argmin(np.where(d2 > 34**2, d2, 1e12)))
        if d2[k] > 110**2:
            continue
        x, z = cells[k][1] * cell, cells[k][0] * cell
        lx, lz = lanes[((lanes[:, 0] - x) ** 2 + (lanes[:, 1] - z) ** 2).argmin()]
        fx, fz = (lx - x) / math.hypot(lx - x, lz - z), (lz - z) / math.hypot(lx - x, lz - z)
        bx, bz = x - fz * 28, z + fx * 28  # the barn alongside, set back from the lane
        if not (free(x, z, 14) and free(bx, bz, 12)) or slope[cells[k][0], cells[k][1]] > 0.08:
            continue
        put(rng.choice(HOUSES), x, z, 1.0, r=round(math.degrees(math.atan2(-fx, -fz))) % 360, sink=0.2)
        put("Mountain_Cabin", bx, bz, 1.15, r=round(math.degrees(math.atan2(-fz, fx))) % 360, sink=0.2)
        take(x, z, 14)
        take(bx, bz, 12)
        farms += 1

    border = (ids > 0) & ((ids != np.roll(ids, 1, 0)) | (ids != np.roll(ids, 1, 1)) | (ids != np.roll(ids, -1, 0)) | (ids != np.roll(ids, -1, 1)))
    # orchards: trees on a grid square to the field's rows
    for f, c in crop.items():
        if c != "orchard":
            continue
        t = math.radians(angle[f])
        nodes = set()
        for j, i in np.argwhere((ids == f) & ~border):
            x, z = i * cell, j * cell
            u, v = round((x * math.cos(t) + z * math.sin(t)) / 18), round((-x * math.sin(t) + z * math.cos(t)) / 18)
            nodes.add((u, v))
        for u, v in nodes:
            x, z = (u * math.cos(t) - v * math.sin(t)) * 18, (u * math.sin(t) + v * math.cos(t)) * 18
            i, j = round(x / cell), round(z / cell)
            if 0 <= i < n and 0 <= j < n and ids[j, i] == f and not border[j, i] and free(x, z, 3):
                put("Street_Tree", x, z, 0.8 + 0.25 * rng.random())
                take(x, z, 3)

    # field edges: each pair of fields gets a hedge, a fence or nothing; the edge runs square to the line between them
    style = {}
    for j, i in np.argwhere(border):
        a = ids[j, i]
        b = next((ids[j + dj, i + di] for dj, di in ((0, 1), (1, 0), (0, -1), (-1, 0)) if 0 <= j + dj < n and 0 <= i + di < n
                  and ids[j + dj, i + di] != a), None)
        if b is None or (b and b < a):
            continue  # one side of each shared edge only; field-to-wild edges are always drawn
        key = (a, b)
        if key not in style:
            style[key] = rng.choices(("hedge", "fence", "open"), (0.55, 0.25, 0.2))[0] if b else rng.choices(("hedge", "fence"), (0.7, 0.3))[0]
        if style[key] == "open":
            continue
        x, z = i * cell, j * cell
        dx, dz = (cx[b] - cx[a], cz[b] - cz[a]) if b else (gx[j, i] + 1e-6, gz[j, i])
        if b == 0:
            near = [(dj, di) for dj in (-1, 0, 1) for di in (-1, 0, 1) if 0 <= j + dj < n and 0 <= i + di < n and ids[j + dj, i + di] == 0]
            dx, dz = sum(di for _, di in near), sum(dj for dj, _ in near)
        tx, tz = -dz, dx
        yaw = math.degrees(math.atan2(-tz, tx)) if (tx or tz) else 0
        if not free(x, z, 3):
            continue
        if style[key] == "hedge":
            put("Street_Hedge", x, z, 1.0, r=round(yaw) % 360, sink=0.15)
            if rng.random() < 0.08:
                put("Street_Tree", x + rng.uniform(-2, 2), z + rng.uniform(-2, 2), 1.2 + 0.6 * rng.random())
        else:
            put("Street_Fence", x, z, 1.0, r=round(yaw + 90) % 360, sink=0.1)
        take(x, z, 3)

    # the fields are closed to the meadow trees and rocks from here on
    for j, i in np.argwhere(ids > 0):
        take(i * cell, j * cell, cell / 2)

    # ponds: reeds (bushes) and a tree or two round the rim
    for x, z, r, level in data["ponds"].tolist():
        for k in range(int(2 * math.pi * (r + 6) / 9)):
            a = k * 9 / (r + 6)
            px, pz = x + math.cos(a) * (r + 5), z + math.sin(a) * (r + 5)
            if rng.random() < 0.45 and free(px, pz, 2):
                put("Street_Bush", px, pz, 0.9 + 0.5 * rng.random(), sink=0.3)
                take(px, pz, 2)
        for _ in range(2):
            a = rng.uniform(0, 2 * math.pi)
            px, pz = x + math.cos(a) * (r + 16), z + math.sin(a) * (r + 16)
            if free(px, pz, 4):
                put("Street_Tree", px, pz, 1.3 + 0.5 * rng.random())
                take(px, pz, 4)

    # tors: a knot of big rocks on a crest
    crest = (H - blur(H, 4)) > 3.5
    tors = []
    for j, i in sorted(map(tuple, np.argwhere(crest & np.isin(M, (0, 3, 8, 9)) & (slope < 0.45))), key=lambda _: rng.random()):
        x, z = i * cell, j * cell
        if len(tors) >= 45 or not free(x, z, 14) or any(math.dist((x, z), t) < 300 for t in tors):
            continue
        for _ in range(rng.randint(3, 6)):
            px, pz = x + rng.uniform(-11, 11), z + rng.uniform(-11, 11)
            put(rng.choice(("Mountain_RockLarge", "Mountain_RockLarge", "Mountain_Boulder")), px, pz, 0.6 + 0.9 * rng.random(), sink=0.25)
        take(x, z, 16)
        tors.append((x, z))
    print(f"farms {farms}, field edges {len(style)}, tors {len(tors)}, ponds {len(data['ponds'])}")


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
        props.append(dict(a=asset, p=[round(float(x), 2), round(float(height(x, z) - sink * s), 2), round(float(z), 2)],
                          r=int(r) if r is not None else rng.randrange(360), s=round(float(s), 2)))

    farm_props(plan, H, M, gx, gz, slope, rng, free, take, put, cell)

    # huts: a few, alone, on level meadow in view of a road but not on it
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
            if m == 1 and not (M[max(0, j - 1) : j + 2, max(0, i - 1) : i + 2] == 1).all() and rng.random() < 0.3 and free(x, z, 3):
                put("Street_Bush", x, z, 0.9 + 0.6 * rng.random(), sink=0.3)  # scrub along the forest edge
                take(x, z, 3)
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
