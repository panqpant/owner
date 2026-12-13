"""The city master plan. Pure Python (no Blender), so tests run anywhere: `python3 map/test_plan.py`.

The map is a grid of 40-stud cells, i (east, +X) and j (north, Blender +Y = Roblox -Z), each -25..25,
about 2,000 x 2,000 studs. The hub sits in the middle with a district on each side:

            Mountain (NE)
    Old Town (north)
  Docks (west)  HUB  Suburbs (east)
    Downtown (south, with two construction sites)

Outputs one list of placements: {"asset", "x", "y", "rot", "paint"?, "district"} in Blender studs
(rot = degrees counter-clockwise about up), plus addresses, the road graph and district rectangles.
"""

import json
import math
import os
import random

CELL = 40
HALF = 25  # cells from the centre to the edge
EXPORT = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "export")

# Inclusive cell rectangles (i0, j0, i1, j1). Later entries win where they overlap.
DISTRICTS = {
    "Outskirts": ((-22, -HALF, HALF, HALF), "8fc96b"),  # west of i = -22 is sea
    "Hub": ((-5, -5, 5, 5), "d9d4c7"),
    "Suburbs": ((6, -9, 24, 9), "8fd07a"),
    "OldTown": ((-9, 6, 9, 24), "c9b79c"),
    "Docks": ((-22, -9, -6, 9), "a9b3bd"),
    "Downtown": ((-9, -24, 9, -6), "bdbdb5"),
    "Mountain": ((10, 10, 24, 24), "9a9f8f"),
}
SEA_I = -23  # cells with i <= this are sea (docks quay faces it)

N, E, S, W = "N", "E", "S", "W"
DIRS = {N: (0, 1), E: (1, 0), S: (0, -1), W: (-1, 0)}
CCW = {N: W, W: S, S: E, E: N}
OPPOSITE = {N: S, S: N, E: W, W: E}  # where each side ends up after a 90 degree counter-clockwise turn
FACING_ROT = {N: 0, W: 90, S: 180, E: 270}  # turns an asset's front (+Y) toward that side

TILES = {  # base tile: its open sides with rot 0
    "Road_Straight": {N, S},
    "Road_Corner": {N, E},
    "Road_T": {N, S, E},
    "Road_Cross": {N, E, S, W},
}


def rotate(sides: set, quarter_turns: int) -> set:
    for _ in range(quarter_turns % 4):
        sides = {CCW[s] for s in sides}
    return sides


def tile_for(open_sides: set) -> tuple[str, int]:
    """Which road tile and rotation (degrees) connects exactly these sides."""
    if len(open_sides) == 1:  # dead end: a straight that stops at the pavement
        open_sides = open_sides | {CCW[CCW[next(iter(open_sides))]]}
    for name, base in TILES.items():
        for k in range(4):
            if rotate(base, k) == open_sides:
                return name, k * 90
    raise ValueError(f"no tile for {open_sides}")


def district_of(i: int, j: int) -> str:
    found = "Outskirts"
    for name, ((i0, j0, i1, j1), _) in DISTRICTS.items():
        if i0 <= i <= i1 and j0 <= j <= j1:
            found = name
    return found


def roads() -> set:
    cells = set()

    def h(j, i0, i1):  # east-west street
        cells.update((i, j) for i in range(min(i0, i1), max(i0, i1) + 1))

    def v(i, j0, j1):  # north-south street
        cells.update((i, j) for j in range(min(j0, j1), max(j0, j1) + 1))

    # Hub ring and the four avenues out of it
    h(5, -5, 5), h(-5, -5, 5), v(5, -5, 5), v(-5, -5, 5)
    h(0, 5, 24), h(0, -22, -5), v(0, 5, 24), v(0, -24, -5)
    # Suburbs: long residential streets, cross streets, an edge road
    h(4, 5, 24), h(-4, 5, 24), h(9, 10, 24), h(-9, 10, 24)
    for i in (10, 14, 19, 24):  # uneven gaps: blocks of 3, 4 and 4 plots
        v(i, -9, 9)
    # Old Town: a tight grid
    v(4, 5, 22), v(-4, 5, 22), v(7, 10, 22), v(-8, 10, 22)
    h(10, -8, 7), h(22, -8, 7)
    h(13, -4, 7)  # these two stop part-way, so blocks differ and junctions are T's
    h(17, -8, 4)
    # Docks: quay road along the water, a spine, cross streets
    h(4, -22, -5), h(-4, -22, -5), h(9, -22, -14), h(-9, -22, -14)
    v(-22, -9, 9), v(-14, -9, 9)
    # Building Site
    v(4, -22, -5), v(-4, -22, -5), v(8, -22, -10), v(-8, -22, -10)
    for j in (-10, -16, -22):
        h(j, -8, 8)
    # Mountain approach (the switchbacks come with the terrain, batch 4/5)
    v(20, 9, 14)
    # Outer loop through the outskirts, so every district links to its neighbours
    h(18, -22, -8), v(-22, 9, 18)  # Docks <-> Old Town
    v(-22, -16, -9), h(-16, -22, -8)  # Docks <-> Site
    v(24, -22, -9), h(-22, 8, 24)  # Suburbs <-> Site
    h(22, 7, 14), v(14, 14, 22), h(14, 14, 20)  # Old Town <-> Mountain foot
    # Free-form roads (roads.py) join the grid at stubs; the roundabout replaces three loop cells.
    cells.update({(21, 14), (16, -10)})  # mountain road and lake causeway start here
    cells.difference_update({(15, -22), (16, -22), (17, -22)})
    return cells


