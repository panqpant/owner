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
    "trail": (12, (170, 150, 110)),
    "cobble": (18, (150, 132, 112)),  # old town lanes: a van fits, two pass slowly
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
    st("Harbour Road", "avenue", [(-216, -60), (430, -60)])
    st("Customs Street", "street", [(-150, -328), (-150, 135)])  # under the motorway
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
    st("High Street", "street", [(5835, 3096), (6010, 3220), (6170, 3260), (6330, 3240), (6425, 3185)])
    st("Chapel Lane", "lane", [(6010, 3220), (5990, 3360), (6060, 3470)])
    st("Sawmill Lane", "lane", [(6170, 3260), (6200, 3400), (6300, 3480)])
    st("Lookout Lane", "lane", [(6330, 3240), (6400, 3350), (6380, 3460)])
    st("Upper Lane", "lane", [(6060, 3470), (6180, 3500), (6300, 3480), (6380, 3460)])
    st("Station Road", "street", [(6170, 3260), (6150, 3140), (6095, 2995)])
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

    def height(p):
        return 1 + 2 * random.random()

    return dict(
        name="pinecrest", title="Pinecrest and Ridge Hub", centre=(6170, 3250), radius=460, streets=S_,
        plazas=plazas, parks=[], quays=[], landmarks=landmarks, height=height, boundary=lambda p: inside(p, blob),
        street_area=lambda p: True, frontage=(U(24), U(44)), depth=(U(22), U(38)), setback=U(5), grain=None, colour=(226, 206, 180),
        context=["east motorway", "ridge road", "canyon road", "dam road"],
    )


def town_sheet(name, title, centre, radius, streets, context, colour, plazas=(), parks=(), landmarks=(),
               frontage=(24, 44), depth=(22, 38), setback=5, floors=(1, 3), grain=None, warehouse=False, seed=50,
               outside_ring=False, terrace=False, fill=False):
    """A town laid out with curved hand-placed streets (each a list of points through which a spline runs)."""
    blob = w.blob(centre[0], centre[1], radius, n=10, wobble=0.12, seed=seed)
    lo, hi = floors
    return dict(
        name=name, title=title, centre=centre, radius=radius + 160,
        streets=[(n, k, w.catmull(pts), False) for n, k, pts in streets],
        plazas=[(n, poly, col) for n, poly, col in plazas], parks=list(parks), quays=[], landmarks=list(landmarks),
        height=lambda p: lo + (hi - lo) * random.random(),
        boundary=lambda p: inside(p, blob) and not (outside_ring and inside(p, RING_POLY)),  # inside the ring is Downtown
        street_area=lambda p: True, frontage=(U(frontage[0]), U(frontage[1])),  # hand-drawn ends: run to the junction
        depth=(U(depth[0]), U(depth[1])), setback=U(setback), grain=grain, colour=colour, context=context,
        terrace=terrace, fill=fill, **({"warehouse": lambda p: True} if warehouse else {}),
    )


def circle(c, r, n=10):
    return [(c[0] + r * math.cos(i / n * math.tau), c[1] + r * math.sin(i / n * math.tau)) for i in range(n)]


SQUARE = (214, 206, 190)
PARK = (120, 176, 100)


