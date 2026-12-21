"""Step 8 draft world layout (8 Dec 2026): the hand-placed skeleton of the one big world, drawn as a map.

Everything here is placed by hand (coastline, rivers, roads, hubs, delivery spots); nothing is a grid or noise
except the terrain shading. This is the sketch the owner signs off before the generator v2 builds from it.

    python art/map/world_draft.py [out.png]

Coordinates are plan units, 0..8000 on both axes, x east, y south (north is up on the image). One unit is
UNIT studs: the owner found 8,000 studs too spread out (8 Dec 2026), so the world is the same layout at 75%.
"""

import math
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFilter, ImageFont

W = 8000  # world size in plan units
UNIT = 0.75  # studs per plan unit: the world is 6,000 x 6,000 studs
S = 0.3  # pixels per plan unit
PX = int(W * S)
PANEL = 760
FONT = "art/fonts/FredokaOne-Regular.ttf"
rng = random.Random(8)


def P(x, y):
    return (x * S, y * S)


def catmull(points, closed=False, steps=14):
    pts = list(points)
    if closed:
        pts = [pts[-1]] + pts + [pts[0], pts[1]]
    else:
        pts = [pts[0]] + pts + [pts[-1]]
    out = []
    for i in range(1, len(pts) - 2):
        p0, p1, p2, p3 = pts[i - 1], pts[i], pts[i + 1], pts[i + 2]
        for s in range(steps):
            t = s / steps
            t2, t3 = t * t, t * t * t
            out.append(
                tuple(
                    0.5
                    * (
                        2 * p1[k]
                        + (-p0[k] + p2[k]) * t
                        + (2 * p0[k] - 5 * p1[k] + 4 * p2[k] - p3[k]) * t2
                        + (-p0[k] + 3 * p1[k] - 3 * p2[k] + p3[k]) * t3
                    )
                    for k in (0, 1)
                )
            )
    if not closed:
        out.append(pts[-2])
    return out


def blob(cx, cy, r, n=11, wobble=0.28, seed=0):
    g = random.Random(seed)
    return [
        (cx + math.cos(a) * r * (1 + g.uniform(-wobble, wobble)), cy + math.sin(a) * r * (1 + g.uniform(-wobble, wobble)))
        for a in (i / n * math.tau for i in range(n))
    ]


# ---------------------------------------------------------------- the hand-placed world
MAINLAND = [
    (2300, -200), (8200, -200), (8200, 8200), (5400, 8200), (5000, 7550), (4500, 7350), (3900, 7420),
    (3300, 7250), (2750, 6850), (2350, 6300), (2050, 5650), (2250, 5150), (1950, 4950), (1650, 4700),
    (1900, 4380), (2150, 4150), (1950, 3700), (1700, 3150), (1950, 2500), (1650, 1850), (2050, 1150),
    (1850, 500),
]
ISLANDS = {
    "Gull Isle": blob(950, 2450, 430, seed=1),
    "Cinder Island": blob(820, 4450, 560, seed=2),
    "Palm Key": blob(1150, 6350, 360, seed=3),
    "": blob(400, 5500, 120, n=7, seed=4),
}
LAKE = blob(4900, 2150, 300, seed=5)
RIVER = [(4900, 2400), (4950, 2600), (4800, 3000), (4500, 3350), (4150, 3700), (3800, 4050), (3400, 4400), (2900, 4650), (2350, 4750), (1800, 4720), (1350, 4680)]
TARN = blob(6450, 1450, 120, n=8, seed=6)  # the creek's source: a meltwater lake under the summit
CREEK = [(6420, 1520), (6100, 1900), (5600, 2150), (5150, 2200)]
PEAKS = [(5600, 1150, 1.0, 900), (6600, 850, 0.85, 800), (7250, 1800, 0.8, 750), (4600, 900, 0.6, 700), (6250, 2250, 0.55, 650), (3700, 1700, 0.3, 700), (7600, 3000, 0.35, 700)]
CANYON = [(6150, 3550), (6450, 3950), (6350, 4400), (6750, 4800), (6700, 5300), (7100, 5700), (7450, 5850)]
DESERT = (6900, 4800, 1500)

HUBS = {
    "Hubtown Hub": (4275, 4280),  # matches plan_downtown.png
    "Harbour Hub": (2665, 4520),  # matches plan_port_city.png; beside the west motorway, with a slipway to the river
    "Ridge Hub": (6280, 3160),  # Pinecrest, matches plan_pinecrest.png
}