# Grid cells joined by free-form roads instead of grid tiles (for routing and connectivity).
LINKS = [((16, -10), (14, -22)), ((16, -10), (18, -22)), ((14, -22), (18, -22))]


def open_sides(cell, road_cells) -> set:
    i, j = cell
    return {d for d, (di, dj) in DIRS.items() if (i + di, j + dj) in road_cells}


def _sizes() -> dict:
    """Footprints from the exported asset metadata: Roblox size [x, y, z] -> Blender (width, depth)."""
    out = {}
    for f in os.listdir(EXPORT):
        if f.endswith(".json"):
            s = json.load(open(os.path.join(EXPORT, f))).get("size_studs")
            if s:  # skips non-asset json (world_roads.json, the delta hashes)
                out[f[:-5]] = (s[0], s[2])
    return out


HOUSE_PAINT = ["ffe2a8", "ffc2b8", "b8dcff", "cdeeb5", "fff08a", "ffcf9e", "d9c7ff", "f4f4f8", "a8dccb"]  # pastel, but not near-white
TERRACE_PAINT = ["b9553f", "b9553f", "a4452f", "c86a4e", "efe3c8", "dfe9e2", "c9d6e8", "e8cfa0", "d9b8b0", "f4f4f8"]  # brick reds weighted, then painted fronts
SHOP_PAINT = ["f6c26b", "8fc1e3", "e98b7d", "b5d99c", "f4f4f8", "d4a5c9"]
CONTAINER_PAINT = ["e8443a", "3a7bf0", "43b85c", "ff9a2e", "1fb5a8", "8b5cf6", "ffd23f"]
TOWER_PAINT = ["f4f4f8", "2f6f73", "3a3d46", "e8d39a", "a34a3a", "b8dcff", "23306b"]  # same count: same layout
LANDMARKS = {
    "school": (12, 1),  # Suburbs frontage plot facing the east avenue
    "clocktower": (0, 16),  # Old Town courtyard
    "church": (-6, 19),  # Old Town street plot
    "canal": (2, 11),  # Old Town courtyard
    "fishmarket": (-16, 6),  # Docks street plot
}
CONSTRUCTION = {"Downtown A": ((1, -15), (3, -11), (2, -13)), "Downtown B": ((-7, -21), (-5, -17), (-6, -19))}  # cells, and the skeleton's cell
CAR_PAINT = ["e8443a", "3a7bf0", "ffd23f", "f4f4f8", "43b85c", "3a3d46", "ff8fc7"]


