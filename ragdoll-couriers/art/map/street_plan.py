"""Street-level plans for the step 8 world (World Map draft 3): Downtown, Port City and Pinecrest, plus the hub plaza.

    python art/map/street_plan.py          # writes vault/World/plan_<sheet>.png and prints the counts

Streets, plazas, parks, quays and landmarks are placed by hand, in the world draft's frame (plan units: one unit
is world_draft.UNIT studs). Buildings are the only generated part: they line each street side, frontage by frontage,
and never overlap a street, the water, a plaza or each other. Every building is an address (its door faces the
street); tall roofs are heli drops; quays and piers are boat drops; warehouses are loading bays.

The script fails if a street ends without meeting another street, a plaza or the ring road, so nothing on a sheet
is a road to nowhere.
"""

import math
import random
import sys

import numpy as np
from PIL import Image, ImageDraw, ImageFont

import world_draft as w

UNIT = w.UNIT
FONT = w.FONT


def U(studs):
    """Studs to plan units."""
    return studs / UNIT


# street kinds: total width in studs (road plus pavements), colour, how far buildings sit back from the kerb
KINDS = {
    "motorway": (70, (60, 62, 70)),
    "avenue": (44, (78, 80, 88)),
    "street": (32, (92, 94, 102)),
    "lane": (24, (120, 112, 100)),
    "alley": (14, (138, 130, 120)),
    "quay": (26, (150, 140, 125)),
}


def local(c, angle):
    """A skewed street grid's local frame: (u, v) to world plan units."""
    ca, sa = math.cos(angle), math.sin(angle)
    return lambda u, v: (c[0] + u * ca - v * sa, c[1] + u * sa + v * ca)


def dense(pts, step=8.0):
    out = [pts[0]]
    for a, b in zip(pts, pts[1:]):
        n = max(1, int(math.dist(a, b) / step))
        out += [(a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n) for i in range(1, n + 1)]
    return out


def inside(p, poly):
    x, y = p
    hit = False
    for (x1, y1), (x2, y2) in zip(poly, poly[1:] + poly[:1]):
        if (y1 > y) != (y2 > y) and x < x1 + (y - y1) * (x2 - x1) / (y2 - y1):
            hit = not hit
    return hit


RIVER_DRAW = w.catmull(w.RIVER)  # smooth, for drawing and quays
RIVER_LINE = dense(RIVER_DRAW, 6)  # dense, for distance checks
RIVER_HALF = 70  # plan units: world_draft draws the river 140 units wide


def river_dist(p):
    return min(math.dist(p, q) for q in RIVER_LINE[:: 2])


def simplify(pts, eps=0.8):
    """Ramer-Douglas-Peucker: wide PIL lines through hundreds of tiny collinear steps draw spikes at every joint."""
    if len(pts) < 3:
        return list(pts)
    if math.dist(pts[0], pts[-1]) < 1e-6:  # a closed loop: split it, or every point is "on the line"
        m = len(pts) // 2
        return simplify(pts[: m + 1], eps)[:-1] + simplify(pts[m:], eps)
    (x1, y1), (x2, y2) = pts[0], pts[-1]
    L_ = math.hypot(x2 - x1, y2 - y1) or 1e-9
    i, dmax = 0, -1.0
    for j in range(1, len(pts) - 1):
        x0, y0 = pts[j]
        dd = abs((y2 - y1) * x0 - (x2 - x1) * y0 + x2 * y1 - y2 * x1) / L_
        if dd > dmax:
            i, dmax = j, dd
    if dmax <= eps:
        return [pts[0], pts[-1]]
    return simplify(pts[: i + 1], eps)[:-1] + simplify(pts[i:], eps)


def offset(line, d):
    out = []
    for i, p in enumerate(line):
        a = line[max(0, i - 1)]
        b = line[min(len(line) - 1, i + 1)]
        tx, ty = b[0] - a[0], b[1] - a[1]
        k = math.hypot(tx, ty) or 1
        out.append((p[0] - ty / k * d, p[1] + tx / k * d))
    return out


# ---------------------------------------------------------------- the sheets (all hand-placed)
RING = w.catmull([p for p in w.ROADS["ring"][1] if p != "closed"], closed=True)
RING_POLY = RING[:]