ROADS = {  # (style, points); style: motorway, main, lane, mountain, trail
    "ring": ("motorway", blob(4100, 3950, 850, n=10, wobble=0.08, seed=9) + ["closed"]),
    "west motorway": ("motorway", [(3300, 4100), (2900, 4250), (2450, 4300), (2200, 4250)]),
    "east motorway": ("motorway", [(4900, 3600), (5300, 3500), (5650, 3250), (6000, 3000), (6400, 3050)]),
    "south motorway": ("motorway", [(4500, 4750), (4800, 5300), (5300, 5900), (5900, 6400), (6500, 6700), (7000, 6830)]),  # ends at the Skyport terminal
    "coast road": ("main", [(2400, 4380), (2300, 4800), (2450, 5400), (2600, 6000), (2900, 6650), (3400, 7050), (3900, 7150), (4500, 7150), (5000, 7000), (5600, 6750), (6500, 6700)]),
    "north coast road": ("main", [(2200, 4250), (2150, 3600), (2050, 3000), (2100, 2550), (2150, 2300), (2300, 1600)]),
    "forest road": ("main", [(3600, 3300), (3700, 2700), (3600, 2100), (3900, 1700), (4300, 1800), (4450, 2100), (4450, 2500)]),
    "dam road": ("main", [(5650, 3250), (5400, 2900), (5100, 2700), (4800, 2650), (4450, 2500)]),
    "switchbacks": ("mountain", [(5100, 2700), (5450, 2500), (5400, 2300), (5600, 2100), (5400, 1900), (5650, 1700), (5400, 1500), (5600, 1150)]),
    "ridge road": ("mountain", [(5600, 1150), (6000, 950), (6600, 850), (7000, 1250), (7250, 1800), (7100, 2400), (6600, 2700), (6000, 3000)]),
    "canyon road": ("main", [(6400, 3050), (6550, 3700), (6900, 4400), (7150, 5100), (7300, 5700), (7100, 6200), (7000, 6830)]),
    "quarry road": ("lane", [(6900, 4400), (6500, 4800), (6250, 5200), (5700, 5500), (5300, 5900)]),
    "farm lane a": ("lane", [(3500, 5100), (3800, 5500), (4300, 5650), (4800, 5300)]),
    "farm lane b": ("lane", [(3800, 5500), (3700, 6100), (3900, 6700), (3900, 7150)]),
    "farm lane c": ("lane", [(4300, 5650), (4500, 6200), (4900, 6500), (5000, 7000)]),
    "farm lane d": ("lane", [(4500, 6200), (5300, 5900)]),
    "farm lane e": ("lane", [(2600, 6000), (3100, 5800), (3500, 5100)]),
    "works road": ("main", [(2370, 5150), (2700, 5170), (3000, 5150), (3300, 5120), (3500, 5100)]),  # the industrial estate had no road
    "old town lane": ("lane", [(3300, 4100), (3100, 3600), (3300, 3200), (3600, 3300)]),
    "gullhaven": ("lane", [(2300, 1600), (2700, 1400), (3200, 1500), (3600, 2100)]),
    "millbrook lane": ("lane", [(2060, 3050), (2500, 2950), (2900, 2850), (3300, 2800), (3700, 2700)]),
    "mesa road": ("lane", [(4990, 4150), (5450, 4350), (5850, 4650), (6100, 5000), (6250, 5200)]),
    "pine trail": ("trail", [(3700, 2700), (4100, 2500), (4300, 2900), (4500, 3350)]),
    "snow trail": ("trail", [(5600, 1150), (5900, 1500), (6300, 1400), (6600, 850)]),
    "snow trail 2": ("trail", [(5300, 1400), (4900, 1200), (4600, 900), (4900, 700), (5600, 1150)]),
    "canyon trail": ("trail", [(6600, 4100), (7000, 3900), (7400, 4300), (7600, 5000), (7200, 5300)]),
    "dune trail": ("trail", [(3400, 7050), (3000, 7000), (2700, 6600)]),
    "hubtown flyover": ("main", [(4160, 4772), (4180, 4907), (4440, 5207), (4667, 5080), (4880, 4960), (4933, 4800), (4840, 4667), (4651, 4587)]),  # over the south motorway on a viaduct (world_export.LIFTS)
    "island road": ("lane", [(780, 4050), (1150, 4300), (1100, 4800), (700, 4900), (450, 4500), (780, 4050)]),
    "gull road": ("lane", [(700, 2300), (1000, 2150), (1250, 2450), (1000, 2750), (700, 2600), (700, 2300)]),
}
def snap_roads():
    """Join each road end to the nearest road it meets. A hand-placed end that stops short of its junction reads as a
    broken road, so every end must land on another road (or the causeway); anything further than 320 studs fails."""
    lines = {k: catmull([p for p in pts if p != "closed"], closed=pts[-1] == "closed") for k, (_, pts) in ROADS.items()}
    lines["causeway"] = BRIDGES[0][1]
    loose = []
    for k, (_, pts) in ROADS.items():
        if pts[-1] == "closed":
            continue
        for end in (0, -1):
            p = pts[end]
            if math.dist(pts[0], pts[-1]) < 5:
                continue  # a loop
            dist, q = min((math.dist(p, q), q) for kk, line in lines.items() if kk != k for q in line)
            if dist < 5:
                continue
            if dist > 320:
                loose.append((k, p, round(dist)))
            elif end == 0:
                pts.insert(0, q)
            else:
                pts.append(q)
    return loose


BRIDGES = [("causeway", [(2100, 2550), (1250, 2450)])]
RAIL = [(2250, 4500), (2450, 4500), (3200, 4350), (4000, 4150), (4700, 3800), (5300, 3600), (6050, 3150)]  # ends at Pinecrest station
FERRIES = [[(2100, 4650), (1500, 4550), (1250, 4450)], [(2350, 5100), (1700, 5900), (1350, 6250)], [(1300, 4700), (1250, 5700), (1200, 6100)]]
MONORAIL = blob(4150, 3900, 330, n=8, wobble=0.1, seed=11)
CABLE_CAR = [(5450, 2700), (5600, 1150)]

