"""Traffic loops: closed routes around the road grid, in the right-hand lane, with smooth corners, and
the cars on each. Every client computes a car's position from its loop, speed and the server clock, so
traffic is in the same place for everyone without the server sending it.

Routes come from a turn pattern (mostly straight on, sometimes right or left, never a U-turn unless a
dead end forces it) run until the walk repeats itself; the repeating part is the loop.

python map/traffic.py   writes src/shared/Traffic.luau
"""

import json
import math
import os
import random
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from plan import CELL, DIRS, _sizes, open_sides, plan, roads  # noqa: E402
from walks import obstacles  # noqa: E402

ART = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(os.path.dirname(ART), "src", "shared", "Traffic.luau")

LANE = 7.5  # lane centre from the road's centre line (roads are 30 wide)
HALF = CELL / 2
ORDER = ["N", "E", "S", "W"]
LOOPS = 40  # attempts; short or duplicate loops are dropped
MIN_CELLS, MAX_CELLS = 14, 220
SPACING = 320  # studs of loop per vehicle (loops share streets, so real gaps are shorter)
KINDS = [("Traffic_Car", 0.66, 20), ("Traffic_Taxi", 0.2, 21), ("Traffic_Van", 0.1, 18), ("Traffic_Bus", 0.04, 15)]  # asset, share, studs/s


def turn(heading, how):
    k = ORDER.index(heading)
    return ORDER[(k + {"straight": 0, "right": 1, "left": -1, "back": 2}[how]) % 4]


def route(cells, start, heading, pattern):
    """Cells and headings until the (cell, heading, pattern step) state repeats; returns the loop part."""
    seen, steps = {}, []
    cell, k = start, 0
    while True:
        state = (cell, heading, k % len(pattern))
        if state in seen:
            return steps[seen[state] :]
        seen[state] = len(steps)
        for how in (pattern[k % len(pattern)], "straight", "right", "left", "back"):
            nh = turn(heading, how)
            nxt = (cell[0] + DIRS[nh][0], cell[1] + DIRS[nh][1])
            if nxt in cells:
                break
        steps.append((cell, heading, nh))  # in this cell: arrived heading `heading`, leaving heading `nh`
        cell, heading, k = nxt, nh, k + 1


def right_of(h):
    dx, dy = DIRS[h]
    return (dy, -dx)


def bezier(p0, c, p1, n=4):
    return [((1 - t) ** 2 * p0[0] + 2 * (1 - t) * t * c[0] + t * t * p1[0], (1 - t) ** 2 * p0[1] + 2 * (1 - t) * t * c[1] + t * t * p1[1]) for t in (k / n for k in range(n))]


def lane_points(steps):
    """Polyline (plan x, y) through each cell: from the entry edge to the exit edge, in the right lane."""
    pts = []
    for (i, j), hin, hout in steps:
        cx, cy = i * CELL, j * CELL
        ri, ro = right_of(hin), right_of(hout)
        din, dout = DIRS[hin], DIRS[hout]
        p0 = (cx - din[0] * HALF + ri[0] * LANE, cy - din[1] * HALF + ri[1] * LANE)
        p1 = (cx + dout[0] * HALF + ro[0] * LANE, cy + dout[1] * HALF + ro[1] * LANE)
        if hin == hout:
            pts.append(p0)
        elif ORDER.index(hout) == (ORDER.index(hin) + 2) % 4:  # U-turn at a dead end: in, then a half circle
            pts.append(p0)
            for k in range(7):
                a = math.pi * k / 6
                pts.append((cx + ri[0] * LANE * math.cos(a) + din[0] * LANE * math.sin(a), cy + ri[1] * LANE * math.cos(a) + din[1] * LANE * math.sin(a)))
        else:
            # corner: the control point is where the entry and exit lane lines cross
            c = (p1[0], p0[1]) if din[0] else (p0[0], p1[1])
            pts.extend(bezier(p0, c, p1))
    return pts


# drivable, not on the asphalt, or (Traffic_Bus) one of the moving vehicles this file creates
ROAD_OK = ("Road_", "Terrain", "Wires", "PowerLines", "SpeedBump", "Bird_", "Docks_QuayWall", "Traffic_Bus")
REACH = LANE + 3.5  # a car in its lane covers up to this far from the centre line: anything beyond can't be hit