def downtown():
    c, ang = (4150, 3900), 0.18
    L = local(c, ang)
    S_ = []  # (name, kind, points, bridge)

    def st(name, kind, uv, bridge=False):
        # ends at 550+ are meant to reach the ring road: run them out past it and let the ring clip them
        if kind != "alley":
            uv = [tuple(math.copysign(1100, x) if abs(x) >= 550 else x for x in p) for p in uv]
        S_.append((name, kind, [L(*p) for p in uv], bridge))

    # The river cuts Downtown corner to corner (south-west to north-east), so there are two banks: the old north-west
    # bank (Old Quarter) and the new south-east bank (the tower and the hub). Avenues bridge it; side streets stop at
    # the quays. Avenues are unevenly spaced, as a real centre grew, not a ruled grid.
    st("Old Quarter Avenue", "avenue", [(-470, -700), (-470, 700)], True)
    st("Tower Avenue", "avenue", [(-150, -760), (-150, 760)], True)
    st("Market Avenue", "avenue", [(170, -760), (170, 250)], True)
    st("East Avenue", "avenue", [(480, -700), (480, 700)], True)
    st("North Street", "avenue", [(-760, -430), (760, -430)], True)
    st("Central Boulevard", "avenue", [(-760, -120), (760, -120)], True)
    st("Hub Boulevard", "avenue", [(-760, 210), (760, 210)], True)
    st("South Street", "avenue", [(-700, 480), (700, 480)], False)
    # side streets, some broken by the plazas and the park, so blocks vary in size
    st("Cooper Street", "street", [(-320, -650), (-320, 650)], False)
    st("Bell Street", "street", [(10, -700), (10, -280)], False)
    st("Wharf Street", "street", [(330, -650), (330, -330)], False)
    st("Wharf Street south", "street", [(330, -120), (330, 650)], False)
    st("Cross Street", "street", [(-760, -280), (170, -280)], False)
    st("Mill Street", "street", [(-470, 50), (480, 50)], False)
    st("Lantern Street", "street", [(-760, 340), (60, 340)], False)
    st("Lantern Street east", "street", [(320, 340), (760, 340)], False)
    st("Old Quarter Lane", "lane", [(-620, -600), (-620, 600)], False)
    st("Rope Walk", "lane", [(620, -560), (620, 560)], False)
    # alleys through the deepest blocks
    for uv in ([(-390, -430), (-390, -280)], [(-240, -430), (-240, -280)], [(400, 50), (400, 210)],
               [(-560, 210), (-560, 340)], [(250, 210), (250, 50)]):
        st("alley", "alley", uv, False)

    plazas = [
        ("Parcel Tower Plaza", [L(u, v) for u, v in ((200, -330), (460, -330), (460, -160), (200, -160))], (210, 205, 195)),
        ("Hubtown Hub", [L(u, v) for u, v in ((70, 270), (310, 270), (310, 430), (70, 430))], (236, 196, 120)),
    ]
    parks = [("Market Gardens", [L(u, v) for u, v in ((10, 50), (170, 50), (170, 210), (10, 210))])]
    quays = [("North Quay", offset(RIVER_DRAW, RIVER_HALF + U(16))), ("South Quay", offset(RIVER_DRAW, -(RIVER_HALF + U(16))))]
    tower = L(330, -245)
    landmarks = [
        ("Parcel Tower", tower, "tower", U(46)),
        ("Spiral car park", L(-450, -250), "spiral", U(34)),
        ("Monorail: Tower stop", L(380, -390), "station", U(14)),
        ("Monorail: Market stop", L(300, 120), "station", U(14)),
        ("Monorail: Mill stop", L(-400, 120), "station", U(14)),
        ("Subway", L(-470, -430), "subway", U(9)),
        ("Subway", L(480, 210), "subway", U(9)),
        ("Subway", L(-150, 480), "subway", U(9)),
        ("Wobble Works", L(240, 340), "garage", U(40)),
    ]

    def height(p):
        d = math.dist(p, tower)
        floors = 3 + 34 * math.exp(-((d / 520) ** 2))
        if river_dist(p) < 260:
            floors += 5
        return floors

    def boundary(p):
        return inside(p, RING_POLY) and min(math.dist(p, q) for q in RING[::3]) > U(58)

    return dict(
        name="downtown", title="Downtown and Hubtown Hub", centre=(4150, 3930), radius=980, streets=S_,
        plazas=plazas, parks=parks, quays=quays, landmarks=landmarks, height=height, boundary=boundary,
        fill=True, street_area=lambda p: inside(p, RING_POLY), frontage=(U(34), U(70)), depth=(U(40), U(80)), setback=U(3), grain=ang, colour=(206, 212, 224),
        context=["ring", "west motorway", "east motorway", "south motorway", "old town lane"],
    )