def old_town():
    """An old town: no grid. Short crooked cobbled lanes meet at squares; terraces stand right on the street with
    yards behind. It spreads both sides of the old town lane; the ring road is its east wall."""
    return town_sheet(
        "old_town", "Old Town", (3140, 3520), 360,
        [
            ("High Street", "street", [(3048, 3546), (3115, 3510), (3180, 3462), (3222, 3420)]),
            ("High Street east", "street", [(3285, 3412), (3340, 3438), (3402, 3440)]),
            ("Church Street", "cobble", [(3250, 3364), (3240, 3300), (3240, 3255)]),
            ("Bell Lane", "cobble", [(3282, 3380), (3340, 3330), (3420, 3300), (3505, 3333)]),
            ("Cheapside", "cobble", [(3242, 3436), (3222, 3520), (3205, 3580)]),
            ("Tanner Lane", "cobble", [(3220, 3600), (3270, 3620), (3326, 3618)]),
            ("Weaver Lane", "cobble", [(3200, 3620), (3215, 3700), (3160, 3782)]),
            ("Saddler Alley", "alley", [(3215, 3700), (3268, 3725), (3313, 3742)]),
            ("Cooper Alley", "alley", [(3180, 3462), (3168, 3540), (3186, 3590)]),
            ("Well Street", "alley", [(3275, 3432), (3300, 3520), (3270, 3618)]),
            ("Westgate", "cobble", [(2972, 3570), (2912, 3520), (2930, 3420), (3002, 3345)]),
            ("Friars Lane", "cobble", [(3044, 3322), (3110, 3322), (3166, 3362)]),
            ("Chapel Row", "cobble", [(3020, 3354), (3030, 3450), (3010, 3520)]),
            ("Shambles", "alley", [(3030, 3450), (3080, 3442), (3132, 3446)]),
            ("Southgate", "cobble", [(3010, 3600), (3000, 3680), (3060, 3760), (3146, 3786)]),
            ("Dyer Lane", "cobble", [(3046, 3586), (3078, 3618), (3101, 3633)]),
            ("Ropewalk", "cobble", [(3000, 3680), (2922, 3690), (2898, 3600), (2913, 3525)]),
            ("Tower Alley", "alley", [(3030, 3400), (2965, 3392), (2928, 3420)]),
        ],
        ["ring", "old town lane", "forest road"], (226, 200, 170),
        plazas=[("Clock Square", circle((3252, 3400), 36), SQUARE), ("Market Place", circle((3010, 3560), 40), SQUARE),
                ("Well Square", circle((3205, 3600), 20), SQUARE), ("Church Close", circle((3020, 3330), 24), SQUARE)],
        landmarks=[("Clock tower", (3252, 3400), "tower", U(10)), ("Market hall", (3010, 3560), "shed", U(14)),
                   ("Church", (3020, 3330), "station", U(12))],
        frontage=(14, 24), depth=(22, 38), setback=0, floors=(2, 4), outside_ring=True, terrace=True, seed=51,
    )


def suburbs():
    """Curving loops and cul-de-sacs off one avenue: houses with front gardens, a park, a school."""
    return town_sheet(
        "suburbs", "Suburbs", (3720, 4870), 400,
        [
            ("Maple Avenue", "avenue", [(3590, 4615), (3630, 4780), (3610, 4950), (3500, 5100)]),
            ("Oak Drive", "street", [(3960, 4745), (3900, 4880), (3780, 5000), (3610, 4950)]),
            ("Birch Crescent", "street", [(3630, 4780), (3760, 4790), (3900, 4880)]),
            ("Cedar Way", "street", [(3480, 4545), (3450, 4700), (3470, 4880), (3615, 4905)]),
            ("Rowan Close", "lane", [(3450, 4700), (3360, 4730)]),
            ("Hazel Close", "lane", [(3900, 4880), (4040, 4900)]),
            ("Willow Close", "lane", [(3780, 5000), (3815, 5110)]),
            ("Linden Loop", "street", [(3610, 4950), (3640, 5060), (3760, 5135), (3870, 5070), (3842, 4942)]),
            ("Poplar Road", "street", [(3985, 4893), (4000, 5000), (3940, 5100), (3870, 5072)]),
            ("Elm Close", "lane", [(3640, 5060), (3560, 5120), (3533, 5140)]),
            ("Fir Lane", "lane", [(3470, 4880), (3420, 4980), (3500, 5100)]),
            ("Larch Close", "lane", [(3625, 4700), (3540, 4680), (3456, 4660)]),
        ],
        ["ring", "farm lane a", "farm lane e"], (240, 228, 210),
        plazas=[("", circle((3818, 5125), 22), SQUARE), ("", circle((4058, 4902), 22), SQUARE),
                ("", circle((3345, 4732), 22), SQUARE)],
        parks=[("Suburbs park", [(3680, 4830), (3800, 4830), (3790, 4920), (3690, 4930)])],
        landmarks=[("School", (3540, 4800), "shed", U(26)), ("Corner shop", (3700, 4990), "station", U(8))],
        frontage=(22, 30), depth=(24, 34), setback=6, floors=(1, 2), seed=52,
    )


def business_park():
    """Glass offices on a loose grid, set back behind lawns; the tallest roofs take helicopters."""
    return town_sheet(
        "business_park", "Business Park", (5150, 4100), 300,
        [
            ("Enterprise Way", "avenue", [(4940, 3950), (5150, 3955), (5350, 4000)]),
            ("Commerce Road", "street", [(5350, 4000), (5365, 4150), (5385, 4320)]),
            ("Innovation Drive", "street", [(5150, 3955), (5155, 4080), (5160, 4215)]),
            ("Data Lane", "lane", [(4938, 4065), (5155, 4080), (5360, 4110)]),
            ("North Park Road", "street", [(5050, 3953), (5065, 3870), (5250, 3862), (5350, 4000)]),
            ("Tech Loop", "street", [(5059, 4178), (5050, 4300), (5200, 4335), (5268, 4266)]),
        ],
        ["ring", "mesa road"], (225, 225, 232),
        plazas=[("Fountain court", circle((5250, 4045), 30), SQUARE)],
        landmarks=[("HQ helipad", (5060, 4010), "helipad", U(18))],
        frontage=(30, 50), depth=(30, 46), setback=8, floors=(3, 15), grain=0.05, seed=53,
    )


