"""The open land's scenery (vault/Plans/Landscape Plan.md): pine stands with clearings, copses in the meadows,
rocks on the slopes and a few lone huts. Kit assets only; WorldBuilder places them.

python art/map/world_scenery.py   (from ragdoll-couriers/, after world_export.py)
Writes src/map/World/Scenery.luau: {centres, props = {a = asset, p = position, r = yaw, s = scale}, sites = the rural
businesses and farms with addresses: {n = name, w = job-board word, door, drive, yard?, sign}}.
"""
import collections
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
CAPS = {"Mountain_Pine": 7000, "Street_Tree": 3200, "Street_Hedge": 6000, "Street_Bush": 1800}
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


def farm_props(plan, H, M, gx, gz, slope, rng, free, take, put, cell, sites, height):
    segs = np.array([(*r["p"][k : k + 3], *r["p"][k + 3 : k + 6], r["w"] / 2) for r in plan["roads"] if r["k"] != "motorway"
                     for k in range(0, len(r["p"]) - 3, 3)])  # no farm gate opens onto the motorway

    def nearest_road(x, z):
        """The nearest point on any road's middle line (x, y, z), and that road's half width."""
        a, b = segs[:, 0:3], segs[:, 3:6]
        d = b - a
        t = np.clip(((x - a[:, 0]) * d[:, 0] + (z - a[:, 2]) * d[:, 2]) / np.maximum(d[:, 0] ** 2 + d[:, 2] ** 2, 1e-9), 0, 1)
        q = a + d * t[:, None]
        k = int(np.argmin(np.hypot(q[:, 0] - x, q[:, 2] - z) - segs[:, 6]))  # nearest edge, so a wide road wins over a lane behind it
        return tuple(q[k]), segs[k, 6]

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
    lanes = np.array([(r["p"][k], r["p"][k + 2], r["p"][k + 1], r["w"] / 2) for r in plan["roads"]
                      if r["k"] in ("street", "lane", "trail", "avenue") for k in range(0, len(r["p"]), 3)])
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
        lx, lz = lanes[((lanes[:, 0] - x) ** 2 + (lanes[:, 1] - z) ** 2).argmin()][:2]
        fx, fz = (lx - x) / math.hypot(lx - x, lz - z), (lz - z) / math.hypot(lx - x, lz - z)
        bx, bz = x - fz * 28, z + fx * 28  # the barn alongside, set back from the lane
        if not (free(x, z, 14) and free(bx, bz, 12)) or slope[cells[k][0], cells[k][1]] > 0.08:
            continue
        put(rng.choice(HOUSES), x, z, 1.0, r=round(math.degrees(math.atan2(-fx, -fz))) % 360, sink=0.2)
        put("Mountain_Cabin", bx, bz, 1.15, r=round(math.degrees(math.atan2(-fz, fx))) % 360, sink=0.2)
        take(x, z, 14)
        take(bx, bz, 12)
        # the farm's address: a gravel drive from the nearest road's edge to the front door, its name on a board there
        front = height(x + fx * 12, z + fz * 12) + 0.6
        (qx, ly, qz), hw = nearest_road(x + fx * 9, z + fz * 9)
        ux, uz = x + fx * 9 - qx, z + fz * 9 - qz
        ul = math.hypot(ux, uz) or 1
        ux, uz = ux / ul, uz / ul  # from the road towards the house
        edge = (qx + ux * hw, qz + uz * hw)
        sgx, sgz = qx + ux * (hw + 16) - uz * 9, qz + uz * (hw + 16) + ux * 9
        if not free(sgx, sgz, 1.5):
            sgx, sgz = sgx + uz * 18, sgz - ux * 18
        for k in range(0, int(ul), 4):  # keep the hedges and trees off the drive
            take(edge[0] + ux * k, edge[1] + uz * k, 5)
        sites.append(dict(n=f"{FARM_NAMES[farms % len(FARM_NAMES)]} Farm", w="Farm", at=[round(x, 1), round(z, 1)],
                          door=[round(x + fx * 12, 2), round(front, 2), round(z + fz * 12, 2)],
                          drive=drive(height, edge[0], ly, edge[1], x + fx * 9, z + fz * 9, front, 8),
                          sign=[round(sgx, 2), round(height(sgx, sgz), 2), round(sgz, 2), round(-ux, 3), round(-uz, 3), "6b8e23"]))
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
            style[key] = rng.choices(("hedge", "open"), (0.75, 0.25))[0] if b else "hedge"  # white fences read as litter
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
        put("Street_Hedge", x, z, 1.4, r=round(yaw) % 360, sink=0.25)  # 14 long on 8-stud cells: overlapping, no gaps
        if rng.random() < 0.08:
            put("Street_Tree", x + rng.uniform(-2, 2), z + rng.uniform(-2, 2), 1.2 + 0.6 * rng.random())
        take(x, z, 3)

    # the fields are closed to the meadow trees and rocks from here on
    for j, i in np.argwhere(ids > 0):
        take(i * cell, j * cell, cell / 2)

    # ponds: reeds (bushes) and a tree or two round the rim
    for x, z, r, level in data["ponds"].tolist():
        for k in range(int(2 * math.pi * (r + 12) / 9)):
            a = k * 9 / (r + 12)
            px, pz = x + math.cos(a) * (r + 11), z + math.sin(a) * (r + 11)  # past the 8 studs kept clear of water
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