def port_city():
    c, ang = (2600, 4480), -0.12
    L = local(c, ang)
    S_ = []

    def st(name, kind, uv, bridge=False):
        S_.append((name, kind, [L(*p) for p in uv], bridge))

    # north bank: the old harbour town, between the motorway (v -190..-280) and the river; the coast road cuts
    # through it diagonally at u -200..-340 and crosses the river on the drawbridge
    st("Harbour Road", "avenue", [(-260, -60), (430, -60)])
    st("Customs Street", "street", [(-150, -370), (-150, 135)])  # under the motorway
    st("Ship Street", "street", [(40, -185), (40, -60)])
    st("Chandler Street", "street", [(250, -345), (250, 135)])  # under the motorway
    st("Lantern Hill", "street", [(430, -213), (430, 110)])
    st("Net Lane", "lane", [(-300, 90), (-60, 90)])
    st("Net Lane east", "lane", [(180, 90), (430, 90)])
    st("Gull Alley", "alley", [(340, -60), (340, 90)])
    # Upper Town: terraces on the slope above the motorway
    st("Ropery Road", "street", [(-298, -252), (-150, -330), (100, -380), (250, -330), (445, -222)])
    st("Pilot Lane", "lane", [(-245, 5), (-440, -30), (-460, -170), (-375, -272)])
    # south bank: the container port and warehouses, on a ruled grid as real docks are
    st("Dock Road", "avenue", [(-340, 370), (300, 370), (440, 290)])
    st("Berth Road", "street", [(-325, 510), (280, 510)])
    st("Crane Way", "street", [(60, 335), (60, 510)])
    st("Yard Way", "street", [(280, 305), (280, 510)])
    st("Saltpan Lane", "lane", [(-240, 510), (-240, 585), (-100, 605), (60, 585), (60, 510)])
    st("Cold Store Lane", "lane", [(-240, 370), (-240, 510)])

    plazas = [
        ("Harbour Hub", [L(u, v) for u, v in ((-60, -30), (180, -30), (180, 130), (-60, 130))], (236, 196, 120)),
        ("Fish market", [L(u, v) for u, v in ((-250, 95), (-160, 95), (-160, 140), (-250, 140))], (214, 206, 190)),
    ]
    yards = [  # container stacks: drawn as rows, not buildings
        [L(u, v) for u, v in ((90, 400), (250, 400), (250, 485), (90, 485))],
        [L(u, v) for u, v in ((310, 395), (390, 395), (390, 460), (310, 460))],
        [L(u, v) for u, v in ((90, 535), (200, 535), (200, 580), (90, 580))],
    ]
    quays = [("Harbour Quay", offset(RIVER_DRAW, RIVER_HALF + U(16))), ("Dock Quay", offset(RIVER_DRAW, -(RIVER_HALF + U(16))))]
    landmarks = [
        ("Drawbridge", L(-332, 250), "bridge", U(20)),
        ("Crane", L(140, 340), "crane", U(10)),
        ("Crane", L(250, 330), "crane", U(10)),
        ("Crane", L(370, 310), "crane", U(10)),
        ("Ferry pier", L(-500, 200), "pier", U(10)),
        ("Hub slipway", L(50, 150), "slipway", U(12)),
        ("Wobble Works", L(6, 34), "garage", U(40)),
        ("Harbour helipad", L(-430, -110), "helipad", U(22)),
        ("Lighthouse view", L(-560, -120), "station", U(10)),
    ]
    blob = w.blob(2620, 4560, 560, n=12, wobble=0.12, seed=31)

    def height(p):
        return 2 + 4 * random.random()

    def boundary(p):
        return inside(p, blob)

    return dict(
        name="port_city", title="Port City and Harbour Hub", centre=(2580, 4520), radius=720, streets=S_,
        plazas=plazas, parks=[], quays=quays, landmarks=landmarks, height=height, boundary=boundary,
        frontage=(U(30), U(70)), depth=(U(30), U(56)), setback=U(3), grain=ang, colour=(196, 202, 210),
        context=["west motorway", "coast road", "north coast road", "ring"], yards=yards,
        warehouse=lambda p: inside(p, [L(u, v) for u, v in ((-260, 340), (540, 340), (540, 660), (-260, 660))]),
    )


def pinecrest():
    c = (6170, 3260)
    S_ = []

    def st(name, kind, pts, bridge=False):
        S_.append((name, kind, w.catmull(pts), bridge))

    # a mountain town follows the contours: one main street along the slope, steep lanes off it
    st("High Street", "street", [(5860, 3100), (6010, 3220), (6170, 3260), (6330, 3240), (6425, 3185)])
    st("Chapel Lane", "lane", [(6010, 3220), (5990, 3360), (6060, 3470)])
    st("Sawmill Lane", "lane", [(6170, 3260), (6200, 3400), (6300, 3480)])
    st("Lookout Lane", "lane", [(6330, 3240), (6400, 3350), (6380, 3460)])
    st("Upper Lane", "lane", [(6060, 3470), (6180, 3500), (6300, 3480), (6380, 3460)])
    st("Station Road", "street", [(6170, 3260), (6150, 3140), (6110, 3020)])
    st("Pine Row", "alley", [(6250, 3252), (6226, 3330)])
    plazas = [
        ("Ridge Hub", [(6178, 3085), (6375, 3085), (6380, 3230), (6182, 3232)], (236, 196, 120)),
        ("Town square", w.blob(6185, 3330, 45, n=8, wobble=0.1, seed=41), (214, 206, 190)),
    ]
    landmarks = [
        ("Wobble Works", (6238, 3145), "garage", U(40)),
        ("Helipad", (6340, 3135), "helipad", U(22)),
        ("Snowmobile shed", (6030, 3125), "shed", U(20)),
        ("Pinecrest station", (6070, 3070), "station", U(12)),
        ("Sawmill", (6330, 3520), "shed", U(24)),
        ("Chapel", (5950, 3400), "station", U(10)),
    ]
    blob = w.blob(6180, 3290, 330, n=10, wobble=0.15, seed=42)
    reach = w.blob(6180, 3290, 420, n=10, wobble=0.15, seed=42)  # streets run out past the houses to their junctions

    def height(p):
        return 1 + 2 * random.random()

    return dict(
        name="pinecrest", title="Pinecrest and Ridge Hub", centre=(6170, 3250), radius=460, streets=S_,
        plazas=plazas, parks=[], quays=[], landmarks=landmarks, height=height, boundary=lambda p: inside(p, blob),
        street_area=lambda p: inside(p, reach), frontage=(U(24), U(44)), depth=(U(22), U(38)), setback=U(5), grain=None, colour=(226, 206, 180),
        context=["east motorway", "ridge road", "canyon road", "dam road"],
    )


