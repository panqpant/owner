"""Road events and secrets for the big world (vault/Plans/Retention Plan.md, steps 5-6).

python art/map/world_secrets.py   (run from ragdoll-couriers/; needs the Plan, Terrain, Scenery and WorldStreets modules)
Writes src/shared/WorldSecrets.luau, world-local studs (Roblox frame):
- events: road spots where RoadEvents.client stages sheep, a broken-down van, roadworks or a spilled load.
  On level, ground-level stretches of country road, away from junctions and every traffic loop (cars there
  would plough through or wait for ever): {x, y, z, tx, tz, hw}.
- gnomes: 100 garden gnomes to find (Main.server): by the rural businesses, on crests, at the set pieces' doors.
  The server drops each onto the ground with a ray, so y here is only a hint: {x, y, z, yaw}.
- golden: spots where golden parcels hide in the big world (the old city used its pavements): {x, y, z}.
- trials: time-trial runs along the best roads: name, start and finish gates {x, y, z, tx, tz, hw}, length.
"""
import glob
import json
import math
import os
import random
import re
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from shapely.geometry import MultiPoint, Point  # noqa: E402
from shapely.strtree import STRtree  # noqa: E402
from world_scenery import load  # noqa: E402

ROOT = os.path.dirname(os.path.dirname(HERE))
WORLD = os.path.join(ROOT, "src", "map", "World")
OUT = os.path.join(ROOT, "src", "shared", "WorldSecrets.luau")
COUNTRY = ("lane", "street", "avenue", "motorway")
TRIALS = [  # road, start (fraction along it), finish
    ("switchbacks", 0.0, 1.0), ("island road", 0.02, 0.98), ("canyon road", 0.0, 1.0), ("coast road", 0.16, 0.7),
    ("ridge road", 0.0, 0.5), ("dam road", 0.0, 1.0), ("gullhaven", 0.0, 1.0), ("quarry road", 0.1, 0.9),
]

INSET = 70  # studs from a road's end to its gate: clear of the junction there


def polyline(r):
    p = r["p"]
    return [(p[i], p[i + 1], p[i + 2]) for i in range(0, len(p), 3)]


def along(pts):
    """Cumulative lengths of a polyline (flat)."""
    d = [0.0]
    for a, b in zip(pts, pts[1:]):
        d.append(d[-1] + math.dist((a[0], a[2]), (b[0], b[2])))
    return d


def at(pts, d, s):
    """Point and unit tangent s studs along."""
    k = max(0, min(len(pts) - 2, int(np.searchsorted(d, s, side="right")) - 1))
    seg = (d[k + 1] - d[k]) or 1
    t = min(max((s - d[k]) / seg, 0), 1)
    a, b = pts[k], pts[k + 1]
    tx, tz = (b[0] - a[0]) / seg, (b[2] - a[2]) / seg
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t), (tx, tz)


def gate(pts, d, s, hw):
    (x, y, z), (tx, tz) = at(pts, d, s)
    return [round(x, 2), round(y, 2), round(z, 2), round(tx, 3), round(tz, 3), hw]