def things_on_roads(p=None):
    """Footprints of everything placed that a car could hit (ramps, parked vehicles, props)."""
    return obstacles((p or plan())["items"], _sizes(), skip=ROAD_OK)


def asphalt(i, j, cells, w=REACH):
    """Where cars drive in a cell, as rects: the centre square plus an arm to each open side, `w` either side."""
    cx, cy = i * CELL, j * CELL
    rects = [(cx - w, cy - w, cx + w, cy + w)]
    sides = open_sides((i, j), cells)
    if "N" in sides:
        rects.append((cx - w, cy + w, cx + w, cy + HALF))
    if "S" in sides:
        rects.append((cx - w, cy - HALF, cx + w, cy - w))
    if "E" in sides:
        rects.append((cx + w, cy - w, cx + HALF, cy + w))
    if "W" in sides:
        rects.append((cx - HALF, cy - w, cx - w, cy + w))
    return rects


def blocked_cells(cells, rects):
    """Road cells with something on their asphalt (the 30-stud square, and its arms)."""
    out = set()
    for x0, y0, x1, y1, _ in rects:
        for i in range(math.floor(x0 / CELL) - 1, math.ceil(x1 / CELL) + 2):
            for j in range(math.floor(y0 / CELL) - 1, math.ceil(y1 / CELL) + 2):
                if (i, j) not in cells:
                    continue
                if any(x1 > a0 and x0 < a1 and y1 > b0 and y0 < b1 for a0, b0, a1, b1 in asphalt(i, j, cells)):
                    out.add((i, j))
    return out


def loops(seed=7):
    cells = roads()
    cells = cells - blocked_cells(cells, things_on_roads())
    rnd = random.Random(seed)
    out, used = [], set()
    starts = sorted(cells)
    for _ in range(LOOPS):
        start = rnd.choice(starts)
        heading = rnd.choice(ORDER)
        pattern = [rnd.choices(["straight", "right", "left"], weights=(6, 2, 2))[0] for _ in range(rnd.randint(5, 11))]
        steps = route(cells, start, heading, pattern)
        key = frozenset((s[0], s[1]) for s in steps)
        if not MIN_CELLS <= len(steps) <= MAX_CELLS or key in used:
            continue
        used.add(key)
        pts = lane_points(steps)
        length = sum(math.dist(a, b) for a, b in zip(pts, pts[1:] + pts[:1]))
        cars = []
        count = max(1, int(length / SPACING))
        for k in range(count):
            asset, _, speed = rnd.choices(KINDS, weights=[w for _, w, _ in KINDS])[0]
            cars.append({"a": asset, "o": round(k * length / count, 1), "v": speed})
        # every car on a loop gets the loop's slowest speed, so nobody drives through the one ahead
        slowest = min(c["v"] for c in cars)
        for c in cars:
            c["v"] = slowest
        out.append({"p": [[round(x, 2), 0, round(-y, 2)] for x, y in pts], "cars": cars})
    return out


def write(result):
    sizes = {}
    for asset in {k[0] for k in KINDS}:
        sizes[asset] = json.load(open(os.path.join(ART, "export", asset + ".json")))["size_studs"]
    with open(OUT, "w") as f:
        f.write("-- Generated by art/map/traffic.py. Traffic loops in Roblox studs (city origin), closed (last point joins the first).\n")
        f.write("-- cars: a = model, o = start offset along the loop, v = speed (studs/s). sizes: stand-in block sizes.\n")
        f.write("return { sizes = { ")
        f.write(", ".join(f"{a} = Vector3.new({s[0]}, {s[1]}, {s[2]})" for a, s in sorted(sizes.items())))
        f.write(' }, loops = game:GetService("HttpService"):JSONDecode([==[')
        f.write(json.dumps(result, separators=(",", ":")))
        f.write("]==]) }\n")
    cars = sum(len(r["cars"]) for r in result)
    print("wrote", OUT, len(result), "loops,", cars, "vehicles")


if __name__ == "__main__":
    write(loops())