DISTRICTS = {  # name: (x, y, size)
    "DOWNTOWN": (4150, 3800, 34),
    "OLD TOWN": (3350, 3450, 26),
    "PORT CITY": (2550, 3980, 30),
    "BUSINESS PARK": (5150, 4050, 22),
    "SUBURBS": (3700, 4900, 24),
    "INDUSTRIAL": (2950, 5150, 22),
    "COUNTRYSIDE": (4500, 5950, 28),
    "BEACH + THEME PARK": (4150, 7550, 22),
    "SKYPORT": (6900, 7650, 28),
    "SNOWPEAK": (5950, 600, 32),
    "PINE FOREST": (3900, 2350, 24),
    "THE CANYON": (7200, 4600, 28),
    "QUARRY": (6150, 5450, 20),
    "GULLHAVEN": (2300, 1120, 20),
    "MILLBROOK": (2900, 3080, 18),
    "DUST CREEK": (5850, 4900, 18),
    "DAM + LAKE": (4950, 2950, 20),
    "PINECREST": (6150, 3350, 20),
}
ISLAND_LABELS = {"GULL ISLE": (950, 2950), "CINDER ISLAND": (820, 5150), "PALM KEY": (1150, 6800)}

LANDMARKS = [  # (x, y, label)
    (4150, 3720, "Parcel Tower"), (5600, 1100, "Observatory"), (5000, 2620, "Dam + spillway"),
    (820, 4350, "Volcano"), (4350, 7000, "Rollercoaster"), (2200, 4760, "Cranes + drawbridge"),
    (6250, 5200, "Conveyor"), (400, 5500, "Lighthouse"), (6900, 4700, "Mega-ramp"), (3300, 3350, "Clock tower"),
]

SPOTS = {  # delivery spot samples by class (the real plan has many more; see the targets table)
    "boat": [(2250, 4800), (2000, 4600), (2700, 4680), (3200, 4480), (3700, 4130), (4100, 3770), (4550, 3300),
             (4650, 2050), (5100, 2250), (4800, 2400), (1250, 4450), (1150, 4850), (550, 4800), (1350, 2550),
             (650, 2300), (1350, 6250), (950, 6550), (3700, 7350), (4400, 7300), (2800, 6800), (2075, 1235),
             (2050, 3300), (420, 5420), (2100, 5700)],
    "heli": [(4050, 3700), (4250, 3850), (4100, 4050), (3950, 3900), (5600, 1150), (6600, 850), (7250, 1800),
             (5000, 2620), (820, 4450), (400, 5500), (6250, 5200), (3300, 3350), (5150, 4000), (2550, 4500),
             (4600, 900), (7600, 3000), (2900, 5100)],
    "plane": [(6900, 7200), (1000, 2300), (6300, 1700), (7450, 5050), (4850, 6300)],
    "airdrop": [(3600, 6000), (5200, 6300), (3100, 2000), (7600, 2500), (1100, 6300), (700, 4700), (6700, 5900),
                (2900, 6200), (4600, 1500), (7700, 4200)],
    "snow": [(5600, 1150), (5300, 1400), (5900, 1500), (6300, 1400), (4900, 1200), (4600, 900), (6800, 1300),
             (7000, 1250), (5150, 2150), (6600, 850)],
    "offroad": [(6600, 4100), (7000, 3900), (7400, 4300), (7600, 5000), (6250, 5200), (6500, 4800), (7200, 5300),
                (3800, 6400), (4900, 6600), (3000, 7000)],
    "freight": [(2350, 4450), (2700, 4400), (2950, 5250), (3150, 5050), (6250, 5300), (6800, 6930), (5150, 4150),
                (4200, 5900), (6100, 3100)],
}
SPOT_STYLE = {  # colour, shape, legend text
    "boat": ((40, 120, 255), "square", "Boat / hovercraft drop"),
    "heli": ((170, 70, 230), "diamond", "Helipad, roof or summit (rope drop)"),
    "plane": ((255, 120, 20), "strip", "Airstrip (land and hand over)"),
    "airdrop": ((255, 120, 20), "ring", "Airdrop target"),
    "snow": ((255, 255, 255), "circle", "Snow address (snowmobile)"),
    "offroad": ((150, 90, 40), "triangle", "Off-road drop (monster truck, stunt bike)"),
    "freight": ((40, 40, 40), "square", "Loading bay (van, truck, semi)"),
}


# ---------------------------------------------------------------- terrain
def value_noise(n, cells, seed):
    g = np.random.default_rng(seed).random((cells, cells)).astype(np.float32)
    return np.asarray(Image.fromarray(g, "F").resize((n, n), Image.BICUBIC), dtype=np.float32)  # float: 8-bit bands


FIELDS = {}  # the last terrain() call's raw fields, at PX x PX