def plan(seed: int = 7) -> dict:
    rnd = random.Random(seed)
    road_cells = roads()
    sizes = _sizes()
    items, addresses = [], []

    def place(asset, x, y, rot=0, district=None, paint=None, **extra):
        item = {"asset": asset, "x": round(x, 2), "y": round(y, 2), "rot": rot % 360, "district": district or district_of(round(x / CELL), round(y / CELL))}
        if paint:
            item["paint"] = paint
        item.update(extra)
        items.append(item)
        return item

    # ---------------------------------------------------------------- road tiles + street furniture
    for cell in sorted(road_cells):
        i, j = cell
        x, y = i * CELL, j * CELL
        sides = open_sides(cell, road_cells)
        district = district_of(i, j)
        name, rot = tile_for(sides)
        if name == "Road_Straight" and district == "OldTown":
            name = "Road_Cobble"
        place(name, x, y, rot, district)
        if i == SEA_I + 1 and district == "Docks":  # every quay cell, junctions included: no gaps in the wall
            place("Docks_QuayWall", (SEA_I + 0.5) * CELL - 1.5, y, 90, district)  # harbour wall faces the sea
            if j % 2 == 0 and W not in sides:  # mooring bollards on the quay edge
                place("Docks_Bollard", x - 17.5, y, 0, district)
        straight = name in ("Road_Straight", "Road_Cobble")
        along_ns = rot % 180 == 0  # the tile's own direction: dead ends have only one open side, so sides can't tell
        # Pavement spots either side of a straight: 17.5 studs out, the middle of the 5-stud pavement.
        side_a = (x + 17.5, y) if along_ns else (x, y + 17.5)
        side_b = (x - 17.5, y) if along_ns else (x, y - 17.5)
        face_a = 90 if along_ns else 180  # props face the road
        face_b = 270 if along_ns else 0
        if straight:
            # Batch 7 pavement props sit 12 studs along the pavement from the centre, clear of the
            # lamps, trees and benches that stand at the centre.
            ax, ay = (0, 12) if along_ns else (12, 0)
            on_avenue = (i == 0 or j == 0) and district in ("Hub", "Suburbs", "OldTown", "Downtown", "Docks")
            if on_avenue and (i + j) % 5 == 0:
                place("Street_BusStop", side_a[0] + ax, side_a[1] + ay, face_a, district)  # open side faces the road
            elif district in ("Suburbs", "OldTown") and (i * 3 + j) % 7 == 0:
                place("Street_Postbox", side_b[0] + ax, side_b[1] + ay, face_b, district)
            elif district == "OldTown" and (i + j * 3) % 11 == 0:
                place("Street_PhoneBox", side_a[0] - ax, side_a[1] - ay, face_a, district)
            elif district == "OldTown" and (i + j) % 6 == 3:
                place("Street_FlowerBed", side_b[0] - ax, side_b[1] - ay, face_b, district)  # long side along the kerb
            elif district == "Downtown" and (i + j) % 4 == 2:
                place("Street_BikeRack", side_a[0] - ax, side_a[1] - ay, face_a, district)
            elif district == "Outskirts" and (i + j) % 8 == 0 and ((i + 1, j) if along_ns else (i, j + 1)) not in road_cells:
                bx, by = (x + 30, y) if along_ns else (x, y + 30)  # billboards face the road, back from the pavement
                place("Street_Billboard", bx, by, face_a, district)
            if district == "Outskirts" and (i + j) % 2 == 0 and ((i - 1, j) if along_ns else (i, j - 1)) not in road_cells:
                # power poles on the far side, every 80 studs
                px, py = (x - 22, y) if along_ns else (x, y - 22)
                place("Street_PowerPole", px, py, 0 if along_ns else 90, district, line=(along_ns, round(x if along_ns else y)))
            town = district in ("Hub", "Suburbs", "OldTown", "Docks", "Downtown")
            if town or (i + j) % 2 == 0:  # every 40 studs in town (alternating sides), 80 elsewhere
                lx, ly = side_a if (i + j) % 2 == 0 else side_b
                lamp_rot = (face_a if (i + j) % 2 == 0 else face_b) + 180  # lamp arm reaches over the road
                place("Street_Lamp", lx, ly, lamp_rot, district)
            if district == "Suburbs":  # a tree every tile, on the side without the lamp
                # (no rnd here on the new tiles: the shared random sequence must not shift, or every later
                # random placement moves; the original odd tiles keep their rnd calls)
                if (i + j) % 2 == 1:
                    place("Street_Tree", *(side_b if (i * 3 + j) % 2 else side_a), rnd.choice((0, 90, 180, 270)), district)
                    if rnd.random() < 0.15:
                        place("Street_Hydrant", *side_a, face_a, district)
                else:
                    place("Street_Tree", *side_b, ((i * 7 + j) % 4) * 90, district)
            elif district == "Downtown":  # a tree every tile, opposite the lamp
                place("Street_Tree", *(side_b if (i + j) % 2 == 0 else side_a), 0, district)
                if (i + j) % 4 == 1:
                    place("Street_Bench", *(side_b if i % 2 else side_a), face_b if i % 2 else face_a, district)
            elif district == "OldTown" and (i + j) % 3 == 1:
                place("Street_Bench", *side_b, face_b, district)
                place("Street_Bin", *side_a, face_a, district)
            elif district == "Hub":
                place("Street_Tree", *(side_b if (i + j) % 2 == 0 else side_a), 0, district)
            elif district == "Outskirts" and rnd.random() < 0.35:
                place("Mountain_Guardrail" if rnd.random() < 0.3 else "Street_Bush", *side_a, face_a + 90, district)
            # Hazards on the road itself
            if district == "Suburbs" and along_ns is False and i % 3 == 0 and j in (4, -4):
                place("SpeedBump", x, y, 0 if along_ns else 90, district)
            if district == "Downtown" and (i, j) in ((4, -13), (-4, -19), (0, -13)):
                place("Ramp", x, y, 0 if along_ns else 90, district)
            if district == "Docks" and (i, j) == (-14, 2):
                place("Ramp", x, y, 0, district)
        elif name in ("Road_T", "Road_Cross") and district in ("Hub", "Suburbs", "OldTown", "Downtown") and (i + j) % 2 == 0:
            place("Street_TrafficLight", x + 17.5, y + 17.5, 225, district)

    # ---------------------------------------------------------------- plots
    def frontage(i, j):
        """Sides of a non-road cell that touch a road, in a stable order."""
        return [d for d in (S, N, E, W) if (i + DIRS[d][0], j + DIRS[d][1]) in road_cells]

    def building(asset, i, j, side, district, paint=None, setback=6.0, address=True):
        dx, dy = DIRS[side]
        depth = sizes.get(asset, (20, 20))[1]
        off = CELL / 2 - setback - depth / 2
        x, y = i * CELL + dx * off, j * CELL + dy * off
        place(asset, x, y, FACING_ROT[side], district, paint)
        if address:
            ax, ay = i * CELL + dx * (CELL / 2 + 2.5), j * CELL + dy * (CELL / 2 + 2.5)  # on the pavement out front
            addresses.append({"district": district, "x": round(ax, 2), "y": round(ay, 2), "building": asset})
        return x, y

    def terrace(i, j, side, units, start):
        """A row of buildings along one street edge of a plot, packed from `start` (studs along the edge)."""
        dx, dy = DIRS[side]
        px, py = -dy, dx
        widths = {"OldTown_Shop": 16, "OldTown_Townhouse": 12}
        units = [u if u != "OldTown_Townhouse" or rnd.random() < 0.6 else "OldTown_TownhouseLow" for u in units]
        widths["OldTown_TownhouseLow"] = 12
        pos = start
        for asset in units:
            w = widths[asset]
            along = pos + w / 2
            pos += w
            depth = 12
            off = CELL / 2 - 1.5 - depth / 2
            x, y = i * CELL + dx * off + px * along, j * CELL + dy * off + py * along
            place(asset, x, y, FACING_ROT[side], "OldTown", rnd.choice(SHOP_PAINT if asset == "OldTown_Shop" else TERRACE_PAINT))
            ax, ay = i * CELL + dx * (CELL / 2 + 2.5) + px * along, j * CELL + dy * (CELL / 2 + 2.5) + py * along
            addresses.append({"district": "OldTown", "x": round(ax, 2), "y": round(ay, 2), "building": asset})

    gates = set()

    def construction_cell(i, j, sides, zone):
        """A fenced construction site: hoardings on the street edges with one gate, the unfinished
        skyscraper in the middle, a crane, and dirt jumps, pipes and cones to ride through."""
        x, y = i * CELL, j * CELL
        (i0, j0), (i1, j1), centre = zone
        if (i, j) == centre:
            place("Site_Skeleton", x, y, 0, "Downtown")
            place("Site_Hoist", x + 15.5, y, 90, "Downtown", moving=True)
            return
        if (i, j) == (centre[0], j1):
            return  # the skeleton's ramp runs into this cell
        gate = sides and zone not in gates
        if gate:
            gates.add(zone)
            building("Site_Portacabin", i, j, sides[0], "Downtown", "ffd23f", setback=8)
        for side in sides:
            dx, dy = DIRS[side]
            px, py = -dy, dx
            for k in range(4):
                if gate and side == sides[0] and k in (1, 2):
                    continue  # gate opening
                along = -15 + k * 10
                place("Site_Hoarding", x + dx * 19.5 + px * along, y + dy * 19.5 + py * along, FACING_ROT[side] + 90, "Downtown", rnd.choice(["2c7a43", "23306b", "e8443a"]))
        if not gate:
            if (i, j) == (i0, j0) or (i, j) == (i1, j0):
                place("Site_TowerCrane", x, y, 90 if i == i0 else 270, "Downtown")
                r = math.radians(90 if i == i0 else 270)
                place("Site_WreckingBall", x - 28 * math.sin(r), y + 28 * math.cos(r), 0, "Downtown", z=33, moving=True)
            else:
                place(rnd.choice(["Site_DirtPile", "Site_DirtPile", "Site_Pipes", "Site_Scaffold"]), x + rnd.uniform(-5, 5), y + rnd.uniform(-5, 5), rnd.choice((0, 90, 180, 270)), "Downtown")
                for _ in range(3):
                    place("Site_Cone", x + rnd.uniform(-14, 14), y + rnd.uniform(-14, 14), 0, "Downtown")

    playground_cell, cuts = set(), []
    nearest_cache = {}

    def nearest_plot(name, district, frontage_only=False, courtyard_only=False):
        """The non-road cell in `district` closest to LANDMARKS[name] (cached), with or without a street side."""
        if name not in nearest_cache:
            ti, tj = LANDMARKS[name]
            best = None
            for ci in range(ti - 6, ti + 7):
                for cj in range(tj - 6, tj + 7):
                    if (ci, cj) in road_cells or district_of(ci, cj) != district:
                        continue
                    has_side = bool(frontage(ci, cj))
                    if (frontage_only and not has_side) or (courtyard_only and has_side):
                        continue
                    d = (ci - ti) ** 2 + (cj - tj) ** 2
                    if best is None or d < best[0]:
                        best = (d, (ci, cj))
            nearest_cache[name] = best[1] if best else None
        return nearest_cache[name]

    # The school's playground goes in the plot behind it (worked out before the loop visits either cell).
    school = nearest_plot("school", "Suburbs", frontage_only=True)
    sdx, sdy = DIRS[frontage(*school)[0]]
    playground_cell.add((school[0] - sdx, school[1] - sdy))

    hub_special = set()
    for i in range(-HALF, HALF + 1):
        for j in range(-HALF, HALF + 1):
            if (i, j) in road_cells:
                continue
            x, y = i * CELL, j * CELL
            district = district_of(i, j)
            sides = frontage(i, j)
            if i <= SEA_I:
                continue
            if district == "Hub":
                hub_special.add((i, j))
                continue
            if district == "Suburbs":
                if sides:
                    side = sides[0]
                    if (i, j) == nearest_plot("school", "Suburbs", frontage_only=True):
                        building("Suburbs_School", i, j, side, district, "f6c26b", setback=2)
                        continue
                    asset = rnd.choices(["House_A", "House_B", "House_C", "House_D", "House_E"], (4, 3, 3, 3, 2))[0]
                    hx, hy = building(asset, i, j, side, district, rnd.choice(HOUSE_PAINT))
                    dx, dy = DIRS[side]
                    px, py = -dy, dx  # mailbox beside the path, at the front of the yard
                    place("Street_Mailbox", x + dx * 17 + px * 8, y + dy * 17 + py * 8, FACING_ROT[side], district)
                    for s in (-1, 1):  # side fences
                        place("Street_Fence", x + px * s * 19.5 + dx * 12, y + py * s * 19.5 + dy * 12, FACING_ROT[side], district)
                    if rnd.random() < 0.6:
                        place("Street_Tree", x - dx * 14 + px * rnd.uniform(-10, 10), y - dy * 14 + py * rnd.uniform(-10, 10), rnd.randrange(360), district)
                    if rnd.random() < 0.12:  # hazard: dashes out across the road
                        place("Traffic_Dog", x + dx * 6 - px * 10, y + dy * 6 - py * 10, FACING_ROT[side], district, moving=True)
                    if rnd.random() < 0.25:
                        place("Traffic_Car", x + dx * 12 + px * 13, y + dy * 12 + py * 13, FACING_ROT[side], district, rnd.choice(CAR_PAINT), parked=True)
                elif (i, j) in playground_cell:
                    place("Suburbs_Playground", x, y, rnd.choice((0, 90, 180, 270)), district)
                else:
                    for _ in range(2):
                        place(rnd.choice(["Street_Tree", "Street_Bush"]), x + rnd.uniform(-14, 14), y + rnd.uniform(-14, 14), rnd.randrange(360), district)
            elif district == "OldTown":
                if sides and (i, j) == nearest_plot("church", "OldTown", frontage_only=True):
                    building("OldTown_Church", i, j, sides[0], district, setback=1)
                elif not sides and (i, j) == nearest_plot("clocktower", "OldTown", courtyard_only=True):
                    place("OldTown_ClockTower", x, y, 0, district)
                    for k in range(4):
                        a = k * math.pi / 2 + math.pi / 4
                        place("Street_Bench", x + math.cos(a) * 12, y + math.sin(a) * 12, (math.degrees(a) + 90) % 360, district)
                elif not sides and (i, j) == nearest_plot("canal", "OldTown", courtyard_only=True):
                    place("OldTown_Canal", x, y, 0, district, onroad=True)  # sits in its own cut: don't settle it
                    place("OldTown_Footbridge", x, y, 0, district, onroad=True)
                    cuts.append((x - 15, y - 8, x + 15, y + 8, -8.0))
                    for sx in (-1, 1):
                        place("Street_Lamp", x + sx * 19, y + 12, 180, district)
                elif sides:
                    # Terraced rows: buildings touch, so the street front is continuous.
                    units = rnd.choice([["OldTown_Shop", "OldTown_Townhouse", "OldTown_Townhouse"], ["OldTown_Townhouse"] * 3])
                    rnd.shuffle(units)
                    terrace(i, j, sides[0], units, -CELL / 2)
                    if len(sides) > 1 and sides[1] != OPPOSITE[sides[0]]:
                        # Second street on a corner plot: keep clear of the first row.
                        p2 = (-DIRS[sides[1]][1], DIRS[sides[1]][0])
                        first_on_positive = (p2[0], p2[1]) == DIRS[sides[0]]
                        terrace(i, j, sides[1], ["OldTown_Townhouse"] * 2, -CELL / 2 + 0.5 if first_on_positive else -CELL / 2 + 16)
                else:  # inner courtyards become little market squares
                    place("OldTown_MarketStall", x - 8, y, rnd.choice((0, 180)), district)
                    place("OldTown_MarketStall", x + 8, y, rnd.choice((0, 180)), district)
                    place("Street_Bench", x, y + 12, 180, district)
                    place("Street_Tree", x, y - 12, 0, district)
            elif district == "Docks":
                if sides and (i, j) == nearest_plot("fishmarket", "Docks", frontage_only=True):
                    building("Docks_FishMarket", i, j, sides[0], district, setback=3)
                elif sides and (i + j) % 2 == 0:
                    building("Docks_Warehouse", i, j, sides[0], district, rnd.choice(["c9ccd4", "8fc1e3", "f4f4f8"]), setback=0)
                else:
                    stacks = 1 if sides else 2
                    for k in range(stacks):
                        height = rnd.choices((1, 2, 3), (5, 3, 1))[0]
                        for level in range(height):
                            place("Docks_Container", x - 12 + k * 10, y, 0, district, rnd.choice(CONTAINER_PAINT), z=level * 8.5)
                    for _ in range(rnd.randint(1, 3)):
                        place(rnd.choice(["Docks_Barrel", "Docks_Crate"]), x + rnd.uniform(-16, 16), y + rnd.uniform(12, 17) * rnd.choice((-1, 1)), rnd.randrange(360), district)
                    if not sides and rnd.random() < 0.3:  # a rival courier's van loading at the yard
                        place("Traffic_Van", x - 12, y + rnd.uniform(-6, 6), rnd.choice((0, 180)), district, rnd.choice(("43b85c", "8b5cf6", "e8443a")), parked=True)
                    if not sides and rnd.random() < 0.6:  # hazard: the game drives it up and down the yard
                        place("Docks_Forklift", x + 12, y + rnd.uniform(-8, 8), rnd.choice((0, 180)), district, moving=True)
            elif district == "Downtown":
                zone = next((z for z in CONSTRUCTION.values() if z[0][0] <= i <= z[1][0] and z[0][1] <= j <= z[1][1]), None)
                if zone:
                    construction_cell(i, j, sides, zone)
                elif sides:
                    near = j >= -12  # taller towers toward the hub: a skyline that steps up
                    asset = rnd.choices(["Downtown_OfficeTall", "Downtown_Office", "Downtown_OfficeShort", "Downtown_Apartments"], (4, 3, 1, 2) if near else (1, 3, 3, 4))[0]
                    building(asset, i, j, sides[0], district, rnd.choice(TOWER_PAINT if asset != "Downtown_Apartments" else HOUSE_PAINT), setback=3)
                elif (i + j) % 2:
                    for k in range(5):  # small car park, with taxis waiting
                        asset = "Traffic_Taxi" if k % 3 == 1 else "Traffic_Car"
                        place(asset, x - 16 + k * 8, y, 90, district, "ffd23f" if asset == "Traffic_Taxi" else rnd.choice(CAR_PAINT), parked=True)
                else:  # pocket plaza
                    for a in range(4):
                        place("Street_Tree", x + (12 if a % 2 else -12), y + (12 if a // 2 else -12), rnd.randrange(360), district)
                    place("Street_Bench", x, y - 4, 0, district)
                    place("Street_Bench", x, y + 4, 180, district)
            elif district == "Mountain":
                if (i, j) in ((21, 14), (18, 20), (12, 17)):  # hazard: rolls downhill once the terrain exists
                    place("Mountain_Boulder", x, y, 0, district, z=3, moving=True)
                if sides and rnd.random() < 0.5:
                    building("Mountain_Cabin", i, j, sides[0], district)
                for _ in range(rnd.randint(1, 3)):
                    place(rnd.choice(["Mountain_Pine", "Mountain_Pine", "Mountain_RockSmall", "Mountain_RockLarge"]), x + rnd.uniform(-15, 15), y + rnd.uniform(-15, 15), rnd.randrange(360), district)
            else:  # Outskirts: woodland, thicker away from the roads
                count = rnd.choices((0, 1, 2, 3), (2, 3, 3, 2 if not sides else 0))[0]
                for _ in range(count):
                    asset = rnd.choices(["Mountain_Pine", "Street_Tree", "Street_Bush", "Mountain_RockSmall"], (4, 3, 2, 1))[0]
                    place(asset, x + rnd.uniform(-16, 16), y + rnd.uniform(-16, 16), rnd.randrange(360), district)

    # ---------------------------------------------------------------- hub (hand-placed)
    # The first thing players see: depot ahead, practice ramp right in front of the spawn (the plan's
    # scripted first crash), garage turntable, job board and leaderboards in view, parks around the edge.
    place("Hub_Depot", 0, 140, 180, "Hub", "ff9a2e")
    spawn = {"x": 0.0, "y": 80.0, "rot": 180}
    place("Ramp", 0, 0, 180, "Hub")  # rises toward the south, the way you set off
    place("Hub_JobBoard", -45, 85, 270, "Hub")
    place("Hub_Plinth", 70, 80, 0, "Hub")
    place("Hub_Garage", 110, 125, 180, "Hub", "3a7bf0")  # buy and upgrade vehicles
    place("Hub_VIPGarage", -110, 125, 180, "Hub", "23306b")
    place("Hub_Fountain", 0, -80, 0, "Hub")
    for k in range(4):
        a = k * math.pi / 2 + math.pi / 4
        place("Street_FlowerBed", 22 * math.cos(a), -80 + 22 * math.sin(a), (math.degrees(a) + 90) % 360, "Hub")
    for k in range(8):  # pigeons: scatter when you crash near them
        a = k * 2.4
        place("Bird_Pigeon", 30 * math.cos(a) + rnd.uniform(-3, 3), -80 + 30 * math.sin(a) + rnd.uniform(-3, 3), rnd.randrange(360), "Hub", moving=True)
    for x in (-40, 0, 40):  # leaderboards face the spawn, so they're the first thing you see
        place("Hub_Leaderboard", x, -150, 0, "Hub")
    for k in range(8):  # courier parking beside the depot
        place("Traffic_Car", 95 + k * 10, 160, 180, "Hub", CAR_PAINT[k % len(CAR_PAINT)], parked=True)
    for x in (-25, 25):
        place("Street_Bin", x, 105, 180, "Hub")
    # Life on the plaza: food stalls either side of the spawn, rival couriers' vans lined up across from
    # the cars, parcels stacked by the depot doors, flowerbeds and lamps down the boulevard, a bus stop.
    for sx in (-1, 1):
        for y in (45, 0):
            place("OldTown_MarketStall", sx * 40, y, 270 if sx > 0 else 90, "Hub")
        for k in range(3):
            place("Docks_Crate", sx * (34 + k * 3.4), 118, (k * 90) % 180, "Hub")
            if k < 2:
                place("Docks_Crate", sx * (35.7 + k * 3.4), 118, 90 - (k * 90) % 180, "Hub", z=3.0)
        for y in (-40, -110, -150):
            place("Street_FlowerBed", sx * 30, y, 90, "Hub")
        for y in (30, -20, -60, -100, -140):
            place("Street_Lamp", sx * 28, y, 90 if sx > 0 else 270, "Hub")
        place("Street_Bench", sx * 30, -60, 270 if sx > 0 else 90, "Hub")
    for k in range(6):
        place("Traffic_Van", -95 - k * 12, 160, 180, "Hub", CAR_PAINT[(k + 3) % len(CAR_PAINT)], parked=True)
    place("Street_BusStop", 40, 100, 270, "Hub")
    place("Street_PhoneBox", -40, 105, 180, "Hub")
    place("Street_Postbox", 32, 120, 180, "Hub")
    from terrain import HUB_PARKS

    for cx, cy in HUB_PARKS:  # four small parks (grass under them comes from terrain.py)
        for k in range(7):
            a = k / 7 * math.tau
            place(rnd.choice(["Street_Tree", "Street_Tree", "Street_Bush"]), cx + math.cos(a) * 28, cy + math.sin(a) * 28, rnd.randrange(360), "Hub")
        place("Street_Bench", cx, cy - 10, 0, "Hub")
        place("Street_Bench", cx, cy + 10, 180, "Hub")
        place("Street_Lamp", cx + 12, cy, 0, "Hub")
    for side in (-1, 1):  # hedges frame the plaza, with gaps to ride through in the middle and corners
        for t in range(-150, 151, 10):
            if 40 < abs(t) < 150:
                place("Street_Hedge", side * 176, t, 90, "Hub")
                place("Street_Hedge", t, side * 176, 0, "Hub")
    for y in range(-180, 61, 40):  # tree-lined drive from the spawn to the south exit
        for x in (-22, 22):
            if abs(y) > 30:
                place("Street_Tree", x, y, 0, "Hub")

    # Buses on the avenues (moving traffic: the traffic system drives them).
    for bx, by, rot in ((7.5, -300, 0), (-7.5, 360, 180), (300, -7.5, 270), (-360, 7.5, 90)):
        place("Traffic_Bus", bx, by, rot, district_of(round(bx / CELL), round(by / CELL)), rnd.choice(("e8443a", "3a7bf0", "43b85c")), moving=True)
    for it in [i for i in items if i["asset"] == "Docks_Bollard"]:
        place("Bird_Seagull", it["x"], it["y"], rnd.randrange(360), "Docks", z=2.55, onroad=True, moving=True)
    tower = next((i for i in items if i["asset"] == "OldTown_ClockTower"), None)
    if tower:
        for k in range(6):
            a = k * 1.1
            place("Bird_Pigeon", tower["x"] + 9 * math.cos(a), tower["y"] + 9 * math.sin(a), rnd.randrange(360), "OldTown", moving=True)

    # Docks set pieces: a ship moored at the quay, cranes straddling the quay road, a lighthouse offshore.
    quay_x = (SEA_I + 0.5) * CELL
    place("Docks_CargoShip", quay_x - 17, 0, 0, "Docks", z=-3.0, afloat=True)  # hull 2 studs off the wall; fenders fill the gap
    for j in (-6, 6):
        cx_, cy_ = (SEA_I + 1) * CELL, j * CELL
        items[:] = [it for it in items if not (it["asset"] in ("Docks_Bollard", "Street_Lamp") and abs(it["x"] - cx_) < 24 and abs(it["y"] - cy_) < 12)]  # clear the crane's footprint
        place("Docks_GantryCrane", cx_, cy_, 0, "Docks", onroad=True)
    place("Docks_Lighthouse", quay_x - 120, 300, 0, "Docks", z=-1.0, afloat=True)

    result = {
        "cell": CELL,
        "half": HALF,
        "items": items,
        "addresses": addresses,
        "spawn": spawn,
        "roads": sorted(road_cells),
        "sea": {"i_max": SEA_I},
        "districts": {k: {"rect": [r[0] * CELL - CELL / 2, r[1] * CELL - CELL / 2, r[2] * CELL + CELL / 2, r[3] * CELL + CELL / 2], "colour": c} for k, (r, c) in DISTRICTS.items()},
        "hub_cells": sorted(hub_special),
        "cuts": cuts,
        "landmarks": {k: nearest_cache.get(k) for k in LANDMARKS},
    }
    settle(result)
    return result


def place_free_road_props(result, t, rnd):
    """Lamps along the causeway and roundabout, decor on the roundabout island, and the summit car park."""
    items = result["items"]
    for road in result["free_roads"]:
        pts = road["points"]
        if road["edge"] == "pavement" and len(pts) > 10:
            for k in range(5, len(pts) - 5, 10):
                (x0, y0, z), (x1, y1, _) = pts[k], pts[k + 1]
                dx, dy = x1 - x0, y1 - y0
                n = math.hypot(dx, dy)
                lx, ly = -dy / n, dx / n
                side = 1 if (k // 10) % 2 else -1
                if "gaps" in road and side < 0:  # outer ring edge: keep lamps out of the entries
                    cx, cy, _ = road["island"]
                    ang = math.atan2(y0 - cy, x0 - cx)
                    if any(abs((ang - a + math.pi) % math.tau - math.pi) < g + 0.15 for a, g in road["gaps"]):
                        continue
                off = road["width"] / 2 + 2.5
                rot = math.degrees(math.atan2(-lx * side, ly * side))  # lamp arm reaches over the road
                items.append({"asset": "Street_Lamp", "x": round(x0 + lx * off * side, 2), "y": round(y0 + ly * off * side, 2), "rot": round(rot) % 360, "district": "Outskirts", "z": z, "onroad": True})
        if "island" in road:
            cx, cy, r = road["island"]
            items.append({"asset": "Parcel_GoldStatue", "x": cx, "y": cy, "rot": 180, "district": "Outskirts", "z": 1.6, "onroad": True})  # a giant golden courier trophy
            for k in range(8):
                a = k / 8 * math.tau
                items.append({"asset": "Street_Bush" if k % 2 else "Street_Tree", "x": round(cx + math.cos(a) * r * 0.7, 2), "y": round(cy + math.sin(a) * r * 0.7, 2), "rot": rnd.randrange(360), "district": "Outskirts", "onroad": True})
    mountain = result["free_roads"][0]
    x, y, z = mountain["points"][-1]  # the road ends at the car park's east edge (build_map._carpark)
    result["summit"] = (x - 40, y + 20, z)  # centre of the car park: the terrain pad goes here
    for k in range(5):  # parked cars in the marked bays
        items.append({"asset": "Traffic_Car", "x": x - 70 + k * 10, "y": y + 26, "rot": 180, "district": "Mountain", "z": z, "paint": CAR_PAINT[k], "parked": True, "onroad": True})
    for k in (0, 1):
        items.append({"asset": "Street_Bench", "x": x - 76, "y": y + k * 10 - 4, "rot": 270, "district": "Mountain", "z": z, "onroad": True})
    items.append({"asset": "Mountain_Lodge", "x": x - 40, "y": y + 64, "rot": 180, "district": "Mountain", "z": z, "paint": "c86a4e", "onroad": True})
    result["addresses"].append({"district": "Mountain", "x": x - 40, "y": y + 44, "building": "Mountain_Lodge"})
    # Waterfall 45 studs uphill of the road, partway up, turned to face it.
    pts = mountain["points"]
    k = int(len(pts) * 0.55)
    (x0, y0, _), (x1, y1, _) = pts[k], pts[k + 1]
    n = math.hypot(x1 - x0, y1 - y0)
    lx, ly = -(y1 - y0) / n, (x1 - x0) / n
    side = max((1, -1), key=lambda s: t.height(x0 + lx * 45 * s, y0 + ly * 45 * s))
    wx, wy = x0 + lx * 45 * side, y0 + ly * 45 * side
    items.append({"asset": "Mountain_Waterfall", "x": round(wx, 2), "y": round(wy, 2), "rot": round(math.degrees(math.atan2(-(x0 - wx), y0 - wy))) % 360, "district": "Mountain"})


def settle(result: dict):
    """Sit everything on the terrain: props in the hills get the ground height, and anything that
    would end up in the sea or the lake is dropped. Roads and city buildings are on flat ground."""
    from roads import make_roads
    from terrain import Terrain, WATER

    result["free_roads"] = make_roads(Terrain(result).height)  # graded against the terrain before it's cut
    result["links"] = LINKS
    t = Terrain(result)
    rnd = random.Random(11)
    place_free_road_props(result, t, rnd)
    kept = []
    for it in result["items"]:
        if it["asset"].startswith("Road") or it["asset"] == "Docks_QuayWall" or it.get("onroad") or it.get("afloat"):
            kept.append(it)
            continue
        s, d = t.free.nearest(it["x"], it["y"])
        if s and d < s[3] + 4:
            continue  # the new roads run through here
        h = t.height(it["x"], it["y"])
        if h < WATER + 1:
            continue
        if h > 0.5:
            it["z"] = round(it.get("z", 0) + h, 2)
        kept.append(it)
    result["items"] = kept
    result["terrain"] = t