# ---------------------------------------------------------------- generation
class Mask:
    """Occupancy at 2 px per plan unit over a sheet's view."""

    def __init__(self, centre, radius):
        self.o = (centre[0] - radius, centre[1] - radius)
        self.k = 2.0
        n = int(radius * 2 * self.k)
        self.img = Image.new("L", (n, n), 0)
        self.d = ImageDraw.Draw(self.img)

    def px(self, p):
        return ((p[0] - self.o[0]) * self.k, (p[1] - self.o[1]) * self.k)

    def line(self, pts, width):
        self.d.line([self.px(p) for p in simplify(pts)], fill=255, width=max(1, int(width * self.k)), joint="curve")

    def poly(self, pts):
        self.d.polygon([self.px(p) for p in pts], fill=255)

    def free(self, pts):
        xs = [self.px(p)[0] for p in pts]
        ys = [self.px(p)[1] for p in pts]
        x0, y0, x1, y1 = int(min(xs)), int(min(ys)), int(max(xs)) + 1, int(max(ys)) + 1
        if x0 < 0 or y0 < 0 or x1 >= self.img.width or y1 >= self.img.height:
            return False
        test = Image.new("L", (x1 - x0, y1 - y0), 0)
        ImageDraw.Draw(test).polygon([(x - x0, y - y0) for x, y in zip(xs, ys)], fill=255)
        here = np.asarray(self.img.crop((x0, y0, x1, y1)))
        return not np.any((np.asarray(test) > 0) & (here > 0))


def world_roads(names):
    """World roads with each end joined to its junction. The join is a straight stub: run through the spline it
    curls back on itself at this zoom."""
    import copy
    if not hasattr(w, "_unsnapped"):
        w._unsnapped = copy.deepcopy(w.ROADS)
        assert not w.snap_roads()
    orig = w._unsnapped
    out = []
    for n in names:
        style, pts = orig[n]
        snapped = w.ROADS[n][1]
        closed = pts[-1] == "closed"
        line = w.catmull([p for p in pts if p != "closed"], closed=closed)
        if closed:
            line.append(line[0])
        elif snapped != pts:
            if snapped[0] != pts[0]:
                line.insert(0, snapped[0])
            if snapped[-1] != pts[-1]:
                line.append(snapped[-1])
        kind = {"motorway": "motorway", "main": "avenue", "mountain": "street", "lane": "lane"}[style]
        out.append((n, kind, line, True))
    return out


def cut_streets(sheet, land):
    """Clip hand-placed streets to the district and the river (bridges keep going), then check every end meets
    something."""
    pieces = []
    for name, kind, pts, bridge in sheet["streets"]:
        run, wet = [], []
        for p in dense(pts, 6):
            ok = sheet.get("street_area", sheet["boundary"])(p)
            water = river_dist(p) < RIVER_HALF + U(KINDS[kind][0] / 2 + 6)
            if ok and (not water or bridge):
                run.append(p)
                wet.append(water)
            else:
                if len(run) > 1:
                    pieces.append((name, kind, run, wet))
                run, wet = [], []
        if len(run) > 1:
            pieces.append((name, kind, run, wet))
    return [p for p in pieces if sum(math.dist(a, b) for a, b in zip(p[2], p[2][1:])) > U(30)]


def check_ends(sheet, pieces, context):
    targets = [q for _, _, line, _ in pieces for q in line]
    targets += [q for _, _, line, _ in context for q in dense(line, 6)]
    for _, quay in sheet["quays"]:
        targets += [q for q in quay if sheet["boundary"](q)]
    for _, poly, _ in sheet["plazas"]:
        targets += dense(poly + poly[:1], 6)
    for _, poly in sheet["parks"]:
        if poly:
            targets += dense(poly + poly[:1], 6)
    loose = []
    for i, (name, kind, line, _) in enumerate(pieces):
        own = set(line)
        for end in (line[0], line[-1]):
            if river_dist(end) < RIVER_HALF + U(40):
                continue  # ends at a quay road along the river
            near = min((math.dist(end, q) for q in targets if q not in own), default=1e9)
            if near > U(KINDS[kind][0] / 2 + 14):
                loose.append((name, tuple(round(v) for v in end), round(near * UNIT)))
    return loose


def fill_blocks(sheet, mask, land, rng):
    """Back buildings and courtyards in the middle of deep blocks, so a city block is built up, not a ring of
    frontages around a lawn. They aren't addresses (no street door)."""
    out = []
    g = sheet["grain"] or 0.0
    tx, ty = math.cos(g), math.sin(g)
    nx, ny = -ty, tx
    cx, cy = sheet["centre"]
    R = sheet["radius"]
    step = U(14)
    for i in range(int(2 * R / step)):
        for j in range(int(2 * R / step)):
            u, v = -R + i * step, -R + j * step
            x, y = cx + u * tx + v * nx, cy + u * ty + v * ny
            if not sheet["boundary"]((x, y)):
                continue
            for size in (U(rng.uniform(36, 60)), U(28), U(20)):
                c4 = [(x, y), (x + tx * size, y + ty * size), (x + tx * size + nx * size * 0.8, y + ty * size + ny * size * 0.8), (x + nx * size * 0.8, y + ny * size * 0.8)]
                if all(sheet["boundary"](c) for c in c4) and mask.free(c4):
                    grown = [(c[0] - tx * U(2) - nx * U(2), c[1] - ty * U(2) - ny * U(2)) for c in c4]  # keep a gap
                    mask.poly(grown)
                    out.append(dict(corners=c4, floors=max(1, round(sheet["height"]((x, y)) * 0.6)), warehouse=False, area=0))
                    break
    return out