def terrain():
    n = PX
    ys, xs = np.mgrid[0:n, 0:n].astype(np.float32) / S
    land = Image.new("L", (n, n), 0)
    d = ImageDraw.Draw(land)
    d.polygon([P(*p) for p in catmull(MAINLAND, closed=True)], fill=255)
    for pts in ISLANDS.values():
        d.polygon([P(*p) for p in catmull(pts, closed=True)], fill=255)
    water = Image.new("L", (n, n), 0)
    dw = ImageDraw.Draw(water)
    for pond in (LAKE, TARN):
        dw.polygon([P(*p) for p in catmull(pond, closed=True)], fill=255)
    for line, wid in ((RIVER, 70), (CREEK, 18)):
        dw.line([P(*p) for p in catmull(line)], fill=255, width=int(wid * S * 2), joint="curve")
    landf = np.asarray(land, dtype=np.float32) / 255 * (1 - np.asarray(water, dtype=np.float32) / 255)
    shore = np.asarray(Image.fromarray((landf * 255).astype(np.uint8)).filter(ImageFilter.GaussianBlur(14)), dtype=np.float32) / 255

    h = np.zeros((n, n), np.float32)
    for px_, py_, amp, r in PEAKS:
        h += amp * np.exp(-((xs - px_) ** 2 + (ys - py_) ** 2) / (2 * r * r))
    h += 0.6 * np.exp(-((xs - 820) ** 2 + (ys - 4450) ** 2) / (2 * 260**2))  # volcano
    noise = value_noise(n, 10, 1) * 0.7 + value_noise(n, 26, 2) * 0.3  # broad, hill-sized only: fine noise reads as fake
    h = h * (0.75 + 0.5 * noise) + noise * 0.08
    canyon = Image.new("L", (n, n), 0)
    ImageDraw.Draw(canyon).line([P(*p) for p in catmull(CANYON)], fill=255, width=int(220 * S), joint="curve")
    canyonf = np.asarray(canyon.filter(ImageFilter.GaussianBlur(10)), dtype=np.float32) / 255
    h = h - canyonf * 0.25 + 0.12 * np.exp(-((xs - DESERT[0]) ** 2 + (ys - DESERT[1]) ** 2) / (2 * 900**2)) * noise

    desert = np.clip(1.6 - np.hypot(xs - DESERT[0], ys - DESERT[1]) / DESERT[2], 0, 1)
    grass = np.array([118, 178, 92]) * (0.9 + 0.2 * noise[..., None])
    forest = np.array([62, 128, 70])
    sand = np.array([232, 210, 150])
    dsert = np.array([214, 160, 100])
    rock = np.array([140, 132, 124])
    snow = np.array([246, 248, 252])
    col = grass.copy()
    forest_mask = np.clip((value_noise(n, 14, 3) - 0.5) * 3, 0, 1) * np.clip(1 - desert * 2, 0, 1) * np.clip((h - 0.12) * 5, 0, 1)
    col = col * (1 - forest_mask[..., None]) + forest * forest_mask[..., None]
    col = col * (1 - desert[..., None]) + dsert * desert[..., None]
    rockm = np.clip((h - 0.55) * 5, 0, 1)
    col = col * (1 - rockm[..., None]) + rock * rockm[..., None]
    snowm = np.clip((h - 0.78) * 6, 0, 1)
    col = col * (1 - snowm[..., None]) + snow * snowm[..., None]
    beach = np.clip((0.75 - shore) * 4, 0, 1) * (1 - rockm)
    col = col * (1 - beach[..., None]) + sand * beach[..., None]

    gy, gx = np.gradient(h)
    shade = np.clip(1 + (-gx - gy) * 140, 0.7, 1.25)
    col = col * shade[..., None]
    deep = np.array([38, 92, 170])
    shallow = np.array([90, 175, 225])
    wat = deep * (1 - shore[..., None] * 1.3).clip(0, 1) + shallow * (shore[..., None] * 1.3).clip(0, 1)
    out = col * landf[..., None] + wat * (1 - landf[..., None])
    FIELDS.update(h=h, land=np.asarray(land, dtype=np.float32) / 255, water=np.asarray(water, dtype=np.float32) / 255,
                  forest=forest_mask, desert=desert, rock=rockm, snow=snowm, beach=beach)  # for world_export.py
    return Image.fromarray(np.clip(out, 0, 255).astype(np.uint8), "RGB"), landf, land


# ---------------------------------------------------------------- drawing
def font(size):
    return ImageFont.truetype(FONT, size)


