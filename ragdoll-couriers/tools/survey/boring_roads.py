"""Where riding gets boring: along every road, the stretches with nothing interesting in sight.

python tools/survey/boring_roads.py   (run from ragdoll-couriers/)
Interesting = a landmark or set piece, a building with a door (a delivery address), a rural site. Trees and hedges
don't count. Prints the longest gaps in seconds at SPEED, and the share of road that sits in a gap over LIMIT s.
"""
import json, math, re
import numpy as np

W = "src/map/World"
SEE = 150  # studs: what counts as "in sight" from a moving vehicle
SPEED = 60  # studs/s: the Scooter's top speed (Config.Vehicles)
LIMIT = 10  # s: the longest a rider should go without something new

plan = json.loads(re.search(r"\[==\[(.*)\]==\]", open(f"{W}/Plan.luau", encoding="utf-8").read(), re.S).group(1))
sc = open(f"{W}/Scenery.luau", encoding="utf-8").read()
sites = json.loads(re.search(r"sites = H:JSONDecode\(\[==\[(.*?)\]==\]\)", sc, re.S).group(1))
pts = [(l["p"][0], l["p"][-1]) if "p" in l else (l["at"][0], l["at"][-1]) for l in plan["landmarks"]]
pts += [(np.mean(b["c"][0::2]), np.mean(b["c"][1::2])) for b in plan["buildings"] if b.get("door")]
pts += [tuple(s["at"]) for s in sites]
import glob  # set pieces' own delivery doors (the mountain pieces): doors = { {x, y, z, "name"}, ... }
for f in glob.glob(f"{W}/*Landmarks.luau"):
    d = re.search(r"doors = \{(.*?)\n\t\}", open(f, encoding="utf-8").read(), re.S)
    pts += [(float(x), float(z)) for x, z in re.findall(r"\{([-\d.]+), [-\d.]+, ([-\d.]+),", d.group(1))] if d else []
P = np.array(pts, float)

def gaps(line):
    """Lengths (studs) of the runs along one road with nothing within SEE."""
    out, run = [], 0.0
    for (x1, z1), (x2, z2) in zip(line, line[1:]):
        seg = math.dist((x1, z1), (x2, z2))
        for k in range(max(1, int(seg // 10))):
            t = k / max(1, int(seg // 10))
            x, z = x1 + (x2 - x1) * t, z1 + (z2 - z1) * t
            if np.min(np.hypot(P[:, 0] - x, P[:, 1] - z)) > SEE:
                run += seg / max(1, int(seg // 10))
            elif run:
                out.append(run); run = 0.0
    return out + ([run] if run else [])

total, bad, worst = 0.0, 0.0, []
for r in plan["roads"]:
    line = [(r["p"][i], r["p"][i + 2]) for i in range(0, len(r["p"]), 3)]
    total += sum(math.dist(a, b) for a, b in zip(line, line[1:]))
    for g in gaps(line):
        if g / SPEED > LIMIT:
            bad += g
        worst.append((g / SPEED, r["n"]))
worst.sort(reverse=True)
print(f"{len(P)} interesting things; {total / 1000:.1f}k studs of road; {bad / total * 100:.0f}% of it in a gap over {LIMIT} s")
for s, n in worst[:15]:
    print(f"  {s:5.0f} s  {n}")