# Rural businesses (vault/World/Greybox.md, "Countryside"): kit buildings by the country roads, each with a drive, a
# yard, a lettered sign and a delivery address in the Countryside district. Kind: (job-board word, building, scale,
# sign colour, names, dressing as (asset, across, out from the front, turn, scale)): across is along the building's width
# as you face it from the road, out is towards the road.
SITES = [
    ("Farm Shop", "OldTown_Shop", 1.2, "3f7d3a", ("Hollow Oak Farm Shop", "Bramblecombe Farm Shop", "Goosegate Farm Shop", "Apple Cart Farm Shop"),
     (("OldTown_MarketStall", -9, 6, 0, 1), ("OldTown_MarketStall", 9, 6, 0, 1), ("Docks_Crate", -14, 3, 20, 1), ("Docks_Crate", 14, 3, 70, 1), ("Docks_Crate", 15, 6, 10, 0.8))),
    ("Inn", "Mountain_Lodge", 1.0, "7a3b22", ("The Wobbly Goose", "The Tipsy Tractor", "The Sleepy Badger", "The Lost Parcel"),
     (("Street_Bench", -11, 4, 0, 1), ("Street_Bench", 11, 4, 0, 1), ("Street_FlowerBed", -5, 2, 0, 1), ("Street_FlowerBed", 5, 2, 0, 1), ("Street_Lamp", -17, 8, 0, 1), ("Street_Lamp", 17, 8, 0, 1))),
    ("Garage", "Hub_Garage", 1.0, "c0392b", ("Muddy Boots Motors", "Crankshaft Repairs", "Oilcan Corner Garage"),
     (("Docks_Barrel", -22, 2, 0, 1), ("Docks_Barrel", -23, 5, 0, 1), ("Docks_Barrel", 22, 3, 0, 1), ("Docks_Crate", 23, 7, 30, 1))),
    ("Garden Centre", "Site_Portacabin", 1.2, "2e8b57", ("Thistledown Garden Centre", "Potting Shed Nursery", "Greenfinger Gardens", "Sunflower Nursery"),
     (("Street_FlowerBed", -10, 5, 0, 1), ("Street_FlowerBed", -3, 5, 0, 1), ("Street_FlowerBed", 4, 5, 0, 1), ("Street_FlowerBed", 11, 5, 0, 1),
      ("Street_FlowerBed", -10, 9, 0, 1), ("Street_FlowerBed", 11, 9, 0, 1), ("Street_Bush", -16, 2, 0, 1.2), ("Street_Bush", 17, 2, 0, 1.2), ("Street_Tree", -18, -6, 0, 0.7), ("Street_Tree", 19, -6, 0, 0.7))),
    ("School", "Suburbs_School", 1.0, "2c5aa0", ("Little Ferns Primary", "Meadowbank School"),
     (("Suburbs_Playground", 34, -4, 0, 1), ("Street_Bench", -12, 4, 0, 1), ("Street_BikeRack", 12, 4, 0, 1))),
    ("Chapel", "OldTown_Church", 0.8, "5b4a8a", ("St Bramble's Chapel", "Hilltop Chapel"),
     (("Street_Bench", -8, 4, 0, 1), ("Street_Tree", -14, -4, 0, 1.1), ("Street_Tree", 14, -10, 0, 1.2))),
    ("Stables", "Mountain_Cabin", 1.3, "8b5a2b", ("Horseshoe Stables", "Pebble Hill Riding School"),
     (("Mountain_Cabin", 26, 0, 0, 1.1), ("Street_Fence", -22, 6, 90, 1), ("Street_Fence", -22, -4, 90, 1), ("Street_Fence", -27, 1, 0, 1), ("Docks_Barrel", 10, 4, 0, 1))),
    ("Dairy", "Docks_FishMarket", 1.0, "4a90c2", ("Cloverbank Dairy", "Buttercup Creamery", "Moo Hill Dairy"),
     (("Docks_Barrel", -18, 3, 0, 0.8), ("Docks_Barrel", -19, 5, 0, 0.8), ("Docks_Barrel", -17, 6, 0, 0.8), ("Docks_Crate", 19, 3, 0, 1))),
    ("Sawmill", "Docks_Warehouse", 1.0, "6b4f2a", ("Pinewhistle Sawmill", "Knotty Pine Timber"),
     (("Docks_Forklift", 16, 8, 30, 1), ("Docks_Crate", -18, 4, 0, 1.4), ("Docks_Crate", -14, 4, 15, 1.4), ("Docks_Crate", -16, 8, 40, 1.4), ("Mountain_Pine", -26, -8, 0, 2), ("Mountain_Pine", 27, -12, 0, 2.2))),
    ("Feed Mill", "Docks_Warehouse", 1.0, "b8860b", ("Haybarn Feed & Seed", "Golden Grain Mill"),
     (("Docks_Container", 30, -4, 0, 1), ("Docks_Forklift", -16, 8, -20, 1), ("Docks_Crate", 14, 5, 0, 1.2), ("Docks_Crate", 17, 5, 25, 1.2))),
    ("Post Office", "OldTown_Shop", 1.2, "d63031", ("Crossways Post Office", "Little Puddle Post Office"),
     (("Street_Postbox", -7, 3, 0, 1), ("Street_PhoneBox", 9, 3, 0, 1), ("Street_Bench", -12, 5, 0, 1))),
    ("Cafe", "House_C", 1.0, "e17055", ("The Crumbly Scone", "Teapot Corner Cafe", "Roadside Rest Cafe", "The Soggy Biscuit"),
     (("Street_Bench", -9, 5, 0, 1), ("Street_Bench", 0, 6, 0, 1), ("Street_Bench", 9, 5, 0, 1), ("Street_FlowerBed", -15, 2, 0, 1), ("Street_Bin", 14, 3, 0, 1))),
    ("B&B", "House_A", 1.1, "a0527a", ("Rosehip B&B", "Owl Barn B&B", "Swallow Nest B&B"),
     (("Street_FlowerBed", -6, 2, 0, 1), ("Street_FlowerBed", 6, 2, 0, 1), ("Street_Bench", -12, 4, 0, 1), ("Street_Tree", 15, -6, 0, 1))),
    ("Campsite", "Mountain_Cabin", 0.9, "27ae60", ("Starfield Campsite", "Pinecone Camping", "Muddy Wellies Camping"),
     (("Mountain_Cabin", -24, -16, 30, 0.6), ("Mountain_Cabin", 24, -18, -30, 0.6), ("Mountain_Cabin", 0, -34, 0, 0.6), ("Street_Bench", 10, 4, 0, 1), ("Mountain_Pine", -30, -30, 0, 2))),
    ("Vets", "House_E", 1.0, "0984e3", ("Wagtail Vets", "Four Paws Vets"),
     (("Street_Bench", -10, 4, 0, 1), ("Street_FlowerBed", 10, 2, 0, 1))),
    ("Haulage Yard", "Docks_Warehouse", 1.0, "f39c12", ("Bumpy Road Haulage", "Long Haul Logistics"),
     (("Docks_Container", -30, -2, 0, 1), ("Docks_Container", 30, -2, 0, 1), ("Docks_Container", 30, -2, 0, 1), ("Docks_Forklift", 14, 9, 45, 1))),
    ("Pottery", "Mountain_Cabin", 1.1, "c56a3e", ("Wonky Pot Pottery", "Kiln Lane Pottery", "Clayfoot Studio"),
     (("Docks_Crate", -12, 3, 0, 0.8), ("Docks_Crate", -14, 5, 30, 0.8), ("Street_FlowerBed", 10, 3, 0, 1))),
    ("Honey Farm", "Mountain_Cabin", 1.0, "e1b12c", ("Buzzing Meadow Honey", "Honeypot Hill"),
     tuple(("Docks_Crate", -22 + 5 * (k % 4), -6 - 6 * (k // 4), 0, 0.7) for k in range(8))),
]
# Mountain stops (vault/Plans/Retention Plan.md): the same placer on the mountain roads' empty stretches, alpine
# kinds, a levelled shelf under the whole building; their doors are Mountain district addresses.
MOUNTAIN_SITES = [
    ("Mountain Hut", "Mountain_Lodge", 1.0, "8e2b1f", ("Edelweiss Hut", "Cloudberry Hut", "Wobblehorn Hut"),
     (("Street_Bench", -11, 4, 0, 1), ("Street_Bench", 11, 4, 0, 1), ("Docks_Barrel", -16, 3, 0, 1), ("Mountain_Pine", -22, -10, 0, 2.2), ("Mountain_Pine", 24, -14, 0, 2.4))),
    ("Ski Hire", "Mountain_Cabin", 1.2, "1f6fb2", ("Wipeout Ski Hire", "Faceplant Ski & Sledge"),
     (("Street_Fence", -14, 5, 0, 1), ("Street_Fence", 14, 5, 0, 1), ("Docks_Crate", -9, 3, 15, 0.8), ("Mountain_Pine", 20, -8, 0, 2))),
    ("Ranger Station", "Mountain_Cabin", 1.3, "2f6b2f", ("Ridge Ranger Station", "Pine Peak Rangers"),
     (("Street_Bench", -10, 4, 0, 1), ("Street_Lamp", 12, 6, 0, 1), ("Mountain_RockLarge", -20, -6, 0, 1.2))),
    ("Mine", "Docks_Warehouse", 1.0, "6d5a45", ("Gravelgulch Mine", "Rattlerock Quarry"),
     (("Docks_Forklift", 16, 8, 30, 1), ("Mountain_RockLarge", -24, 4, 0, 1.6), ("Mountain_RockSmall", -18, 7, 0, 1.4), ("Docks_Barrel", 20, 3, 0, 1), ("Docks_Crate", -14, 5, 20, 1.3))),
    ("Lookout Cafe", "House_C", 1.0, "d35400", ("Eagle's Perch Cafe", "Summit View Cafe", "Wobbly Peak Tea Room"),
     (("Street_Bench", -9, 5, 0, 1), ("Street_Bench", 0, 6, 0, 1), ("Street_Bench", 9, 5, 0, 1), ("Street_FlowerBed", 15, 3, 0, 1), ("Street_Bin", 14, 3, 0, 1))),
    ("Climbing Shop", "OldTown_Shop", 1.2, "c0392b", ("Clip & Cling Climbing", "Dangle Gear"),
     (("Street_Bench", -10, 4, 0, 1), ("Mountain_Boulder", 16, 4, 0, 1.2), ("Mountain_RockSmall", -16, 6, 0, 1))),
    ("Weather Station", "Site_Portacabin", 1.2, "7f8c8d", ("Ridge Weather Station", "Gusty Top Met Office"),
     (("Street_Lamp", -10, 4, 0, 1.3), ("Docks_Crate", 9, 3, 0, 0.8), ("Mountain_RockLarge", 16, -4, 0, 1))),
    ("Goat Dairy", "Mountain_Cabin", 1.3, "a67c52", ("Bleating Heights Goat Dairy", "Billy's Goat Cheese"),
     (("Street_Fence", -20, 6, 90, 1), ("Street_Fence", -20, -4, 90, 1), ("Docks_Barrel", 10, 4, 0, 0.8), ("Docks_Barrel", 11, 6, 0, 0.8))),
    ("Hostel", "Mountain_Lodge", 1.0, "5b2c6f", ("Snowdrift Hostel", "Bunk & Bump Hostel"),
     (("Street_Bench", -11, 4, 0, 1), ("Street_BikeRack", 12, 4, 0, 1), ("Street_Lamp", -17, 8, 0, 1), ("Street_Lamp", 17, 8, 0, 1))),
    ("Logging Camp", "Docks_Warehouse", 1.0, "6b4f2a", ("Timberwobble Logging", "Splinter Ridge Timber"),
     (("Docks_Forklift", 16, 8, 30, 1), ("Docks_Crate", -18, 4, 0, 1.4), ("Docks_Crate", -14, 4, 15, 1.4), ("Mountain_Pine", -26, -8, 0, 2.2), ("Mountain_Pine", 27, -12, 0, 2.4))),
    ("Toboggan Run", "Mountain_Cabin", 1.0, "e74c3c", ("Bumslide Toboggans", "Whizzbang Sledges"),
     (("Street_Fence", -12, 5, 0, 1), ("Street_Fence", 12, 5, 0, 1), ("Docks_Crate", 8, 3, 0, 0.7))),
    ("Campsite", "Mountain_Cabin", 0.9, "27ae60", ("Frostbite Campsite", "Snoring Bear Camping"),
     (("Mountain_Cabin", -24, -16, 30, 0.6), ("Mountain_Cabin", 24, -18, -30, 0.6), ("Street_Bench", 10, 4, 0, 1), ("Mountain_Pine", -30, -30, 0, 2))),
]
MOUNTAIN_ROADS = ("forest road", "dam road", "switchbacks", "ridge road", "snow trail", "snow trail 2", "pine trail")
# Coast and canyon stops (vault/Plans/Retention Plan.md, roadside stops): the island and Gullhaven roads are steep,
# so small buildings on shelves (up to 20 studs of fall); the quarry and canyon roads get roadside trade.
COAST_SITES = [
    ("Lighthouse", "Docks_Lighthouse", 1.0, "c0392b", ("Puffin Point Lighthouse", "Gullrock Light"),
     (("Docks_Barrel", -14, 3, 0, 1), ("Street_Bench", 12, 4, 0, 1))),
    ("Smokery", "Mountain_Cabin", 1.2, "6b4f2a", ("Kipper Cove Smokery", "Old Salt Smokehouse"),
     (("Docks_Barrel", -13, 3, 0, 1), ("Docks_Barrel", -14, 6, 0, 1), ("Docks_Crate", 13, 4, 20, 1))),
    ("Crab Shack", "Mountain_Cabin", 1.0, "e74c3c", ("The Cranky Crab", "Pinchy's Crab Shack"),
     (("Street_Bench", -10, 4, 0, 1), ("Street_Bench", 10, 4, 0, 1), ("Docks_Crate", 14, 2, 30, 0.8))),
    ("Cafe", "House_C", 1.0, "1f6fb2", ("Gull's Rest Cafe", "Sea Spray Tea Room", "Soggy Chips Cafe"),
     (("Street_Bench", -9, 5, 0, 1), ("Street_Bench", 0, 6, 0, 1), ("Street_Bench", 9, 5, 0, 1), ("Street_Bin", 14, 3, 0, 1))),
    ("Coastguard", "House_E", 1.0, "f39c12", ("Gullhaven Coastguard", "Island Coastguard Post"),
     (("Street_Lamp", -14, 5, 0, 1.2), ("Docks_Crate", 12, 3, 0, 1))),
    ("Surf Shop", "OldTown_Shop", 1.2, "16a085", ("Wipeout Surf Shack", "Gnarly Gull Surf"),
     (("Street_BikeRack", -10, 4, 0, 1), ("Docks_Crate", 10, 3, 15, 0.8))),
    ("Holiday Cottage", "House_A", 1.0, "a0527a", ("Driftwood Cottage", "Seashell Cottage", "Barnacle Cottage"),
     (("Street_FlowerBed", -6, 2, 0, 1), ("Street_FlowerBed", 6, 2, 0, 1), ("Street_Bench", -12, 4, 0, 1))),
    ("Birdwatch Hide", "Site_Portacabin", 1.1, "2f6b2f", ("Squawk Point Hide", "Puffin Watch"),
     (("Street_Bench", -10, 3, 0, 1), ("Street_Bench", 10, 3, 0, 1))),
]
CANYON_SITES = [
    ("Truck Stop", "Hub_Garage", 1.0, "d35400", ("Dusty Diesel Truck Stop", "Gravel Pit Garage"),
     (("Docks_Barrel", -22, 2, 0, 1), ("Docks_Barrel", -23, 5, 0, 1), ("Docks_Crate", 23, 6, 30, 1))),
    ("Diner", "House_C", 1.0, "c0392b", ("Rattlesnake Diner", "Tumbleweed Diner"),
     (("Street_Bench", -9, 5, 0, 1), ("Street_Bench", 9, 5, 0, 1), ("Street_Lamp", 15, 6, 0, 1))),
    ("Rock Shop", "OldTown_Shop", 1.2, "8e44ad", ("Rock Bottom Gems", "Fossil Hollow"),
     (("Mountain_RockLarge", -14, 5, 0, 1), ("Mountain_RockSmall", 12, 5, 0, 1.2))),
    ("Haulage Yard", "Docks_Warehouse", 1.0, "f39c12", ("Canyon Run Haulage", "Quarry Lane Freight"),
     (("Docks_Container", -30, -2, 0, 1), ("Docks_Forklift", 14, 9, 45, 1))),
    ("Campsite", "Mountain_Cabin", 0.9, "27ae60", ("Scorpion Ridge Camping", "Coyote Camp"),
     (("Mountain_Cabin", -24, -16, 30, 0.6), ("Mountain_Cabin", 24, -18, -30, 0.6), ("Street_Bench", 10, 4, 0, 1))),
]
COAST_ROADS = ("island road", "gullhaven", "causeway", "coast road")
CANYON_ROADS = ("quarry road", "canyon road", "canyon trail")
FARM_NAMES = ("Oakridge", "Windy Gap", "Cowslip", "Puddleby", "Hayloft", "Mossbank", "Larkrise", "Turnip Hill", "Brookside",
              "Foxglove", "Wobbleton", "Crabapple", "Nettlebed", "Fernhill", "Sheepwash", "Mill Lane", "Rookery", "Briar Patch",
              "Cobble End", "Old Pump", "Bluebell", "Hedgehog Hollow", "Highfield", "Stonecross")


def drive(height, x0, y0, z0, x1, z1, y1, width):
    """A drive from a road's edge (x0, y0, z0) to a yard or door: points every 8 studs half a stud over the ground, so
    it follows the land; the last at y1. Flat list: width, then x, y, z per point."""
    n = max(1, round(math.dist((x0, z0), (x1, z1)) / 8))
    pts = [width, x0, y0, z0]
    for k in range(1, n + 1):
        x, z = x0 + (x1 - x0) * k / n, z0 + (z1 - z0) * k / n
        pts += [x, y1 if k == n else height(x, z) + 0.5, z]
    return [round(float(v), 2) for v in pts]


def rural_sites(plan, H, M, slope, rng, free, take, put, height, assets, table=SITES, roads=None, avoid=(), district=None,
                loose=None, steep=(0.4, 10)):
    """Places `table`'s kinds by the country roads (`roads`: only these road names, and only where nothing in `avoid`
    is within 160 studs). Returns the sites for WorldBuilder: name, word, door, drive, yard, sign. `district` (the
    mountain stops) loosens the flatness rules: the building stands on a levelled shelf."""
    loose = district is not None if loose is None else loose
    max_slope, max_fall = steep
    ids = np.load(FIELDS)["ids"].astype(int)
    cell = plan["cell"]
    towns = Image.new("L", (plan["n"], plan["n"]), 0)
    d = ImageDraw.Draw(towns)
    for b in plan["buildings"]:
        c = b["c"]
        d.polygon([(c[i] / cell, c[i + 1] / cell) for i in range(0, len(c), 2)], fill=255)
    towns = np.asarray(towns.filter(ImageFilter.MaxFilter(2 * (240 // cell) + 1))) > 0  # 240 studs round any town building
    kinds = [k for k in table for _ in k[4]]
    names = {k[0]: list(k[4]) for k in table}
    rng.shuffle(kinds)
    out = []
    spots = []
    for r in plan["roads"]:
        if r["k"] not in ("street", "lane", "avenue", "trail") or (roads and r["n"] not in roads):
            continue
        p = r["p"]
        pts = [(p[i], p[i + 1], p[i + 2]) for i in range(0, len(p), 3)]
        for a, b in zip(pts, pts[1:]):
            seg = math.dist((a[0], a[2]), (b[0], b[2]))
            k = 0.0
            while k < seg:
                t = k / seg
                spots.append(((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t),
                              ((b[0] - a[0]) / seg, (b[2] - a[2]) / seg), r["w"] / 2))
                k += 35
    rng.shuffle(spots)
    def place(spot, kind):
        (px, py, pz), (tx, tz), hw = spot
        word, kit, sc, colour, _, dressing = kind
        w, _, dep = (v * sc for v in assets[kit]["size"])
        cx, _, cz = (v * sc for v in assets[kit]["centre"])
        for side in (1, -1):
            nx, nz = -tz * side, tx * side  # out from the road towards the site
            sx, sz = nz, -nx  # the kit's +X once turned to face the road (its front, -Z, looks back along -n)
            gap = hw + 24  # road edge, the 14-stud verge kept clear, then a 10-stud yard
            bx, bz = px + nx * (gap + dep / 2), pz + nz * (gap + dep / 2)  # the building's middle
            # nothing in the way: the building with its dressing, the yard, the sign; not a field, not a town
            ok = free(px + nx * (hw + 19), pz + nz * (hw + 19), 4) and all(
                free(bx + sx * u + nx * 4, bz + sz * u + nz * 4, dep / 2 + 3)  # along the width, set back so it misses the verge
                for u in np.linspace(-w / 2 - 6, w / 2 + 6, max(2, int(w / 12) + 2)))
            i, j = int(bx / cell), int(bz / cell)
            if not ok or not (0 <= i < plan["n"] and 0 <= j < plan["n"]) or towns[j, i]:
                continue
            r_ = int(max(w, dep) / 2 / cell) + 2
            box = (slice(max(0, j - r_), j + r_ + 1), slice(max(0, i - r_), i + r_ + 1))
            if (ids[box] > 0).any() or not np.isin(M[box], (0, 1, 3, 4, 5, 8, 9) if loose else (0, 1, 3, 8, 9)).all():
                continue
            hs = [height(px + nx * (hw + o), pz + nz * (hw + o)) for o in range(14, int(gap + dep) + 6, 4)]
            if loose:  # a shelf cut and banked into the slope: at most 10 studs of fall, the drive no steeper than 1 in 3
                if max(hs) - min(hs) > max_fall or abs(py - 1 - hs[0]) > max_fall * 0.6 or slope[box].max() > max_slope:
                    continue
            elif max(hs) - min(hs) > 3 or abs(py - 1 - hs[0]) > 2.5 or slope[box].max() > 0.12:
                continue
            ex, ez = px + nx * (hw + 16), pz + nz * (hw + 16)
            sgx, sgz = ex + tx * 10, ez + tz * 10  # the sign, beside the drive's mouth
            if not free(sgx, sgz, 1.5):
                sgx, sgz = ex - tx * 10, ez - tz * 10
            yard_y = (max(hs) + min(hs)) / 2 + 0.6 if loose else max(hs) + 0.6  # loose: cut half, bank half
            yard = (px + nx * (gap - 5), pz + nz * (gap - 5))
            yard_len = 10
            if loose:  # the shelf runs under the building too
                yard_len = dep + 16
                yard = (px + nx * (gap - 10 + yard_len / 2), pz + nz * (gap - 10 + yard_len / 2))
            ox, oz = bx - cx * sx - cz * nx, bz - cx * sz - cz * nz  # the kit origin that centres the building here
            yaw = round(math.degrees(math.atan2(nx, nz))) % 360  # turns the kit's front (-Z) to -n: the road
            put(kit, ox, oz, sc, r=yaw, sink=(height(ox, oz) - yard_y + 0.3) / sc if loose else 0.3)
            for asset, across, outw, turn, s_ in dressing:
                ax_ = bx + sx * across - nx * (dep / 2 + outw)
                az_ = bz + sz * across - nz * (dep / 2 + outw)
                if outw < 0 and not free(ax_, az_, 4):
                    continue  # behind the building: only where nothing else stands
                on_yard = 0 < outw < 10 or (loose and outw > -dep - 4)  # stands on the gravel, not the ground under it
                if loose and not on_yard and abs(height(ax_, az_) - yard_y) > 4:
                    continue  # off the shelf on a steep slope: leave it out
                put(asset, ax_, az_, s_, r=(yaw + turn) % 360, sink=(height(ax_, az_) - yard_y) / s_ if on_yard else 0.1)
            for u in np.linspace(-w / 2 - 6, w / 2 + 6, max(2, int(w / 12) + 2)):
                take(bx + sx * u, bz + sz * u, dep / 2 + 8)
            name = names[word].pop(0)
            out.append(dict(n=name, w=word, at=[round(bx, 1), round(bz, 1)], **({"d": district} if district else {}),
                            door=[round(px + nx * (gap - 3), 2), round(yard_y, 2), round(pz + nz * (gap - 3), 2)],
                            drive=drive(height, px + nx * hw, py, pz + nz * hw, px + nx * (gap - 9), pz + nz * (gap - 9), yard_y, 12),
                            yard=[round(yard[0], 2), round(yard_y, 2), round(yard[1], 2), yaw, round(w + 8, 1), yard_len],
                            sign=[round(sgx, 2), round(yard_y if loose else height(sgx, sgz), 2), round(sgz, 2), round(-nx, 3), round(-nz, 3), colour]))
            return True
        return False

    for spot in spots:
        if avoid and min(math.dist((spot[0][0], spot[0][2]), a) for a in avoid) < 160:
            continue  # something already in sight here
        if kinds and not any(math.dist((spot[0][0], spot[0][2]), (o["at"][0], o["at"][1])) < 230 for o in out):
            k = next((k for k, kind in enumerate(kinds) if place(spot, kind)), None)
            if k is not None:
                kinds.pop(k)
    return out


def alps(plan, M, gx, gz, slope, rng, free, take, put, cell, skip):
    """Little scenes on the empty mountain slopes and the desert (kit: art/assets/alps.py), so no big stretch of either is
    bare: snowy groves, rock spires, slalom runs, igloos, hay huts with cows, cairns, cacti and rock arches. One wherever
    nothing stands within 48 studs, 118 apart; giant spires far from the roads make the skyline. `skip`: (x, z, r) of set
    pieces, which stand on the land without being in the occupancy."""
    roads = np.array([(r["p"][i], r["p"][i + 2]) for r in plan["roads"] for i in range(0, len(r["p"]), 3)])
    homes = np.array([(np.mean(b["c"][0::2]), np.mean(b["c"][1::2])) for b in plan["buildings"]])
    n, extent = plan["n"], plan["extent"]
    done, tally = [], collections.Counter()

    def ring(k, lo, hi):
        """k offsets round a middle, spread out."""
        a0 = rng.uniform(0, math.tau)
        return [(math.cos(a0 + q * math.tau / k + rng.uniform(-0.3, 0.3)) * (d := rng.uniform(lo, hi)), math.sin(a0 + q * math.tau / k) * d) for q in range(k)]

    def one(asset, x, z, s, r=None, sink=0.4, room=2):
        if 0 < x < extent and 0 < z < extent and M[int(z / cell), int(x / cell)] not in (6, 7) and free(x, z, room):
            put(asset, x, z, s, r=r, sink=sink)
            take(x, z, room)

    def grove(x, z, tree="Alp_SnowPine"):
        for dx, dz in [(0, 0)] + ring(5, 9, 17) + ring(7, 20, 32):
            one(tree, x + dx, z + dz, rng.uniform(0.9, 1.9) * (1 if tree == "Alp_SnowPine" else 1.2))
        one("Mountain_RockLarge", x + 13, z - 6, rng.uniform(0.8, 1.4))

    def spires(x, z):
        one(rng.choice(("Alp_SpireA", "Alp_SpireB")), x, z, rng.uniform(0.55, 0.95), sink=1, room=14)
        for dx, dz in ring(5, 24, 36):
            one("Alp_SnowPine", x + dx, z + dz, rng.uniform(0.8, 1.6))

    def slalom(x, z):
        j, i = int(z / cell), int(x / cell)
        dx, dz = -gx[j, i], -gz[j, i]  # straight down the slope
        ln = math.hypot(dx, dz) or 1
        dx, dz = dx / ln, dz / ln
        yaw = round(math.degrees(math.atan2(-dx, -dz))) % 360
        for k in range(8):
            side = 9 * (-1) ** k
            one("Alp_GateRed" if k % 2 else "Alp_GateBlue", x + dx * (k * 17 - 60) - dz * side, z + dz * (k * 17 - 60) + dx * side, 1.2, r=yaw, sink=0.2)
        for k in (-1, 1):
            one("Alp_Snowman", x + dx * 84 - dz * 12 * k, z + dz * 84 + dx * 12 * k, 1.2, r=(yaw + 180) % 360, sink=0.2)

    def igloos(x, z):
        for q, (dx, dz) in enumerate(ring(3, 13, 17)):
            one("Alp_Igloo", x + dx, z + dz, 1.1, r=round(math.degrees(math.atan2(dx, dz))) % 360, sink=0.5, room=5)  # doors to the middle
        one("Alp_Snowman", x, z, 1.3, sink=0.2)
        for dx, dz in ring(4, 28, 36):
            one("Alp_SnowPine", x + dx, z + dz, rng.uniform(0.8, 1.5))

    def crystals(x, z):
        for dx, dz in [(0, 0)] + ring(4, 10, 20):
            one("Alp_Ice", x + dx, z + dz, 1.5 if dx == 0 else rng.uniform(0.5, 1.0))

    def pasture(x, z):
        one("Alp_HayHut", x, z, 1.1, room=7)
        for dx, dz in ring(4, 15, 30):
            one("Alp_Cow", x + dx, z + dz, 1.0, sink=0.1)
        for dx, dz in ring(3, 18, 34):
            one("Alp_Flowers", x + dx, z + dz, 1.2, sink=0.1)

    def cairns(x, z):
        one("Alp_Cairn", x, z, 1.8, sink=0.2)
        for dx, dz in ring(5, 12, 26):
            one(rng.choice(("Mountain_RockLarge", "Mountain_RockSmall", "Mountain_Boulder")), x + dx, z + dz, rng.uniform(0.8, 1.7))
        for dx, dz in ring(3, 24, 34):
            one("Mountain_Pine", x + dx, z + dz, rng.uniform(1.4, 2.4))

    def cacti(x, z):
        for dx, dz in [(0, 0)] + ring(rng.randint(2, 5), 12, 32):
            one("Alp_Cactus", x + dx, z + dz, rng.uniform(0.7, 1.9), sink=0.2)
        one("Mountain_RockLarge", x + 8, z + 7, rng.uniform(0.9, 1.5))

    def boulders(x, z):
        for dx, dz in [(0, 0)] + ring(5, 9, 28):
            one(rng.choice(("Mountain_RockLarge", "Mountain_Boulder")), x + dx, z + dz, rng.uniform(1.0, 3.2) if dx == 0 else rng.uniform(0.6, 1.6), room=4)
        one("Alp_Cactus", x + 10, z - 9, rng.uniform(0.8, 1.4), sink=0.2)

    def arch(x, z):
        one("Alp_Arch", x, z, rng.uniform(1.0, 1.7), sink=0.8, room=10)
        for dx, dz in ring(4, 30, 40):
            one("Alp_Cactus", x + dx, z + dz, rng.uniform(0.7, 1.3), sink=0.2)

    # what suits each ground, commonest first: (scene, share, steepest slope)
    SNOW = ((grove, 5, 0.6), (spires, 4, 0.8), (slalom, 3, 0.45), (igloos, 4, 0.22), (crystals, 2, 0.6))
    KINDS = {5: SNOW, 4: ((cairns, 3, 0.6), (spires, 3, 0.9), (grove, 2, 0.6)), 3: ((cacti, 5, 0.5), (boulders, 3, 0.6), (arch, 1.4, 0.25)),
             **{k: ((pasture, 3, 0.2), (cairns, 1, 0.6), (lambda x, z: grove(x, z, "Mountain_Pine"), 2, 0.6)) for k in (0, 1, 8, 9)}}
    spots = [(x + rng.uniform(-8, 8), z + rng.uniform(-8, 8)) for x in range(40, extent - 30, 24) for z in range(40, extent - 30, 24)]
    rng.shuffle(spots)
    for x, z in spots:
        j, i = int(z / cell), int(x / cell)
        m = int(M[j, i])
        if m not in KINDS or (m not in (3, 4, 5) and not (x > 2900 and z < 2400)):  # farmland has its own scenery
            continue
        if not free(x, z, 48) or any(math.dist((x, z), q[:2]) < q[2] + 40 for q in skip):
            continue
        if any(math.dist((x, z), q) < 118 for q in done):
            continue
        kinds = [k for k in KINDS[m] if slope[j, i] <= k[2]]
        if not kinds:
            continue
        far = np.min(np.hypot(roads[:, 0] - x, roads[:, 1] - z))
        if m in (4, 5) and far > 210 and np.min(np.hypot(homes[:, 0] - x, homes[:, 1] - z)) > 260 and rng.random() < 0.55:
            put(rng.choice(("Alp_SpireA", "Alp_SpireB")), x, z, rng.uniform(1.5, 2.6), sink=3)  # the skyline
            take(x, z, 30)
            tally["giant"] += 1
        else:
            kind = rng.choices([k[0] for k in kinds], [k[1] for k in kinds])[0]
            kind(x, z)
            tally[kind.__name__.replace("<lambda>", "pines")] += 1
        done.append((x, z))
    print("alps:", dict(tally))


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

    with open(LAYOUT, encoding="utf-8") as f:
        text = f.read()
    assets = json.loads(text[text.index("[==[") + 4 : text.index("]==]")])["assets"]
    with open(os.path.join(ROOT, "art", "export", "alps.json")) as f:
        assets.update(json.load(f)["parts"])
    sites = rural_sites(plan, H, M, slope, rng, free, take, put, height, assets)
    seen = [(l["p"][0], l["p"][2]) for l in plan["landmarks"]] + [tuple(s_["at"]) for s_ in sites]
    seen += [(float(np.mean(b["c"][0::2])), float(np.mean(b["c"][1::2]))) for b in plan["buildings"] if b.get("door")]
    peaks = rural_sites(plan, H, M, slope, random.Random(23), free, take, put, height, assets,
                        MOUNTAIN_SITES, MOUNTAIN_ROADS, seen, "Mountain")  # its own random: the rest stays put
    print("mountain stops:", len(peaks), [s_["n"] for s_ in peaks])
    sites += peaks
    seen += [tuple(s_["at"]) for s_ in peaks]
    coast = rural_sites(plan, H, M, slope, random.Random(29), free, take, put, height, assets,
                        COAST_SITES, COAST_ROADS, seen, loose=True, steep=(0.75, 20))  # steep: small buildings on shelves
    seen += [tuple(s_["at"]) for s_ in coast]
    canyon = rural_sites(plan, H, M, slope, random.Random(31), free, take, put, height, assets,
                         CANYON_SITES, CANYON_ROADS, seen, loose=True)
    print("coast stops:", [s_["n"] for s_ in coast], "canyon stops:", [s_["n"] for s_ in canyon])
    sites += coast + canyon
    farm_props(plan, H, M, gx, gz, slope, rng, free, take, put, cell, sites, height)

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

    skip = [(l["p"][0], l["p"][2], l["r"]) for l in plan["landmarks"]]
    for name in ("Peaks", "Attractions", "Airfield"):  # set pieces off the plan: their collision boxes
        with open(os.path.join(WORLD, f"{name}Landmarks.luau"), encoding="utf-8") as f:
            block = re.search(r"boxes = \{(.*?)\n\t\}", f.read(), re.S).group(1)
        for b in re.findall(r"\{([-\d., e]+)\}", block):
            v = [float(q) for q in b.split(",")]
            for t in range(max(1, int(v[5] // 40))):  # along a long one, not a circle round all of it
                o = (t + 0.5) * 40 - v[5] / 2 if v[5] >= 40 else 0
                skip.append((v[0] + v[6] * o, v[2] + v[8] * o, v[3] / 2 + 20))
    # its own random, and last: nothing already placed moves
    alps(plan, M, gx, gz, slope, random.Random(37), free, take, put, cell, skip)

    centres = {a: assets[a]["centre"] for a in count}
    with open(OUT, "w", encoding="utf-8") as f:
        f.write("-- Generated by art/map/world_scenery.py. Do not edit by hand.\n")
        f.write("-- The open land's scenery in world-local studs: kit asset, position, yaw, scale.\n")
        f.write("local H = game:GetService(\"HttpService\")\nreturn {\n")
        f.write(f"\tcentres = H:JSONDecode([==[{json.dumps(centres, separators=(',', ':'))}]==]),\n")
        f.write(f"\tprops = H:JSONDecode([==[{json.dumps(props, separators=(',', ':'))}]==]),\n")
        f.write(f"\tsites = H:JSONDecode([==[{json.dumps(sites, separators=(',', ':'), default=lambda o: o.item())}]==]),\n}}\n")
    print("scenery:", dict(sorted(count.items())), "total", len(props))
    print("sites:", len(sites), sorted(collections.Counter(s["w"] for s in sites).items()))


if __name__ == "__main__":
    main()