def label(d, x, y, text, size, fill=(255, 255, 255), stroke=(25, 30, 45), anchor="mm"):
    d.text((x, y), text, font=font(size), fill=fill, stroke_width=max(2, size // 8), stroke_fill=stroke, anchor=anchor)


def dashed(d, pts, fill, width, dash=10, gap=8):
    run, on = 0.0, True
    for a, b in zip(pts, pts[1:]):
        seg = math.dist(a, b)
        t = 0.0
        while t < seg:
            step = min((dash if on else gap) - run, seg - t)
            if on:
                d.line([(a[0] + (b[0] - a[0]) * t / seg, a[1] + (b[1] - a[1]) * t / seg),
                        (a[0] + (b[0] - a[0]) * (t + step) / seg, a[1] + (b[1] - a[1]) * (t + step) / seg)], fill=fill, width=width)
            t += step
            run += step
            if run >= (dash if on else gap) - 1e-6:
                run, on = 0.0, not on


FORESTS = [(3950, 2250, 560, 900), (2900, 1900, 380, 380), (4600, 1500, 300, 220), (2600, 3600, 260, 180),
           (820, 4600, 220, 90), (950, 2500, 160, 50), (3300, 6400, 220, 120)]  # (x, y, radius, trees)
TOWNS = []  # (x, y, r) of every town drawn, so roadside life stays outside them


def town(d, cx, cy, r, count, seed, grid_angle=None, colour=(236, 232, 224)):
    """Building footprints, hand-tuned per district: a skewed grid downtown, scattered elsewhere."""
    TOWNS.append((cx, cy, r))
    g = random.Random(seed)
    for _ in range(count):
        a = g.uniform(0, math.tau)
        rr = r * min(1.5, abs(g.gauss(0, 0.62)))  # dense core, thinning edge: no district stops at a hard line
        x, y = cx + math.cos(a) * rr, cy + math.sin(a) * rr
        w, h = g.uniform(30, 90), g.uniform(30, 90)
        ang = grid_angle if grid_angle is not None else g.uniform(0, math.pi)
        c, s = math.cos(ang), math.sin(ang)
        corners = [(x + c * dx - s * dy, y + s * dx + c * dy) for dx, dy in ((-w, -h), (w, -h), (w, h), (-w, h))]
        shade = g.randint(-18, 8)
        d.polygon([P(*p) for p in corners], fill=tuple(max(0, min(255, v + shade)) for v in colour), outline=(120, 118, 115))


def woods(img, d, landf):
    """Trees in the open land between districts, thickest where the terrain is already forest-dark: the space
    between roads is woodland, hedgerows and copses, never bare grass."""
    g = random.Random(33)
    px = img.load()
    # copses and woods with open ground between them: evenly sprinkled trees read as noise, not land
    spots = []
    for fx, fy, fr, count in FORESTS:  # hand-placed woodland: dense, with the trees thinning at the edge
        spots += [(fx + g.gauss(0, fr / 2), fy + g.gauss(0, fr / 2)) for _ in range(count)]
    for _ in range(520):
        cx_, cy_ = g.uniform(0, W), g.uniform(0, W)
        n = g.randint(6, 30)
        rad = g.uniform(60, 200)
        spots += [(cx_ + g.gauss(0, rad / 2), cy_ + g.gauss(0, rad / 2)) for _ in range(n)]
    for x, y in spots:
        if not (0 <= x < W and 0 <= y < W):
            continue
        if landf[int(y * S), int(x * S)] < 0.5 or any(math.dist((x, y), (tx, ty)) < tr * 1.1 for tx, ty, tr in TOWNS):
            continue
        r_, g_, b_ = px[int(x * S), int(y * S)]
        if not (g_ > r_ + 25 and g_ > b_ + 25):
            continue  # not grass or forest: rock, snow, desert, sand, fields
        if g.random() > (1.25 - g_ / 200):  # darker green (forest) gets more trees
            continue
        r = g.uniform(7, 14) * S
        cx, cy = P(x, y)
        d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(48, 104, 56), outline=(34, 76, 40))


def roadside(d, landf):
    """Life along the roads between districts: farmsteads, cottages, petrol stations and tree clumps, so the
    gaps read as countryside someone lives in, not empty space between two blobs."""
    g = random.Random(21)
    for name, (style, pts) in ROADS.items():
        if style == "trail":
            continue
        closed = pts[-1] == "closed"
        line = catmull([p for p in pts if p != "closed"], closed=closed)
        walked, nxt = 0.0, g.uniform(80, 220)
        for a, b in zip(line, line[1:]):
            walked += math.dist(a, b)
            if walked < nxt:
                continue
            nxt = walked + g.uniform(150, 330)
            x, y = b
            if any(math.dist((x, y), (tx, ty)) < tr * 1.25 for tx, ty, tr in TOWNS):
                continue
            nx, ny = -(b[1] - a[1]), b[0] - a[0]
            k = math.hypot(nx, ny) or 1
            side = g.choice((-1, 1))
            off = g.uniform(55, 90)
            px_, py_ = x + nx / k * off * side, y + ny / k * off * side
            if not (0 <= px_ < W and 0 <= py_ < W) or landf[int(py_ * S), int(px_ * S)] < 0.5:
                continue
            roll = g.random()
            ang = math.atan2(b[1] - a[1], b[0] - a[0])
            c, s_ = math.cos(ang), math.sin(ang)

            def box(cx, cy, w, h, fill):
                pts_ = [(cx + c * dx - s_ * dy, cy + s_ * dx + c * dy) for dx, dy in ((-w, -h), (w, -h), (w, h), (-w, h))]
                d.polygon([P(*p) for p in pts_], fill=fill, outline=(110, 100, 90))

            if roll < 0.12 and style in ("motorway", "main"):  # petrol station
                box(px_, py_, 40, 26, (245, 245, 245))
                box(px_ + c * 30, py_ + s_ * 30, 14, 10, (220, 60, 50))
            elif roll < 0.5:  # farmstead: house and barn
                box(px_, py_, 22, 16, (236, 222, 196))
                box(px_ + c * 45 - s_ * 25 * side, py_ + s_ * 45 + c * 25 * side, 30, 18, (170, 70, 55))
            elif roll < 0.75:  # cottage with a garden
                box(px_, py_, 16, 13, (240, 230, 214))
            # and always some trees around it
            for _ in range(g.randint(2, 5)):
                tx, ty = px_ + g.uniform(-90, 90), py_ + g.uniform(-90, 90)
                r = g.uniform(9, 16) * S
                cx, cy = P(tx, ty)
                d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(52, 112, 60), outline=(35, 80, 42))