def main():
    plan, H, M = load()
    cell, n = plan["cell"], plan["n"]
    rng = random.Random(41)

    def ground(x, z):
        i, j = min(max(int(x / cell), 0), n - 1), min(max(int(z / cell), 0), n - 1)
        return float(H[j, i])

    streets = open(os.path.join(ROOT, "src", "shared", "WorldStreets.luau"), encoding="utf-8").read()
    loops = json.loads(re.search(r"loops = H:JSONDecode\(\[==\[(.*?)\]==\]\)", streets, re.S).group(1))
    busy = np.array([(p[0], p[2]) for lp in loops for p in lp["p"]], float)
    ends = np.array([(r["p"][i], r["p"][i + 2]) for r in plan["roads"] for i in (0, len(r["p"]) - 3)], float)
    roads = [r for r in plan["roads"] if r["k"] in COUNTRY]
    every = np.array([(p[0], p[2]) for r in plan["roads"] for p in polyline(r)], float)

    def near(arr, x, z, r):
        return len(arr) and float(np.min(np.hypot(arr[:, 0] - x, arr[:, 1] - z))) < r

    # every road centre point every 8 studs with its half width, to keep things off the tarmac
    tarmac = []
    for r in plan["roads"]:
        pts = polyline(r)
        d = along(pts)
        tarmac += [(*at(pts, d, s)[0][0::2], r.get("w", 24) / 2, r["n"], s) for s in np.arange(0, d[-1], 8)]
    txz = np.array([(t[0], t[1]) for t in tarmac])
    thw = np.array([t[2] for t in tarmac])

    def off_road(x, z, pad):
        return bool(np.all(np.hypot(txz[:, 0] - x, txz[:, 1] - z) > thw + pad))

    def alone(r, x, z, s):  # no other road (nor this one looping back) within 70 studs: no junctions, no slip roads
        close = np.argwhere(np.hypot(txz[:, 0] - x, txz[:, 1] - z) < 70 + thw)[:, 0]
        return all(tarmac[k][3] == r["n"] and abs(tarmac[k][4] - s) < 160 for k in close)

    # road events: level, at ground level, nothing busy near
    events = []
    for r in roads:
        pts = polyline(r)
        d = along(pts)
        for s in np.arange(60, d[-1] - 60, 40):
            (x, y, z), (tx, tz) = at(pts, d, s)
            (_, y2, _), _ = at(pts, d, s + 30)
            (_, y0, _), _ = at(pts, d, s - 30)
            if abs(y2 - y0) > 4 or abs(y - 1 - ground(x, z)) > 3 or near(busy, x, z, 90) or near(ends, x, z, 70) or not alone(r, x, z, s):
                continue
            if any(math.dist((x, z), (e[0], e[2])) < 260 for e in events):
                continue
            events.append([round(x, 2), round(y, 2), round(z, 2), round(tx, 3), round(tz, 3), r["w"] / 2])

    # gnomes: a third by the rural businesses (a garden gnome by the yard), a third on crests near a road, the rest
    # at set pieces and landmarks
    sc = open(os.path.join(WORLD, "Scenery.luau"), encoding="utf-8").read()
    sites = json.loads(re.search(r"sites = H:JSONDecode\(\[==\[(.*?)\]==\]\)", sc, re.S).group(1))
    by_site = []
    for s in sites:
        if "yard" not in s:
            continue  # the farms: no yard
        yx, yy, yz, yaw, w, ln = s["yard"]
        a = math.radians(yaw)
        ux, uz = math.cos(a), -math.sin(a)  # the kit's +X turned by yaw
        side = rng.choice((-1, 1))
        by_site.append((yx + ux * side * (w / 2 + 3), yy, yz + uz * side * (w / 2 + 3)))
    blur = H.copy()
    for _ in range(6):
        blur = (blur + np.roll(blur, 1, 0) + np.roll(blur, -1, 0) + np.roll(blur, 1, 1) + np.roll(blur, -1, 1)) / 5
    crest = []
    for j, i in np.argwhere((H - blur > 2.5) & np.isin(M, (0, 1, 3, 4, 5, 8, 9))):
        x, z = i * cell, j * cell
        if near(every, x, z, 220) and not near(every, x, z, 40):
            crest.append((x, float(H[j, i]), z))
    rng.shuffle(crest)
    pieces = [tuple(l["p"]) if len(l["p"]) == 3 else (l["p"][0], 0, l["p"][-1]) for l in plan["landmarks"]]
    for f in glob.glob(os.path.join(WORLD, "*Landmarks.luau")):
        dm = re.search(r"doors = \{(.*?)\n\t\}", open(f, encoding="utf-8").read(), re.S)
        pieces += [(float(x), float(y), float(z)) for x, y, z in re.findall(r"\{([-\d.]+), ([-\d.]+), ([-\d.]+),", dm.group(1))] if dm else []
    pieces = [(x + rng.uniform(-14, 14), y, z + rng.uniform(-14, 14)) for x, y, z in pieces]
    rng.shuffle(by_site)
    rng.shuffle(pieces)
    gnomes = []
    for pool, want in ((by_site, 36), (crest, 34), (pieces, 30), (crest, 100)):
        got = 0
        for x, y, z in pool:
            if len(gnomes) >= 100 or got >= want:
                break
            if off_road(x, z, 5) and all(math.dist((x, z), (g[0], g[2])) > 180 for g in gnomes):
                gnomes.append([round(x, 2), round(y, 2), round(z, 2), rng.randrange(360)])
                got += 1

    homes = STRtree([MultiPoint(list(zip(b["c"][0::2], b["c"][1::2]))).convex_hull.buffer(8) for b in plan["buildings"]])

    # golden parcels: quiet verges of every road, 10 studs past the edge
    golden = []
    for r in plan["roads"]:
        if r["k"] in ("alley", "quay"):
            continue
        pts = polyline(r)
        d = along(pts)
        for s in np.arange(30, d[-1] - 30, 70):
            (x, y, z), (tx, tz) = at(pts, d, s)
            side = rng.choice((-1, 1))
            gx, gz = x - tz * side * (r["w"] / 2 + 10), z + tx * side * (r["w"] / 2 + 10)
            if off_road(gx, gz, 4) and not len(homes.query(Point(gx, gz), predicate="intersects")) and abs(ground(gx, gz) - y) < 4 and not any(math.dist((gx, gz), (g[0], g[2])) < 300 for g in golden):
                golden.append([round(gx, 2), round(ground(gx, gz) + 2.4, 2), round(gz, 2)])

    trials = []
    names = {r["n"]: r for r in plan["roads"]}
    for road, f0, f1 in TRIALS:
        r = names[road]
        pts = polyline(r)
        d = along(pts)
        s0, s1 = d[-1] * f0, d[-1] * f1
        trials.append({"n": road.title(), "a": gate(pts, d, s0 + INSET, r["w"] / 2), "b": gate(pts, d, s1 - INSET, r["w"] / 2),
                       "len": round(s1 - s0 - 2 * INSET)})

    with open(OUT, "w", encoding="utf-8", newline="\n") as f:
        f.write("-- Generated by art/map/world_secrets.py. Do not edit by hand.\n")
        f.write("-- Road events and secrets in world-local studs (Roblox frame); see the script for each list's fields.\n")
        f.write("local H = game:GetService(\"HttpService\")\nreturn {\n")
        for name, data in (("events", events), ("gnomes", gnomes), ("golden", golden), ("trials", trials)):
            blob = json.dumps(data, separators=(",", ":"), default=float)
            f.write(f"\t{name} = H:JSONDecode([==[{blob}]==]),\n")
        f.write("}\n")
    print(f"events {len(events)}, gnomes {len(gnomes)}, golden {len(golden)}, trials {[(t['n'], t['len']) for t in trials]}")
    assert len(gnomes) == 100, "not enough gnome spots"
    assert len(events) >= 40, "too few road event spots"


if __name__ == "__main__":
    main()