def place_buildings(sheet, pieces, mask, land, rng):
    buildings = []
    order = {"avenue": 0, "street": 1, "quay": 2, "lane": 3, "alley": 4}
    for name, kind, line, wet in sorted(pieces, key=lambda p: order.get(p[1], 5)):
        if kind == "motorway":
            continue
        hw = U(KINDS[kind][0] / 2)
        for side in (-1, 1):
            walked, i = 0.0, 0
            pts = [p for p, wt in zip(line, wet) if not wt]
            if len(pts) < 2:
                continue
            seg = [(a, b) for a, b in zip(pts, pts[1:]) if math.dist(a, b) < U(20)]
            s = rng.uniform(0, U(10))
            total = sum(math.dist(a, b) for a, b in seg)
            while s < total:
                f = rng.uniform(*sheet["frontage"]) * (0.6 if kind in ("alley", "lane") else 1)
                dpt = rng.uniform(*sheet["depth"]) * (0.7 if kind in ("alley", "lane") else 1)
                # find the point s along the street
                acc, here = 0.0, None
                for a, b in seg:
                    L_ = math.dist(a, b)
                    if acc + L_ >= s:
                        t = (s - acc) / L_
                        here = ((a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t), (b[0] - a[0]) / L_, (b[1] - a[1]) / L_)
                        break
                    acc += L_
                if here is None:
                    break
                (px_, py_), tx, ty = here
                nx, ny = -ty * side, tx * side
                if sheet["grain"] is not None and kind != "quay":
                    g = sheet["grain"]  # square to the district grain, not to every wiggle
                    tx2, ty2 = math.cos(g), math.sin(g)
                    if abs(tx * tx2 + ty * ty2) < 0.7:
                        tx2, ty2 = -ty2, tx2
                    if tx * tx2 + ty * ty2 < 0:
                        tx2, ty2 = -tx2, -ty2
                    tx, ty = tx2, ty2
                    nx, ny = -ty * side, tx * side
                off = hw + sheet["setback"]
                q0 = (px_ + nx * off, py_ + ny * off)
                corners = None
                # a plot fills what its block leaves: shallower and narrower until it fits, down to a small shop
                for ff, dd in ((f, dpt), (f, dpt * 0.7), (f, dpt * 0.5), (f * 0.6, dpt * 0.5), (f * 0.6, max(U(16), dpt * 0.35))):
                    c4 = [q0, (q0[0] + tx * ff, q0[1] + ty * ff), (q0[0] + tx * ff + nx * dd, q0[1] + ty * ff + ny * dd), (q0[0] + nx * dd, q0[1] + ny * dd)]
                    ok = all(sheet["boundary"](c) for c in c4)
                    ok = ok and all(land.getpixel((int(c[0] * w.S), int(c[1] * w.S))) > 128 for c in c4)
                    if ok and mask.free(c4):
                        corners, f, dpt = c4, ff, dd
                        break
                if corners:
                    mask.poly(corners)
                    centre = (sum(c[0] for c in corners) / 4, sum(c[1] for c in corners) / 4)
                    floors = max(1, round(sheet["height"](centre) * rng.uniform(0.7, 1.25)))
                    ware = "warehouse" in sheet and sheet["warehouse"](centre)
                    buildings.append(dict(corners=corners, floors=floors, door=(px_ + nx * hw, py_ + ny * hw), warehouse=ware,
                                          area=f * dpt * UNIT * UNIT))
                    s += f + U(rng.choice((0, 0, 2, 6)))
                else:
                    s += U(8)
    return buildings