def main(out):
    img, landf, land = terrain()
    d = ImageDraw.Draw(img)

    # canyon floor and walls, drawn over the terrain so it reads as a cut
    canyon = [P(*p) for p in catmull(CANYON)]
    layer = Image.new("RGBA", img.size, (0, 0, 0, 0))
    dl = ImageDraw.Draw(layer)
    for colour, width in (((120, 62, 40, 255), 250), ((196, 120, 76, 255), 150)):
        dl.line(canyon, fill=colour, width=int(width * S), joint="curve")
        r = width * S / 2
        for cx, cy in (canyon[0], canyon[-1]):
            dl.ellipse([cx - r, cy - r, cx + r, cy + r], fill=colour)
    img.paste(layer.filter(ImageFilter.GaussianBlur(4)), (0, 0), layer.filter(ImageFilter.GaussianBlur(4)))
    d = ImageDraw.Draw(img)

    # farm fields
    g = random.Random(4)
    for _ in range(70):
        x, y = g.uniform(3300, 5600), g.uniform(5300, 6900)
        if landf[int(y * S), int(x * S)] < 0.5:
            continue
        ang = g.uniform(-0.3, 0.3)
        w, h = g.uniform(80, 200), g.uniform(60, 160)
        c, s = math.cos(ang), math.sin(ang)
        pts = [(x + c * dx - s * dy, y + s * dx + c * dy) for dx, dy in ((-w, -h), (w, -h), (w, h), (-w, h))]
        d.polygon([P(*p) for p in pts], fill=g.choice([(196, 186, 92), (150, 190, 80), (175, 140, 90), (205, 200, 120)]), outline=(120, 140, 70))

    # towns (hand-set density and grain per district)
    town(d, 4150, 3900, 430, 420, 1, grid_angle=0.18, colour=(210, 214, 224))
    town(d, 3300, 3400, 300, 90, 2, colour=(226, 200, 170))
    town(d, 2550, 4450, 330, 110, 3, grid_angle=-0.1, colour=(200, 205, 210))
    town(d, 5150, 4100, 250, 30, 4, grid_angle=0.18, colour=(225, 225, 230))
    town(d, 3700, 4850, 330, 120, 5, colour=(240, 228, 210))
    town(d, 2950, 5150, 260, 40, 6, grid_angle=0.0, colour=(190, 190, 195))
    town(d, 2240, 1360, 150, 30, 7, colour=(235, 220, 200))  # Gullhaven: on the sea, with a harbour
    town(d, 6150, 3150, 180, 45, 8, colour=(220, 200, 180))
    town(d, 1000, 2450, 160, 22, 9, colour=(240, 230, 215))
    town(d, 1150, 6350, 120, 14, 10, colour=(240, 230, 215))
    town(d, 4300, 7150, 300, 40, 11, colour=(250, 225, 200))
    town(d, 5550, 1250, 160, 14, 12, colour=(205, 180, 150))
    town(d, 2900, 2860, 150, 26, 13, colour=(236, 222, 200))  # Millbrook
    town(d, 5850, 4680, 120, 16, 14, colour=(230, 200, 160))  # Dust Creek: diner, motel, ranch

    # rivers and lakes again, over the towns, so they run unbroken to the sea
    water = Image.new("RGB", img.size, (64, 140, 210))
    cut = Image.new("L", img.size, 0)  # only over land: the sea already has the river mouth
    dc = ImageDraw.Draw(cut)
    for pond in (LAKE, TARN):
        dc.polygon([P(*p) for p in catmull(pond, closed=True)], fill=255)
    for line, wid in ((RIVER, 70), (CREEK, 18)):
        dc.line([P(*p) for p in catmull(line)], fill=255, width=int(wid * S * 2), joint="curve")
    img.paste(water, (0, 0), Image.fromarray(np.minimum(np.asarray(cut), np.asarray(land))))

    woods(img, d, landf)
    roadside(d, landf)

    # airfield
    # two runways south of the terminal, clear of every road
    for (x0, y0, x1, y1) in ((6100, 7200, 7700, 7200), (6200, 7550, 7600, 7380)):
        d.line([P(x0, y0), P(x1, y1)], fill=(70, 72, 78), width=int(110 * S))
        dashed(d, [P(x0, y0), P(x1, y1)], (250, 250, 250), 2, 8, 8)
    d.rectangle([P(6700, 6835), P(7300, 7000)], fill=(200, 200, 205), outline=(90, 90, 95))  # terminal
    d.line([P(7000, 7000), P(7000, 7200), P(6950, 7460)], fill=(90, 92, 98), width=int(40 * S))  # taxiway

    # roads
    styles = {
        "motorway": ((60, 62, 70), 70, (250, 200, 40)),
        "main": ((80, 82, 90), 46, None),
        "mountain": ((95, 92, 90), 38, None),
        "lane": ((150, 130, 100), 30, None),
    }
    loose = snap_roads()
    if loose:
        raise SystemExit(f"roads that end in nowhere: {loose}")
    decks = []
    for _, (style, pts) in ROADS.items():
        closed = pts and pts[-1] == "closed"
        pts = [p for p in pts if p != "closed"]
        line = [P(*p) for p in catmull(pts, closed=closed)]
        if closed:
            line.append(line[0])
        if style == "trail":
            dashed(d, line, (120, 80, 40), 3, 7, 6)
            continue
        colour, width, edge = styles[style]
        w = int(width / UNIT * S)  # road widths are real studs
        d.line(line, fill=(30, 30, 35), width=w + 4, joint="curve")
        d.line(line, fill=colour, width=w, joint="curve")
        for a_, b_ in zip(line, line[1:]):  # over water: a bridge deck
            mx, my = int((a_[0] + b_[0]) / 2), int((a_[1] + b_[1]) / 2)
            if 0 <= mx < PX and 0 <= my < PX and landf[my, mx] < 0.5:
                decks.append((a_, b_, w))
        if edge:
            dashed(d, line, edge, 2, 12, 10)
    for a_, b_, w in decks:
        d.line([a_, b_], fill=(30, 30, 35), width=w + 10)
    for a_, b_, w in decks:
        d.line([a_, b_], fill=(214, 214, 220), width=w + 2)
    for _, pts in BRIDGES:
        d.line([P(*p) for p in pts], fill=(30, 30, 35), width=int(46 / UNIT * S) + 6)
        d.line([P(*p) for p in pts], fill=(200, 200, 205), width=int(46 / UNIT * S))

    rail = [P(*p) for p in catmull(RAIL)]
    d.line(rail, fill=(40, 40, 40), width=5)
    dashed(d, rail, (245, 245, 245), 3, 8, 8)
    mono = [P(*p) for p in catmull(MONORAIL, closed=True)]
    d.line(mono + [mono[0]], fill=(230, 60, 160), width=4)
    for f in FERRIES:
        dashed(d, [P(*p) for p in catmull(f)], (230, 245, 255), 3, 10, 8)
    dashed(d, [P(*p) for p in CABLE_CAR], (230, 60, 60), 3, 4, 4)

    # delivery spots
    for kind, pts in SPOTS.items():
        colour, shape, _ = SPOT_STYLE[kind]
        for x, y in pts:
            cx, cy = P(x, y)
            r = 7
            if shape == "square":
                d.rectangle([cx - r, cy - r, cx + r, cy + r], fill=colour, outline=(255, 255, 255), width=2)
            elif shape == "diamond":
                d.polygon([(cx, cy - r - 2), (cx + r + 2, cy), (cx, cy + r + 2), (cx - r - 2, cy)], fill=colour, outline=(255, 255, 255))
            elif shape == "circle":
                d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=colour, outline=(40, 60, 90), width=2)
            elif shape == "ring":
                d.ellipse([cx - r - 3, cy - r - 3, cx + r + 3, cy + r + 3], outline=colour, width=4)
                d.ellipse([cx - 2, cy - 2, cx + 2, cy + 2], fill=colour)
            elif shape == "triangle":
                d.polygon([(cx, cy - r - 2), (cx + r + 2, cy + r), (cx - r - 2, cy + r)], fill=colour, outline=(255, 255, 255))
            elif shape == "strip":
                d.rectangle([cx - 22, cy - 5, cx + 22, cy + 5], fill=(60, 60, 66), outline=colour, width=3)

    # labels
    for name, (x, y, size) in DISTRICTS.items():
        label(d, *P(x, y), name, size)
    for name, (x, y) in ISLAND_LABELS.items():
        label(d, *P(x, y), name, 22)
    for x, y, text in LANDMARKS:
        cx, cy = P(x, y)
        d.ellipse([cx - 5, cy - 5, cx + 5, cy + 5], fill=(255, 215, 0), outline=(40, 40, 40), width=2)
        label(d, cx + 9, cy - 12, text, 15, fill=(255, 240, 180), anchor="lm")
    label(d, *P(5200, 1950), "Cable car", 14, fill=(255, 200, 200))
    label(d, *P(1500, 1500), "OPEN SEA", 30, fill=(200, 230, 255), stroke=(30, 70, 130))
    label(d, *P(2900, 7700), "SOUTH BAY", 24, fill=(200, 230, 255), stroke=(30, 70, 130))

    # hubs
    for name, (x, y) in HUBS.items():
        cx, cy = P(x, y)
        d.ellipse([cx - 26, cy - 26, cx + 26, cy + 26], fill=(255, 140, 0), outline=(255, 255, 255), width=4)
        star = [(cx + math.cos(a) * (16 if i % 2 == 0 else 7), cy + math.sin(a) * (16 if i % 2 == 0 else 7))
                for i, a in enumerate(-math.pi / 2 + k * math.pi / 5 for k in range(10))]
        d.polygon(star, fill=(255, 255, 255))
        label(d, cx, cy + 40, name.upper(), 22, fill=(255, 200, 80))

    # frame: compass, scale, draft stamp
    cx, cy = PX - 70, 80
    d.polygon([(cx, cy - 45), (cx + 15, cy), (cx, cy - 8), (cx - 15, cy)], fill=(255, 255, 255), outline=(30, 30, 30))
    label(d, cx, cy + 18, "N", 24)
    x0, y0 = 60, PX - 60
    d.rectangle([x0, y0, x0 + 1000 / UNIT * S, y0 + 10], fill=(255, 255, 255), outline=(30, 30, 30), width=2)
    d.rectangle([x0, y0, x0 + 500 / UNIT * S, y0 + 10], fill=(30, 30, 30))
    label(d, x0, y0 - 18, "0", 16, anchor="mm")
    label(d, x0 + 1000 / UNIT * S, y0 - 18, "1,000 studs", 16, anchor="mm")

    # legend panel
    full = Image.new("RGB", (PX + PANEL, PX), (24, 27, 38))
    full.paste(img, (0, 0))
    d = ImageDraw.Draw(full)
    x = PX + 40
    d.text((x, 40), "RAGDOLL COURIERS", font=font(42), fill=(255, 140, 0))
    d.text((x, 92), "World map: draft 3", font=font(34), fill=(255, 255, 255))
    d.text((x, 136), "6,000 x 6,000 studs, one streamed place", font=font(20), fill=(180, 185, 200))
    d.line([(x, 175), (x + PANEL - 80, 175)], fill=(255, 140, 0), width=3)
    y = 200
    d.text((x, y), "ROUTES", font=font(22), fill=(255, 200, 80))
    y += 38
    rows = [
        ("motorway", "Motorway + ring road"), ("main", "Main road"), ("mountain", "Mountain road / switchbacks"),
        ("lane", "Country lane"), ("trail", "Dirt or snow trail"), ("rail", "Railway"), ("mono", "Monorail"),
        ("ferry", "Ferry / boat lane"), ("cable", "Cable car"),
    ]
    for key, text in rows:
        a, b = (x, y + 12), (x + 70, y + 12)
        if key in styles:
            colour, width, edge = styles[key]
            d.line([a, b], fill=(30, 30, 35), width=int(width / UNIT * S) + 4)
            d.line([a, b], fill=colour, width=int(width / UNIT * S))
            if edge:
                dashed(d, [a, b], edge, 2, 12, 10)
        elif key == "trail":
            dashed(d, [a, b], (120, 80, 40), 3, 7, 6)
        elif key == "rail":
            d.line([a, b], fill=(40, 40, 40), width=5)
            dashed(d, [a, b], (245, 245, 245), 3, 8, 8)
        elif key == "mono":
            d.line([a, b], fill=(230, 60, 160), width=4)
        elif key == "ferry":
            d.rectangle([a[0], a[1] - 8, b[0], b[1] + 8], fill=(60, 120, 190))
            dashed(d, [a, b], (230, 245, 255), 3, 10, 8)
        elif key == "cable":
            dashed(d, [a, b], (230, 60, 60), 3, 4, 4)
        d.text((x + 90, y), text, font=font(20), fill=(230, 232, 240))
        y += 34
    y += 14
    d.text((x, y), "DELIVERY SPOTS (samples)", font=font(22), fill=(255, 200, 80))
    y += 38
    for kind, (colour, shape, text) in SPOT_STYLE.items():
        cx, cy = x + 35, y + 12
        r = 8
        if shape == "square":
            d.rectangle([cx - r, cy - r, cx + r, cy + r], fill=colour, outline=(255, 255, 255), width=2)
        elif shape == "diamond":
            d.polygon([(cx, cy - r - 2), (cx + r + 2, cy), (cx, cy + r + 2), (cx - r - 2, cy)], fill=colour, outline=(255, 255, 255))
        elif shape == "circle":
            d.ellipse([cx - r, cy - r, cx + r, cy + r], fill=colour, outline=(40, 60, 90), width=2)
        elif shape == "ring":
            d.ellipse([cx - r - 3, cy - r - 3, cx + r + 3, cy + r + 3], outline=colour, width=4)
        elif shape == "triangle":
            d.polygon([(cx, cy - r - 2), (cx + r + 2, cy + r), (cx - r - 2, cy + r)], fill=colour, outline=(255, 255, 255))
        elif shape == "strip":
            d.rectangle([cx - 22, cy - 5, cx + 22, cy + 5], fill=(60, 60, 66), outline=colour, width=3)
        d.text((x + 90, y), text, font=font(20), fill=(230, 232, 240))
        y += 34
    y += 14
    d.text((x, y), "OTHER", font=font(22), fill=(255, 200, 80))
    y += 38
    cx, cy = x + 35, y + 14
    d.ellipse([cx - 16, cy - 16, cx + 16, cy + 16], fill=(255, 140, 0), outline=(255, 255, 255), width=3)
    d.text((x + 90, y), "Hub: spawn, job board, Wobble Works", font=font(20), fill=(230, 232, 240))
    y += 42
    cx, cy = x + 35, y + 12
    d.ellipse([cx - 6, cy - 6, cx + 6, cy + 6], fill=(255, 215, 0), outline=(40, 40, 40), width=2)
    d.text((x + 90, y), "Landmark / set piece", font=font(20), fill=(230, 232, 240))
    y += 50
    notes = [
        "Every road, coast and spot on this map is",
        "placed by hand. The generator only fills",
        "buildings and props along them.",
        "",
        "Spots shown are samples: the targets per",
        "vehicle class are in the vault plan",
        "(World Map.md).",
        "",
        "DRAFT: for the owner's sign-off before",
        "the greybox build.",
    ]
    for line in notes:
        d.text((x, y), line, font=font(19), fill=(170, 176, 195))
        y += 27
    full.save(out)
    print("wrote", out, full.size)


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "vault/World/world_draft.png")
