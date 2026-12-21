"""Camera spots for a photo tour of the big world: python tools/survey/photo_spots.py > spots.json  (from ragdoll-couriers/)
Per town: one aerial and two rider's-eye views along its streets; plus rider's-eye views along the country roads. World
coordinates (origin 7000, 0, -3000): {id, cam, look}."""
import json, math, random, re
import numpy as np

plan = json.loads(re.search(r"\[==\[(.*)\]==\]", open("src/map/World/Plan.luau", encoding="utf-8").read(), re.S).group(1))
rng = random.Random(3)
W = lambda x, y, z: [round(x + 7000), round(y), round(z - 3000)]
out = []


def rider(r, f, name):
    p = r["p"]
    pts = [(p[i], p[i + 1], p[i + 2]) for i in range(0, len(p), 3)]
    k = max(1, min(len(pts) - 3, int(f * len(pts))))
    a, b = pts[k], pts[min(len(pts) - 1, k + 4)]
    ln = math.dist(a, b) or 1
    dx, dz = (b[0] - a[0]) / ln, (b[2] - a[2]) / ln
    out.append(dict(id=name, cam=W(a[0] - dz * r["w"] / 4, a[1] + 11, a[2] + dx * r["w"] / 4), look=W(a[0] + dx * 90, b[1] + 9, a[2] + dz * 90)))


sheets = sorted({b["s"] for b in plan["buildings"]})
for s in sheets:
    bs = [b for b in plan["buildings"] if b["s"] == s]
    c = np.array([(np.mean(b["c"][0::2]), np.mean(b["c"][1::2])) for b in bs])
    m, y = c.mean(0), np.mean([b["y"] for b in bs])
    R = float(np.percentile(np.hypot(*(c - m).T), 85))
    out.append(dict(id=f"{s}_air", cam=W(m[0] - R * 0.9, y + 60 + R * 0.55, m[1] + R * 1.2), look=W(m[0], y + 10, m[1])))
    mine = [r for r in plan["roads"] if r["n"].startswith(s + ":") and r["k"] not in ("alley", "motorway") and len(r["p"]) > 60]
    mine.sort(key=lambda r: -len(r["p"]))
    for k, r in enumerate(mine[:2]):
        rider(r, 0.35 + 0.2 * k, f"{s}_street{k + 1}")
country = [r for r in plan["roads"] if ":" not in r["n"] and len(r["p"]) > 120]
for r in country:
    rider(r, 0.45, "road_" + r["n"].replace(" ", "_"))
print(json.dumps(out))