# ---------------------------------------------------------------- drawing
def render(sheet, base, land):
    rng = random.Random(sheet["name"])
    random.seed(sheet["name"])
    context = world_roads(sheet["context"])
    pieces = cut_streets(sheet, land)
    loose = check_ends(sheet, pieces, context)
    if loose:
        raise SystemExit(f"{sheet['name']}: streets that end in nowhere: {loose}")

    wet = [n for n, poly, _ in sheet["plazas"] if any(river_dist(p) < RIVER_HALF + U(10) for p in poly)]
    wet += [n for n, poly in sheet["parks"] if poly and any(river_dist(p) < RIVER_HALF + U(10) for p in poly)]
    wet += [n for n, p, shape, r in sheet["landmarks"] if shape not in ("pier", "slipway", "bridge") and river_dist(p) < RIVER_HALF + r]
    if wet:
        raise SystemExit(f"{sheet['name']}: placed in the river: {wet}")

    cx, cy = sheet["centre"]
    R = sheet["radius"]
    mask = Mask((cx, cy), R)
    for _, kind, line, _ in pieces + context:
        mask.line(line, U(KINDS[kind][0] + 4))
    for _, poly, _ in sheet["plazas"]:
        mask.poly(poly)
    for _, poly in sheet["parks"]:
        if poly:
            mask.poly(poly)
    for y in sheet.get("yards", []):
        mask.poly(y)
    for _, p, _, r in sheet["landmarks"]:
        mask.poly([(p[0] - r, p[1] - r), (p[0] + r, p[1] - r), (p[0] + r, p[1] + r), (p[0] - r, p[1] + r)])
    for _, quay in sheet["quays"]:
        mask.line(quay, U(KINDS["quay"][0]))
    mask.line(RIVER_LINE, 2 * (RIVER_HALF + U(20)))
    buildings = place_buildings(sheet, pieces, mask, land, rng)
    backs = fill_blocks(sheet, mask, land, rng) if sheet.get("fill") else []

    SIZE = 1700
    k = SIZE / (2 * R)

    def P(p):
        return ((p[0] - cx + R) * k, (p[1] - cy + R) * k)

    crop = base.crop((int((cx - R) * w.S), int((cy - R) * w.S), int((cx + R) * w.S), int((cy + R) * w.S)))
    img = crop.resize((SIZE, SIZE), Image.BICUBIC)
    # the base map's town blobs are replaced by this sheet's buildings: wash the land to plain ground first
    ground = Image.new("RGB", img.size, (176, 196, 150))
    landcrop = land.crop((int((cx - R) * w.S), int((cy - R) * w.S), int((cx + R) * w.S), int((cy + R) * w.S))).resize((SIZE, SIZE))
    img.paste(ground, (0, 0), landcrop.point(lambda v: 150 if v > 128 else 0))
    d = ImageDraw.Draw(img)
    # the river over the ground again
    d.line([P(p) for p in RIVER_DRAW], fill=(64, 140, 210), width=int(RIVER_HALF * 2 * k), joint="curve")

    for name, poly in sheet["parks"]:
        if poly:
            d.polygon([P(p) for p in poly], fill=(120, 178, 96), outline=(80, 130, 70))
    for y in sheet.get("yards", []):
        d.polygon([P(p) for p in y], fill=(150, 150, 150))
        x0, y0 = P(y[0])
        x1, y1 = P(y[2])
        for i in range(8):
            yy = y0 + (y1 - y0) * (i + 0.5) / 8
            col = [(200, 70, 60), (60, 110, 190), (230, 170, 40), (70, 150, 90)][i % 4]
            d.line([(x0 + 4, yy), (x1 - 4, yy)], fill=col, width=max(2, int(k * U(7))))
    boat = []
    for qname, quay in sheet["quays"]:
        run = [p for p in quay if sheet["boundary"](p)]
        if len(run) < 2:
            continue
        d.line([P(p) for p in run], fill=(30, 30, 35), width=int(U(KINDS["quay"][0]) * k) + 4, joint="curve")
        d.line([P(p) for p in run], fill=KINDS["quay"][1], width=int(U(KINDS["quay"][0]) * k), joint="curve")
        walked = 0.0
        for a, b in zip(run, run[1:]):
            walked += math.dist(a, b)
            if walked > U(60):  # a mooring every 60 studs
                walked = 0
                boat.append(b)
    def runs(line, flags):
        """Consecutive points with the same flag, as simplified polylines."""
        out, cur, flag = [], [line[0]], flags[0]
        for p, f in zip(line[1:], flags[1:]):
            cur.append(p)
            if f != flag:
                out.append((flag, simplify(cur)))
                cur, flag = [p], f
        out.append((flag, simplify(cur)))
        return out

    for _, kind, line, wet in pieces:
        wd = U(KINDS[kind][0]) * k
        d.line([P(p) for p in simplify(line)], fill=(30, 30, 35), width=int(wd) + 4, joint="curve")
    for _, kind, line, wet in pieces:
        wd = U(KINDS[kind][0]) * k
        for is_bridge, run in runs(line, wet):
            d.line([P(p) for p in run], fill=(214, 214, 220) if is_bridge else KINDS[kind][1], width=int(wd) + (2 if is_bridge else 0), joint="curve")
    for _, kind, line, _ in context:  # over the street ends, so junctions with the ring are clean
        wd = U(KINDS[kind][0]) * k
        line = simplify(line)
        d.line([P(p) for p in line], fill=(30, 30, 35), width=int(wd) + 4, joint="curve")
        d.line([P(p) for p in line], fill=KINDS[kind][1], width=int(wd), joint="curve")
    for name, poly, colour in sheet["plazas"]:
        d.polygon([P(p) for p in poly], fill=colour, outline=(110, 100, 90))

    heli = 0
    for b in backs:
        shade = int(max(0, min(1, (b["floors"] - 2) / 30)) * 90)
        d.polygon([P(p) for p in b["corners"]], fill=tuple(max(0, v - shade - 12) for v in sheet["colour"]), outline=(90, 90, 96))
    for b in buildings:
        f = b["floors"]
        shade = int(max(0, min(1, (f - 2) / 30)) * 90)
        base_col = (190, 176, 150) if b["warehouse"] else sheet["colour"]
        col = tuple(max(0, v - shade) for v in base_col)
        d.polygon([P(p) for p in b["corners"]], fill=col, outline=(90, 90, 96))
        if f >= 12 and b["area"] > 900:
            heli += 1
            x, y = (sum(P(p)[0] for p in b["corners"]) / 4, sum(P(p)[1] for p in b["corners"]) / 4)
            d.polygon([(x, y - 6), (x + 6, y), (x, y + 6), (x - 6, y)], fill=(170, 70, 230), outline=(255, 255, 255))
    for p in boat:
        x, y = P(p)
        d.rectangle([x - 4, y - 4, x + 4, y + 4], fill=(40, 120, 255), outline=(255, 255, 255))

    font = lambda n: ImageFont.truetype(FONT, n)  # noqa: E731
    for name, p, shape, r in sheet["landmarks"]:
        x, y = P(p)
        rr = r * k
        if shape == "tower":
            d.rectangle([x - rr, y - rr, x + rr, y + rr], fill=(120, 90, 200), outline=(255, 255, 255), width=3)
        elif shape == "spiral":
            d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(150, 150, 160), outline=(255, 255, 255), width=3)
            d.arc([x - rr * 0.6, y - rr * 0.6, x + rr * 0.6, y + rr * 0.6], 0, 300, fill=(255, 255, 255), width=3)
        elif shape == "garage":
            d.rectangle([x - rr, y - rr, x + rr, y + rr], fill=(255, 140, 0), outline=(40, 40, 40), width=3)
        elif shape == "helipad":
            d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(70, 72, 78), outline=(255, 255, 255), width=3)
            w.label(d, x, y, "H", int(rr), fill=(255, 255, 255))
        elif shape == "crane":
            d.rectangle([x - rr, y - rr * 3, x + rr, y + rr * 3], fill=(230, 170, 40), outline=(40, 40, 40))
        elif shape in ("pier", "slipway"):
            d.rectangle([x - rr, y - rr * 3, x + rr, y + rr * 3], fill=(170, 140, 100), outline=(60, 50, 40))
            boat.append(p)
        elif shape == "bridge":
            d.rectangle([x - rr * 2, y - rr, x + rr * 2, y + rr], outline=(255, 215, 0), width=3)
        elif shape == "shed":
            d.rectangle([x - rr, y - rr * 0.7, x + rr, y + rr * 0.7], fill=(160, 90, 60), outline=(40, 40, 40))
        else:
            d.ellipse([x - rr, y - rr, x + rr, y + rr], fill=(255, 215, 0), outline=(40, 40, 40), width=2)
        w.label(d, x, y - rr - 12, name, 15, fill=(255, 240, 180))
    for name, poly, _ in sheet["plazas"]:
        x = sum(P(p)[0] for p in poly) / len(poly)
        y = sum(P(p)[1] for p in poly) / len(poly)
        w.label(d, x, y + (22 if name in ("Hubtown Hub", "Harbour Hub", "Ridge Hub") else 0), name, 17, fill=(255, 220, 140))
    seen = set()
    for name, kind, line, _ in pieces:
        base_name = name.replace(" south", "").replace(" east", "")
        if kind == "alley" or base_name in seen or len(line) < 4:
            continue
        seen.add(base_name)
        x, y = P(line[len(line) // 3])
        w.label(d, x, y, base_name, 13, fill=(255, 255, 255))

    # scale bar
    x0, y0 = 40, SIZE - 40
    d.rectangle([x0, y0, x0 + U(100) * k, y0 + 8], fill=(255, 255, 255), outline=(30, 30, 30))
    w.label(d, x0 + U(100) * k, y0 - 14, "100 studs", 14)

    counts = dict(
        addresses=len(buildings), heli=heli, boat=len(boat), bays=sum(1 for b in buildings if b["warehouse"]),
        streets=len({n for n, k_, _, _ in pieces if k_ != "alley"}),
    )
    PANEL = 560
    full = Image.new("RGB", (SIZE + PANEL, SIZE), (24, 27, 38))
    full.paste(img, (0, 0))
    d = ImageDraw.Draw(full)
    x = SIZE + 36
    d.text((x, 36), "RAGDOLL COURIERS", font=font(34), fill=(255, 140, 0))
    d.text((x, 80), sheet["title"], font=font(28), fill=(255, 255, 255))
    d.text((x, 118), "Street plan, draft 1 (8 Dec 2026)", font=font(18), fill=(180, 185, 200))
    d.line([(x, 150), (x + PANEL - 70, 150)], fill=(255, 140, 0), width=3)
    y = 172
    rows = [
        (f"{counts['addresses']}", "addresses (every building's door)"),
        (f"{counts['heli']}", "rooftop heli drops (12+ floors)"),
        (f"{counts['boat']}", "boat drops (moorings, piers, slipway)"),
        (f"{counts['bays']}", "loading bays (warehouses)"),
        (f"{counts['streets']}", "named streets"),
    ]
    for num, text in rows:
        d.text((x, y), num, font=font(30), fill=(255, 200, 80))
        d.text((x + 100, y + 6), text, font=font(19), fill=(230, 232, 240))
        y += 46
    y += 10
    d.text((x, y), "KEY", font=font(22), fill=(255, 200, 80))
    y += 36
    for kind in ("motorway", "avenue", "street", "lane", "alley", "quay"):
        width, colour = KINDS[kind]
        d.line([(x, y + 11), (x + 70, y + 11)], fill=(30, 30, 35), width=int(U(width) * k * 0.6) + 4)
        d.line([(x, y + 11), (x + 70, y + 11)], fill=colour, width=int(U(width) * k * 0.6))
        d.text((x + 90, y), f"{kind} ({width} studs)", font=font(18), fill=(230, 232, 240))
        y += 32
    for colour, text in (((214, 214, 220), "bridge"), ((236, 196, 120), "hub plaza"), ((255, 140, 0), "Wobble Works garage"),
                         ((120, 178, 96), "park")):
        d.rectangle([x, y + 2, x + 70, y + 20], fill=colour, outline=(40, 40, 40))
        d.text((x + 90, y), text, font=font(18), fill=(230, 232, 240))
        y += 32
    d.text((x, y), "Darker buildings are taller.", font=font(18), fill=(170, 176, 195))
    y += 40
    notes = [
        "Streets, plazas, quays and landmarks are",
        "placed by hand. Buildings are generated",
        "along each street side and never overlap",
        "a street, the water or each other.",
        "",
        "Every street end meets another street,",
        "a plaza, a quay or the ring road (the",
        "script refuses to draw a road to nowhere).",
    ]
    for line in notes:
        d.text((x, y), line, font=font(17), fill=(170, 176, 195))
        y += 25
    out = f"vault/World/plan_{sheet['name']}.png"
    full.save(out)
    return out, counts


def hub_sheet():
    """The shared hub plaza (every hub is a copy) and what each hub adds on its free side. 4 px per stud."""
    k = 4
    W, H = 180, 120  # plaza size in studs, street included
    img = Image.new("RGB", (W * k + 760, H * k + 300), (24, 26, 36))
    d = ImageDraw.Draw(img)
    font = lambda n: ImageFont.truetype(FONT, n)  # noqa: E731
    ox, oy = 60, 100

    def R(x0, y0, x1, y1, fill, name=None, outline=(30, 30, 34), size=20):
        d.rectangle((ox + x0 * k, oy + y0 * k, ox + x1 * k, oy + y1 * k), fill=fill, outline=outline, width=3)
        if name:
            f = font(size)
            tw = d.textlength(name, font=f)
            d.text((ox + (x0 + x1) / 2 * k - tw / 2, oy + (y0 + y1) / 2 * k - size / 2), name, font=f, fill=(20, 20, 24))

    # the street side is the bottom edge
    R(0, 0, W, H, (236, 196, 120))
    R(0, H - 14, W, H, (92, 94, 102), "street - the plaza's open side", size=18)
    R(8, 8, 88, 88, (255, 140, 0), "Wobble Works", size=26)
    R(28, 88, 68, 96, (255, 190, 90), "drive-in door", size=14)
    R(98, 8, 134, 20, (90, 60, 140), "job board", size=16)
    for i in range(6):
        x, y = 98 + (i % 3) * 13, 26 + (i // 3) * 17
        R(x, y, x + 10, y + 14, (240, 232, 214), f"P{i + 1}", size=14)
    d.text((ox + 98 * k, oy + 58 * k), "6 spawn pads", font=font(14), fill=(60, 40, 10))
    R(98, 64, 134, 98, (210, 200, 180), "vehicle spawner", size=14)
    R(142, 8, 172, 98, (170, 70, 60), "hub corner", size=16)
    d.text((ox, 30), "Hub plaza: one design, built three times", font=font(40), fill=(255, 150, 40))
    d.text((ox, oy + H * k + 16), f"{W} x {H} studs. The red corner differs per hub.", font=font(20), fill=(220, 220, 230))
    tx = ox + W * k + 50
    rows = [
        ("Hubtown Hub (Downtown)", ["corner: stunt kicker and half-pipe", "next to the Parcel Tower and monorail", "every new player starts here"]),
        ("Harbour Hub (Port City)", ["corner: boat slipway onto the river", "ferry pier and fish market next door", "boat and island jobs"]),
        ("Ridge Hub (Pinecrest)", ["corner: helipad (helicopter spawn)", "snowmobile shed across the street", "Pinecrest station: the railway's east end"]),
        ("All three", ["same garage, job board and spawn pads", "you spawn at the hub you last used", "each job board favours its own region"]),
    ]
    y = 110
    for title, lines in rows:
        d.text((tx, y), title, font=font(28), fill=(255, 190, 90))
        y += 40
        for ln in lines:
            d.text((tx + 14, y), "- " + ln, font=font(20), fill=(220, 220, 230))
            y += 30
        y += 26
    out = "vault/World/plan_hubs.png"
    img.save(out)
    return out


def main(names):
    base, landf, land = w.terrain()
    sheets = {s["name"]: s for s in (downtown(), port_city(), pinecrest())}
    if not names or "hubs" in names:
        print(hub_sheet())
    for n in [n for n in names if n != "hubs"] if names else sheets:
        out, counts = render(sheets[n], base, land)
        print(out, counts)


if __name__ == "__main__":
    main(sys.argv[1:])