def industrial():
    """Sheds and yards on the works road: every unit has a loading bay."""
    return town_sheet(
        "industrial", "Industrial Estate", (2900, 5170), 270,
        [
            ("Foundry Road", "street", [(2750, 5168), (2735, 5040), (2650, 5030), (2640, 5166)]),
            ("Kiln Street", "street", [(3000, 5150), (3000, 5380), (2800, 5390), (2750, 5168)]),
            ("Gasworks Lane", "lane", [(3160, 5135), (3165, 5260), (3000, 5340)]),
            ("Slag Lane", "lane", [(2640, 5166), (2650, 5330), (2800, 5390)]),
            ("Mill Race Road", "street", [(2860, 5160), (2870, 5010), (3050, 4995), (3100, 5142)]),
            ("Smelter Way", "lane", [(3000, 5380), (3100, 5400), (3165, 5262)]),
        ],
        ["works road", "coast road"], (190, 190, 196),
        plazas=[("Freight yard", [(2800, 5210), (2960, 5210), (2960, 5340), (2800, 5340)], (170, 165, 150))],
        landmarks=[("Chimney", (3080, 5230), "tower", U(10)), ("Recycling plant", (2700, 5260), "shed", U(26))],
        frontage=(36, 60), depth=(32, 50), setback=6, floors=(1, 3), warehouse=True, seed=54,
    )


def millbrook():
    return town_sheet(
        "millbrook", "Millbrook", (2900, 2880), 150,
        [
            ("Church Lane", "lane", [(2780, 2878), (2800, 2985), (2950, 2995), (3020, 2836)]),
            ("Water Lane", "lane", [(2955, 2844), (2960, 2740), (2860, 2725), (2843, 2864)]),
        ],
        ["millbrook lane"], (236, 222, 200),
        plazas=[("Village green", circle((2900, 2930), 28), PARK)],
        landmarks=[("Watermill", (2905, 2790), "shed", U(14)), ("Pub", (2990, 2930), "station", U(8))],
        frontage=(22, 34), depth=(20, 30), setback=6, floors=(1, 2), seed=55,
    )


def gullhaven():
    """A fishing village on the north-west coast: one street down to the harbour, lanes looping off it."""
    return town_sheet(
        "gullhaven", "Gullhaven", (2230, 1360), 170,
        [
            ("Harbour Street", "street", [(2501, 1475), (2380, 1450), (2290, 1400), (2180, 1300), (2110, 1262), (2066, 1250)]),
            ("Fore Street", "lane", [(2290, 1400), (2220, 1470), (2150, 1420), (2180, 1300)]),
            ("Net Lane", "lane", [(2180, 1300), (2230, 1220), (2310, 1250), (2380, 1450)]),
            ("Cliff Lane", "alley", [(2230, 1220), (2190, 1150), (2150, 1118)]),
        ],
        ["gullhaven", "north coast road"], (235, 220, 200),
        plazas=[("Harbour quay", circle((2045, 1245), 24), (170, 160, 140)), ("Lookout", circle((2140, 1105), 18), SQUARE)],
        landmarks=[("Slipway", (2002, 1245), "slipway", U(12)), ("Fish shed", (2250, 1320), "shed", U(12))],
        frontage=(20, 34), depth=(20, 30), setback=2, floors=(1, 3), seed=56,
    )


def dust_creek():
    return town_sheet(
        "dust_creek", "Dust Creek", (5850, 4680), 120,
        [
            ("Motel Row", "lane", [(5775, 4581), (5880, 4540), (5960, 4600), (5915, 4724)]),
            ("Ranch Road", "lane", [(5826, 4627), (5730, 4700), (5745, 4800)]),
        ],
        ["mesa road"], (230, 200, 160),
        plazas=[("Corral", circle((5750, 4830), 32), (200, 170, 120))],
        landmarks=[("Diner", (5900, 4690), "station", U(8)), ("Water tower", (5800, 4720), "tower", U(8))],
        frontage=(26, 44), depth=(22, 34), setback=6, floors=(1, 2), seed=57,
    )


