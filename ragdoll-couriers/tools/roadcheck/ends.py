"""Road ends in src/map/World/Plan.luau that stop short of every other road (a road to nowhere).

python tools/roadcheck/ends.py [sheet.png]   lists them; with a path, also draws each one with its surroundings.
"""
import json
import math
import sys

from shapely import LineString, Point, Polygon

with open("src/map/World/Plan.luau", encoding="utf-8") as f:
    plan = json.loads(f.read().split("[==[", 1)[1].rsplit("]==]", 1)[0])
roads = [dict(r, line=LineString(list(zip(r["p"][0::3], r["p"][2::3])))) for r in plan["roads"]]

squares = [Polygon(list(zip(s["p"][0::2], s["p"][1::2]))) for s in plan["squares"]]


def loose():
    out = []
    for i, r in enumerate(roads):
        p = r["p"]
        if math.dist((p[0], p[2]), (p[-3], p[-1])) < 1:
            continue  # a loop
        for end, q in ((0, p[:3]), (1, p[-3:])):
            if any(s.distance(Point(q[0], q[2])) < 1 for s in squares):
                continue  # runs into a square, or has a turning circle
            gap, j = min((o["line"].distance(Point(q[0], q[2])) - o["w"] / 2, j) for j, o in enumerate(roads) if j != i)
            if gap > 1:
                out.append((i, end, q, gap, j))
    return out


if __name__ == "__main__":
    found = loose()
    for n, (i, end, q, gap, j) in enumerate(found):
        print(f"{n:2} road {i} {roads[i]['n']} [{roads[i]['k']} {roads[i]['w']}] end {end} at ({q[0]:.0f},{q[1]:.0f},{q[2]:.0f}) gap {gap:.0f} to {j} {roads[j]['n']} [{roads[j]['k']}]")
    print(len(found), "loose ends of", 2 * len(roads))
    if len(sys.argv) > 1:
        from PIL import Image, ImageDraw

        S, R, COLS = 400, 150, 5
        img = Image.new("RGB", (S * COLS, S * math.ceil(len(found) / COLS)), (120, 170, 100))
        for n, (i, end, q, gap, j) in enumerate(found):
            t = Image.new("RGB", (S, S), (120, 170, 100))
            d = ImageDraw.Draw(t)
            k = S / (2 * R)
            at = lambda x, z: ((x - q[0] + R) * k, (z - q[2] + R) * k)  # noqa: E731
            for z in plan["plazas"]:
                d.polygon([at(*c) for c in zip(z["p"][0::2], z["p"][1::2])], fill=(205, 195, 170))
            for o in roads:
                d.line([at(*c) for c in o["line"].coords], fill=(90, 92, 100) if o["k"] != "motorway" else (40, 40, 60), width=int(o["w"] * k), joint="curve")
            d.line([at(*c) for c in roads[i]["line"].coords], fill=(150, 90, 60), width=int(roads[i]["w"] * k), joint="curve")
            for b in plan["buildings"]:
                d.polygon([at(*c) for c in zip(b["c"][0::2], b["c"][1::2])], fill=(200, 120, 110), outline=(60, 30, 30))
            for m in plan["landmarks"]:
                x, y = at(m["p"][0], m["p"][2])
                d.ellipse([x - m["r"] * k, y - m["r"] * k, x + m["r"] * k, y + m["r"] * k], outline=(120, 0, 200), width=3)
            d.ellipse([S / 2 - 6, S / 2 - 6, S / 2 + 6, S / 2 + 6], fill=(255, 0, 0))
            d.rectangle([0, 0, S - 1, S - 1], outline=(255, 255, 255))
            d.text((6, 4), f"{n}: {roads[i]['n']} e{end} gap {gap:.0f}", fill=(0, 0, 0))
            img.paste(t, (n % COLS * S, n // COLS * S))
        img.save(sys.argv[1])