def beach():
    return town_sheet(
        "beach", "Beach and Theme Park", (4300, 7150), 300,
        [
            ("Promenade", "street", [(3950, 7290), (4300, 7310), (4650, 7250)]),
            ("Pier Road", "street", [(4300, 7166), (4300, 7310)]),
            ("Surf Lane", "lane", [(3950, 7290), (3945, 7150)]),
            ("Palm Lane", "lane", [(4650, 7250), (4640, 7130)]),
            ("Park Gate Road", "street", [(4200, 7166), (4200, 7060)]),
            ("Sandy Lane", "lane", [(4460, 7155), (4480, 7060)]),
        ],
        ["coast road", "farm lane b"], (250, 225, 200),
        plazas=[("Theme park", [(4120, 6840), (4560, 6840), (4560, 7055), (4120, 7055)], (236, 200, 150))],
        landmarks=[("Rollercoaster", (4350, 6950), "tower", U(16)), ("Pier", (4300, 7360), "pier", U(10))],
        frontage=(24, 44), depth=(22, 36), setback=4, floors=(1, 4), seed=58,
    )


def snowpeak():
    return town_sheet(
        "snowpeak", "Snowpeak Village", (5560, 1250), 160,
        [
            ("Lodge Road", "street", [(5525, 1255), (5620, 1290), (5702, 1299)]),
            ("Chalet Lane", "lane", [(5446, 1372), (5560, 1360), (5620, 1290)]),
        ],
        ["switchbacks", "ridge road", "snow trail", "snow trail 2"], (205, 180, 150),
        plazas=[("Ski lift plaza", circle((5545, 1180), 28), SQUARE)],
        landmarks=[("Observatory", (5640, 1080), "tower", U(14)), ("Cable car", (5545, 1180), "station", U(10))],
        frontage=(24, 40), depth=(22, 32), setback=5, floors=(1, 3), seed=59,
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
        kind = {"motorway": "motorway", "main": "avenue", "mountain": "street", "lane": "lane", "trail": "trail"}[style]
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
            if near > U(KINDS[kind][0] / 2 + 4):  # the end must visibly touch, not stop just short
                loose.append((name, tuple(round(v) for v in end), round(near * UNIT)))
    return loose


def fill_blocks(sheet, mask, near, rng):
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
            if not sheet["boundary"]((x, y)) or near.free([(x, y), (x + 1, y), (x, y + 1)]):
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
    order = {"avenue": 0, "street": 1, "quay": 2, "lane": 3, "cobble": 3, "alley": 4}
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
                small = kind in ("alley", "lane") and not sheet.get("terrace")
                f = rng.uniform(*sheet["frontage"]) * (0.6 if small else 1)
                dpt = rng.uniform(*sheet["depth"]) * (0.7 if small else 1)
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
                off = hw + U(2) + sheet["setback"] + 0.5  # clear of the 2-stud pavement the mask paints either side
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
                    s += f + (0 if sheet.get("terrace") else U(rng.choice((0, 0, 2, 6))))  # a terrace has no gaps
                else:
                    s += U(8)
    return buildings


# ---------------------------------------------------------------- drawing
def render(sheet, base, land):
    g = generate(sheet, land)
    context, pieces, buildings, backs = g["context"], g["pieces"], g["buildings"], g["backs"]
    cx, cy = sheet["centre"]
    R = sheet["radius"]
    return draw(sheet, base, land, context, pieces, buildings, backs, cx, cy, R)


def generate(sheet, land):
    """Streets, buildings and back buildings for one sheet (render draws them; world_export.py builds them)."""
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
    lined = [(n, k, [q for q in dense(line, 6) if sheet["boundary"](q)], None) for n, k, line, _ in context if k != "motorway"]
    lined = [(n, k, pts, [False] * len(pts)) for n, k, pts, _ in lined if len(pts) > 1]
    buildings = place_buildings(sheet, pieces + lined, mask, land, rng)
    near = Mask((cx, cy), R)
    for _, kind, line, _ in pieces + context:
        if kind != "motorway":
            near.line(line, U(KINDS[kind][0] + 110))
    backs = fill_blocks(sheet, mask, near, rng) if sheet.get("fill") else []
    return dict(context=context, pieces=pieces, buildings=buildings, backs=backs)


def draw(sheet, base, land, context, pieces, buildings, backs, cx, cy, R):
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


def all_sheets():
    return {s["name"]: s for s in (downtown(), port_city(), pinecrest(), old_town(), suburbs(), business_park(),
                                   industrial(), millbrook(), gullhaven(), dust_creek(), beach(), snowpeak())}


def main(names):
    base, landf, land = w.terrain()
    sheets = all_sheets()
    if not names or "hubs" in names:
        print(hub_sheet())
    for n in [n for n in names if n != "hubs"] if names else sheets:
        out, counts = render(sheets[n], base, land)
        print(out, counts)


if __name__ == "__main__":
    main(sys.argv[1:])
